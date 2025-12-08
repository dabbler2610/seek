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

        extract_prompt = f"""Extract parameters from this OpenAPI test request:
"{user_input}"

Provide JSON with:
- spec_file_path: Path to OpenAPI spec file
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

            if not spec_file:
                yield StreamChunk(
                    content="Please specify an OpenAPI spec file path.",
                    chunk_type="error",
                    is_final=True,
                )
                return

            # Parse OpenAPI spec
            yield StreamChunk(
                content=f"Parsing OpenAPI spec: {spec_file}",
                chunk_type="tool_call",
                metadata={"tool": "openapi_parser", "file": spec_file},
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

            # Save to file
            output_file = params.get("output_file_path") or "test_api_generated.py"

            yield StreamChunk(
                content=f"\n\nSaving tests to: {output_file}",
                chunk_type="thinking",
            )

            save_result = await self.file_ops.execute(
                operation="write", file_path=output_file, content=generated_code
            )

            if save_result.success:
                yield StreamChunk(
                    content=f"\n✅ Tests saved to {output_file}",
                    chunk_type="text",
                )

                # Execute tests if requested
                if params.get("execute_tests"):
                    yield StreamChunk(
                        content="\n\nExecuting tests in sandbox...",
                        chunk_type="tool_call",
                        metadata={"tool": "code_executor"},
                    )

                    exec_result = await self.code_executor.execute(
                        code=generated_code, language="python"
                    )

                    if exec_result.success:
                        yield StreamChunk(
                            content=f"\n\n📊 Test Results:\n{exec_result.output}",
                            chunk_type="tool_result",
                            is_final=True,
                        )
                    else:
                        yield StreamChunk(
                            content=f"\n\n⚠️ Test execution failed:\n{exec_result.error}",
                            chunk_type="error",
                            is_final=True,
                        )
                else:
                    yield StreamChunk(
                        content="",
                        chunk_type="text",
                        is_final=True,
                    )
            else:
                yield StreamChunk(
                    content=f"Failed to save tests: {save_result.error}",
                    chunk_type="error",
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
