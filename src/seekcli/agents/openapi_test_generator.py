"""OpenAPI Test Generator Agent - generates pytest code from OpenAPI specs."""

from typing import AsyncIterator, Dict, List, Optional

from seekcli.agents.base import BaseAgent
from seekcli.providers import get_provider
from seekcli.providers.base import StreamChunk
from seekcli.tools.code_executor import CodeExecutorTool
from seekcli.tools.file_ops import FileOperationsTool
from seekcli.tools.openapi_parser import OpenAPIParserTool


class OpenAPITestGeneratorAgent(BaseAgent):
    """Agent for generating pytest code from OpenAPI specifications."""

    def __init__(self):
        """Initialize OpenAPI test generator agent."""
        self.provider = get_provider()
        self.openapi_parser = OpenAPIParserTool()
        self.code_executor = CodeExecutorTool()
        self.file_ops = FileOperationsTool()

    @property
    def name(self) -> str:
        return "openapi_test_generator"

    @property
    def description(self) -> str:
        return (
            "Generate pytest test code from OpenAPI/Swagger specifications. "
            "Creates comprehensive API tests and can execute them in a sandbox."
        )

    @property
    def keywords(self) -> List[str]:
        return [
            "openapi",
            "swagger",
            "api test",
            "generate test",
            "pytest",
            "test generation",
            "api spec",
        ]

    async def process(
        self, user_input: str, context: Optional[Dict] = None
    ) -> AsyncIterator[StreamChunk]:
        """Process OpenAPI test generation request.

        Args:
            user_input: User's test generation request
            context: Optional context

        Yields:
            StreamChunk: Streaming response with generated tests
        """
        # Thinking phase
        yield StreamChunk(
            content="Analyzing OpenAPI test generation request...",
            chunk_type="thinking",
        )

        # Extract parameters
        import json

        # Check if spec is inline in the prompt (YAML/JSON content)
        has_inline_spec = (
            "openapi:" in user_input.lower()
            or "swagger:" in user_input.lower()
            or ('"openapi"' in user_input and '"paths"' in user_input)
        )

        extract_prompt = f"""Extract parameters from this OpenAPI test request:
"{user_input}"

Provide JSON with:
- spec_file_path: Path to OpenAPI spec file (null if spec is inline in prompt)
- has_inline_spec: true if the OpenAPI spec content is in the prompt itself
- output_file_path: Path to save generated tests (null for default)
- execute_tests: true if should run tests after generation

Response:"""

        messages = [
            {
                "role": "system",
                "content": "Extract parameters as JSON only.",
            },
            {"role": "user", "content": extract_prompt},
        ]

        param_json = ""
        try:
            async for chunk in self.provider.stream_chat(
                messages=messages, temperature=0.1
            ):
                if chunk.chunk_type != "error":
                    param_json += chunk.content

            params = json.loads(param_json.strip())
            spec_file = params.get("spec_file_path")
            inline_spec = params.get("has_inline_spec", False) or has_inline_spec

            # If no file path and no inline spec detected, show error
            if not spec_file and not inline_spec:
                yield StreamChunk(
                    content="Please specify an OpenAPI spec file path or include the spec in your prompt.",
                    chunk_type="error",
                    is_final=True,
                )
                return

            # Handle inline spec
            if inline_spec and not spec_file:
                yield StreamChunk(
                    content="Extracting inline OpenAPI spec from prompt...",
                    chunk_type="thinking",
                )

                # Extract YAML/JSON spec from user input
                spec_content = ""

                # Try to extract from code blocks first
                if "```" in user_input:
                    parts = user_input.split("```")
                    for i, part in enumerate(parts):
                        if i % 2 == 1:  # Inside code block
                            # Remove language identifier if present
                            lines = part.strip().split("\n")
                            if lines[0].lower() in ["yaml", "yml", "json", "openapi"]:
                                spec_content = "\n".join(lines[1:])
                            else:
                                spec_content = part.strip()
                            break

                # If no code block, try to find spec by looking for openapi: or swagger:
                if not spec_content:
                    lines = user_input.split("\n")
                    spec_start = -1
                    for i, line in enumerate(lines):
                        if line.strip().startswith(
                            "openapi:"
                        ) or line.strip().startswith("swagger:"):
                            spec_start = i
                            break

                    if spec_start >= 0:
                        spec_content = "\n".join(lines[spec_start:])

                if not spec_content:
                    yield StreamChunk(
                        content="Could not extract OpenAPI spec from prompt. Please wrap it in code blocks or provide a file path.",
                        chunk_type="error",
                        is_final=True,
                    )
                    return

                # Save spec to temp file for parsing
                import tempfile

                with tempfile.NamedTemporaryFile(
                    mode="w", suffix=".yaml", delete=False
                ) as tmp_file:
                    tmp_file.write(spec_content)
                    spec_file = tmp_file.name

                yield StreamChunk(
                    content="Spec extracted and saved to temporary file",
                    chunk_type="tool_result",
                )

            # Parse OpenAPI spec
            yield StreamChunk(
                content="Parsing OpenAPI spec...",
                chunk_type="tool_call",
                metadata={"tool": "openapi_parser"},
            )

            parse_result = await self.openapi_parser.execute(
                file_path=spec_file, extract="all"
            )

            if not parse_result.success:
                yield StreamChunk(
                    content=f"Failed to parse OpenAPI spec: {parse_result.error}",
                    chunk_type="error",
                    is_final=True,
                )
                return

            yield StreamChunk(
                content=parse_result.output,
                chunk_type="tool_result",
            )

            # Generate pytest code using LLM
            endpoints = parse_result.metadata.get("endpoints", [])

            if not endpoints:
                yield StreamChunk(
                    content="No API endpoints found in specification.",
                    chunk_type="error",
                    is_final=True,
                )
                return

            yield StreamChunk(
                content=f"\nGenerating pytest code for {len(endpoints)} endpoints...",
                chunk_type="thinking",
            )

            code_gen_prompt = f"""Generate comprehensive pytest test code for these API endpoints:

{json.dumps(endpoints[:5], indent=2)}  # First 5 endpoints

Requirements:
1. Use pytest and requests library
2. Include test for each endpoint
3. Test success cases and error cases
4. Use fixtures for common setup
5. Add docstrings
6. Make tests parametrized where appropriate

Generate complete, runnable Python code:"""

            code_gen_messages = [
                {
                    "role": "system",
                    "content": "You are an expert Python test engineer. Generate high-quality pytest code.",
                },
                {"role": "user", "content": code_gen_prompt},
            ]

            generated_code = ""
            async for chunk in self.provider.stream_chat(
                messages=code_gen_messages, temperature=0.2
            ):
                if chunk.chunk_type != "error":
                    generated_code += chunk.content
                    yield StreamChunk(
                        content=chunk.content,
                        chunk_type="text",
                    )

            # Extract code from markdown if present
            if "```python" in generated_code:
                code_parts = generated_code.split("```python")
                if len(code_parts) > 1:
                    generated_code = code_parts[1].split("```")[0].strip()

            # Yield special chunk for save prompt with metadata
            yield StreamChunk(
                content="\n\n💾 Tests generated successfully!",
                chunk_type="save_prompt",
                metadata={
                    "content": generated_code,
                    "default_filename": "test_api_generated.py",
                },
                is_final=True,
            )

        except json.JSONDecodeError:
            yield StreamChunk(
                content="Failed to parse test generation parameters.",
                chunk_type="error",
                is_final=True,
            )
        except Exception as e:
            yield StreamChunk(
                content=f"Error generating tests: {str(e)}",
                chunk_type="error",
                is_final=True,
            )
