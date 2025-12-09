"""Remote Connect Agent - SSH connections and remote command execution."""

from typing import AsyncIterator, Dict, List, Optional

from seekcli.agents.base import BaseAgent
from seekcli.providers import get_provider
from seekcli.providers.base import StreamChunk
from seekcli.tools.ssh_client import SSHClientTool


class RemoteConnectAgent(BaseAgent):
    """Agent for SSH connections and remote command execution."""

    def __init__(self):
        """Initialize remote connect agent."""
        self.provider = get_provider()
        self.ssh_tool = SSHClientTool()

    @property
    def name(self) -> str:
        return "remote_connect"

    @property
    def description(self) -> str:
        return (
            "Connect to remote servers via SSH and execute commands. "
            "Handles SSH authentication with keys or passwords."
        )

    @property
    def keywords(self) -> List[str]:
        return [
            "ssh",
            "remote",
            "connect",
            "server",
            "execute command",
            "remote command",
            "login",
        ]

    async def process(
        self, user_input: str, context: Optional[Dict] = None
    ) -> AsyncIterator[StreamChunk]:
        """Process SSH connection and command execution request.

        Args:
            user_input: User's SSH request
            context: Optional context with credentials

        Yields:
            StreamChunk: Streaming response with tool execution
        """
        # Thinking phase
        yield StreamChunk(
            content="Analyzing SSH connection request...",
            chunk_type="thinking",
        )

        # Extract parameters from user input using LLM
        extract_prompt = f"""Extract SSH connection parameters from this request:
"{user_input}"

Provide a JSON response with these fields (use null if not specified):
- host: SSH host/IP
- username: SSH username
- password: SSH password (if provided in the request)
- private_key_path: Path to SSH private key (if mentioned)
- command: Command to execute (if any)
- port: SSH port (default 22)

Response:"""

        messages = [
            {
                "role": "system",
                "content": "You are a parameter extraction assistant. Always respond with valid JSON only.",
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

            # Parse parameters
            import json

            params = json.loads(param_json.strip())

            host = params.get("host")
            username = params.get("username")
            command = params.get("command")
            port = params.get("port", 22)

            if not host or not username:
                yield StreamChunk(
                    content="Missing required parameters: host and username are required.",
                    chunk_type="error",
                    is_final=True,
                )
                return

            # Get credentials from extracted params or context
            password = params.get("password")
            private_key_path = params.get("private_key_path")

            # Check context for additional credentials if not in params
            if context and not (password or private_key_path):
                credentials = context.get("ssh_credentials", {})
                private_key_path = credentials.get("private_key_path")
                password = credentials.get("password")

            # Execute SSH operation
            if command:
                yield StreamChunk(
                    content=f"Executing SSH command: {command}",
                    chunk_type="tool_call",
                    metadata={"tool_name": "ssh_client", "operation": "execute"},
                )

                result = await self.ssh_tool.execute(
                    operation="execute",
                    host=host,
                    username=username,
                    command=command,
                    private_key_path=private_key_path,
                    password=password,
                    port=port,
                )

                if result.success:
                    yield StreamChunk(
                        content=f"Command executed successfully:\n{result.output}",
                        chunk_type="tool_result",
                    )

                    # Generate final answer
                    yield StreamChunk(
                        content=f"\n✅ SSH command completed on {host}",
                        chunk_type="text",
                        is_final=True,
                    )
                else:
                    yield StreamChunk(
                        content=f"SSH command failed: {result.error}",
                        chunk_type="error",
                        is_final=True,
                    )
            else:
                # Just test connection
                yield StreamChunk(
                    content=f"Testing SSH connection to {username}@{host}...",
                    chunk_type="tool_call",
                    metadata={"tool_name": "ssh_client", "operation": "connect"},
                )

                result = await self.ssh_tool.execute(
                    operation="connect",
                    host=host,
                    username=username,
                    private_key_path=private_key_path,
                    password=password,
                    port=port,
                )

                if result.success:
                    yield StreamChunk(
                        content=f"✅ Successfully connected to {username}@{host}",
                        chunk_type="text",
                        is_final=True,
                    )
                else:
                    yield StreamChunk(
                        content=f"Connection failed: {result.error}",
                        chunk_type="error",
                        is_final=True,
                    )

        except json.JSONDecodeError:
            yield StreamChunk(
                content="Failed to parse SSH parameters from request.",
                chunk_type="error",
                is_final=True,
            )
        except Exception as e:
            yield StreamChunk(
                content=f"Error processing SSH request: {str(e)}",
                chunk_type="error",
                is_final=True,
            )

    async def cleanup(self):
        """Cleanup SSH connections."""
        await self.ssh_tool.cleanup()
