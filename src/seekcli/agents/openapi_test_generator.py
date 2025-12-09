"""OpenAPI Test Generator Agent - generates pytest code from OpenAPI specs."""

from typing import AsyncIterator, Dict, List, Optional

from seekcli.agents.base import BaseAgent
from seekcli.providers import get_provider
from seekcli.providers.base import StreamChunk
from seekcli.tools.docker_sandbox import DockerSandboxTool
from seekcli.tools.file_ops import FileOperationsTool
from seekcli.tools.openapi_parser import OpenAPIParserTool


class OpenAPITestGeneratorAgent(BaseAgent):
    """Agent for generating pytest code from OpenAPI specifications."""

    def __init__(self):
        """Initialize OpenAPI test generator agent."""
        self.provider = get_provider()
        self.openapi_parser = OpenAPIParserTool()
        self.docker_sandbox = DockerSandboxTool()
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
                metadata={"tool_name": "openapi_parser"},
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

CRITICAL REQUIREMENTS - Tests MUST be executable without failures:
1. Use pytest and requests library
2. Define BASE_URL as a pytest fixture that returns "http://127.0.0.1:8000"
3. All test functions MUST accept 'client' or 'base_url' fixture parameter
4. Use @pytest.fixture with proper scope for setup
5. Include proper error handling - tests should FAIL gracefully, not CRASH
6. Extract port/host from fixture - NEVER hardcode URLs in test functions
7. Use parametrized tests with @pytest.mark.parametrize for multiple cases
8. Add comprehensive docstrings explaining what each test validates
9. Include both success cases (2xx responses) and error cases (4xx, 5xx)
10. Validate response structure, status codes, and content types

STRUCTURE EXAMPLE:
```python
import pytest
import requests

@pytest.fixture(scope="module")
def base_url():
    \"\"\"Base URL for API server.\"\"\"
    return "http://127.0.0.1:8000"

@pytest.fixture(scope="module")
def client(base_url):
    \"\"\"HTTP client with base URL configured.\"\"\"
    # Return a simple wrapper or just use requests with base_url
    return requests.Session()

def test_endpoint_name(client, base_url):
    \"\"\"Test description.\"\"\"
    response = client.get(f"{{base_url}}/path")
    assert response.status_code == 200
```

CRITICAL:
- ALL tests must use fixtures for base URL (never hardcode "http://127.0.0.1:5000" or any port)
- ALL tests must have proper try-except or rely on pytest's assertion handling
- Tests should validate behavior, not crash on connection issues
- Use parametrize for testing multiple inputs/scenarios

Generate complete, production-ready pytest code:"""

            code_gen_messages = [
                {
                    "role": "system",
                    "content": (
                        "You are an expert Python test engineer specializing in API testing. "
                        "Generate high-quality, production-ready pytest code that follows best practices. "
                        "Tests MUST be executable and use fixtures for configuration. "
                        "NEVER hardcode URLs or ports in test functions. "
                        "All tests must use base_url fixture and proper error handling."
                    ),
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

            # Generate Flask server from spec
            yield StreamChunk(
                content="\n\n🔧 Generating Flask server from spec...",
                chunk_type="thinking",
            )

            server_code = await self._generate_server(endpoints)

            yield StreamChunk(
                content="Server generated successfully",
                chunk_type="tool_result",
            )

            # Store both test and server code for potential execution
            # Yield special chunk for save prompt with metadata including execution option
            yield StreamChunk(
                content="\n\n💾 Tests and server generated successfully!",
                chunk_type="save_prompt",
                metadata={
                    "content": generated_code,
                    "server_content": server_code,
                    "spec_file": spec_file,
                    "default_filename": "test_api_generated.py",
                    "can_execute": True,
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

    async def _generate_server(self, endpoints: List[Dict]) -> str:
        """Generate a Flask server implementation from endpoints.

        Args:
            endpoints: List of endpoint definitions from OpenAPI spec

        Returns:
            str: Flask server code
        """
        import json

        server_gen_prompt = f"""Generate a simple Flask server implementation for these API endpoints:

{json.dumps(endpoints[:10], indent=2)}

CRITICAL REQUIREMENTS:
1. Use Flask framework
2. Enable CORS for all routes using flask-cors
3. Return example responses matching the OpenAPI spec schemas
4. Use appropriate HTTP status codes (200, 201, 400, 404, etc.)
5. MUST run on port 8000 (use app.run(host='0.0.0.0', port=8000))
6. Include proper error handling for invalid requests
7. Make responses realistic but simple (use example data)
8. Include Content-Type: application/json headers
9. Support all HTTP methods defined in the spec (GET, POST, PUT, DELETE, etc.)

STRUCTURE EXAMPLE:
```python
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route('/path', methods=['GET', 'POST'])
def endpoint_name():
    if request.method == 'GET':
        return jsonify({{"key": "value"}}), 200
    # ... handle other methods

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
```

Generate complete, production-ready Flask server code:"""

        server_gen_messages = [
            {
                "role": "system",
                "content": (
                    "You are an expert Flask developer. Generate clean, production-ready server code. "
                    "CRITICAL: Server MUST run on port 8000 exactly. "
                    "Use app.run(host='0.0.0.0', port=8000, debug=True) in __main__ block."
                ),
            },
            {"role": "user", "content": server_gen_prompt},
        ]

        server_code = ""
        async for chunk in self.provider.stream_chat(
            messages=server_gen_messages, temperature=0.2
        ):
            if chunk.chunk_type != "error":
                server_code += chunk.content

        # Extract code from markdown if present
        if "```python" in server_code:
            code_parts = server_code.split("```python")
            if len(code_parts) > 1:
                server_code = code_parts[1].split("```")[0].strip()

        return server_code

    async def execute_tests_in_sandbox(
        self,
        test_code: str,
        server_code: str,
        requirements: Optional[str] = None,
    ) -> AsyncIterator[StreamChunk]:
        """Execute tests in Docker sandbox with server.

        Args:
            test_code: Python test code
            server_code: Flask server code
            requirements: Optional requirements.txt content

        Yields:
            StreamChunk: Execution progress and results
        """
        yield StreamChunk(
            content="\n\n🐳 Setting up Docker sandbox...",
            chunk_type="tool_call",
            metadata={"tool_name": "docker_sandbox"},
        )

        try:
            result = await self.docker_sandbox.execute(
                test_script=test_code,
                server_script=server_code,
                requirements=requirements,
                timeout=300,
            )

            if result.success:
                yield StreamChunk(
                    content=f"\n\n✅ Tests executed successfully in Docker!\n\n{result.output}",
                    chunk_type="tool_result",
                    is_final=True,
                )
            else:
                yield StreamChunk(
                    content=f"\n\n⚠️  Test execution completed with errors:\n\n{result.output}\n\n{result.error}",
                    chunk_type="error",
                    is_final=True,
                )

        except Exception as e:
            yield StreamChunk(
                content=f"\n\n❌ Docker execution failed: {str(e)}",
                chunk_type="error",
                is_final=True,
            )
