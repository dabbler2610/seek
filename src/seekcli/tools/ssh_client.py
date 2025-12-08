"""SSH client tool with connection pooling."""

import asyncio
from typing import Dict, Optional

import paramiko

from seekcli.config import get_settings
from seekcli.tools.base import BaseTool, ToolResult


class SSHClientTool(BaseTool):
    """Tool for SSH connections and remote command execution."""

    def __init__(self):
        """Initialize SSH client tool with connection pool."""
        self.settings = get_settings()
        self._connections: Dict[str, paramiko.SSHClient] = {}

    @property
    def name(self) -> str:
        return "ssh_client"

    @property
    def description(self) -> str:
        return (
            "Connect to remote servers via SSH and execute commands. "
            "Requires: host, username, and private_key_path or password."
        )

    def _get_connection_key(self, host: str, username: str) -> str:
        """Generate unique key for connection pooling."""
        return f"{username}@{host}"

    async def _create_connection(
        self,
        host: str,
        username: str,
        private_key_path: Optional[str] = None,
        password: Optional[str] = None,
        port: int = 22,
    ) -> paramiko.SSHClient:
        """Create new SSH connection."""
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            # Run SSH connection in thread pool (paramiko is synchronous)
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: client.connect(
                    hostname=host,
                    port=port,
                    username=username,
                    key_filename=private_key_path,
                    password=password,
                    timeout=self.settings.ssh_connection_timeout,
                ),
            )
            return client
        except Exception as e:
            client.close()
            raise e

    async def execute(
        self,
        operation: str = "execute",
        host: str = None,
        username: str = None,
        command: str = None,
        private_key_path: Optional[str] = None,
        password: Optional[str] = None,
        port: int = 22,
        **kwargs,
    ) -> ToolResult:
        """Execute SSH operation.

        Args:
            operation: Operation type (execute, connect, disconnect)
            host: SSH host
            username: SSH username
            command: Command to execute
            private_key_path: Path to private key file
            password: SSH password (if not using key)
            port: SSH port

        Returns:
            ToolResult: Operation result
        """
        if not host or not username:
            return ToolResult(
                success=False,
                output=None,
                error="host and username are required",
            )

        conn_key = self._get_connection_key(host, username)

        try:
            if operation == "connect":
                # Create and store connection
                if conn_key not in self._connections:
                    client = await self._create_connection(
                        host, username, private_key_path, password, port
                    )
                    self._connections[conn_key] = client

                return ToolResult(
                    success=True,
                    output=f"Connected to {conn_key}",
                    metadata={"host": host, "username": username},
                )

            elif operation == "execute":
                # Get or create connection
                if conn_key not in self._connections:
                    client = await self._create_connection(
                        host, username, private_key_path, password, port
                    )
                    self._connections[conn_key] = client
                else:
                    client = self._connections[conn_key]

                if not command:
                    return ToolResult(
                        success=False,
                        output=None,
                        error="command is required for execute operation",
                    )

                # Execute command in thread pool
                stdin, stdout, stderr = await asyncio.get_event_loop().run_in_executor(
                    None, client.exec_command, command
                )

                # Read output with timeout
                output = await asyncio.wait_for(
                    asyncio.get_event_loop().run_in_executor(None, stdout.read),
                    timeout=self.settings.ssh_command_timeout,
                )
                error_output = await asyncio.wait_for(
                    asyncio.get_event_loop().run_in_executor(None, stderr.read),
                    timeout=self.settings.ssh_command_timeout,
                )

                exit_code = stdout.channel.recv_exit_status()

                result_output = output.decode("utf-8")
                result_error = error_output.decode("utf-8")

                return ToolResult(
                    success=exit_code == 0,
                    output=result_output,
                    error=result_error if exit_code != 0 else None,
                    metadata={
                        "exit_code": exit_code,
                        "host": host,
                        "command": command,
                    },
                )

            elif operation == "disconnect":
                if conn_key in self._connections:
                    client = self._connections[conn_key]
                    await asyncio.get_event_loop().run_in_executor(None, client.close)
                    del self._connections[conn_key]

                return ToolResult(
                    success=True,
                    output=f"Disconnected from {conn_key}",
                )

            else:
                return ToolResult(
                    success=False,
                    output=None,
                    error=f"Unknown operation: {operation}",
                )

        except asyncio.TimeoutError:
            return ToolResult(
                success=False,
                output=None,
                error=f"SSH operation timed out after {self.settings.ssh_command_timeout}s",
            )
        except Exception as e:
            return ToolResult(success=False, output=None, error=f"SSH error: {str(e)}")

    async def cleanup(self):
        """Close all SSH connections."""
        for client in self._connections.values():
            try:
                await asyncio.get_event_loop().run_in_executor(None, client.close)
            except Exception:
                pass
        self._connections.clear()
