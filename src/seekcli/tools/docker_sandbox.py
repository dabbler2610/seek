"""Docker Sandbox Tool - Execute code in isolated Docker containers."""

import asyncio
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from seekcli.tools.base import BaseTool, ToolResult


class DockerSandboxTool(BaseTool):
    """Tool for executing code in Docker containers."""

    def __init__(self):
        """Initialize Docker sandbox tool."""
        super().__init__()
        self._docker_cmd = (
            "docker"  # Default, will be updated by _check_docker_available
        )
        self._check_docker_available()

    @property
    def name(self) -> str:
        return "docker_sandbox"

    @property
    def description(self) -> str:
        return (
            "Execute code in isolated Docker containers. "
            "Supports Python with automatic dependency installation."
        )

    def _is_in_devcontainer(self) -> bool:
        """Check if running inside a devcontainer.

        Returns:
            bool: True if inside a devcontainer
        """
        # Check for common devcontainer indicators
        return (
            os.path.exists("/.dockerenv")
            or os.path.exists("/run/.containerenv")
            or os.path.exists("/.devcontainer")
            or os.getenv("REMOTE_CONTAINERS") == "true"
            or os.getenv("CODESPACES") == "true"
        )

    def _check_docker_available(self) -> bool:
        """Check if Docker is available on the system.

        Returns:
            bool: True if Docker is available

        Raises:
            RuntimeError: If Docker is not available
        """
        try:
            # Try to find a working Docker binary
            docker_paths = ["/usr/bin/docker", "/usr/local/bin/docker", "docker"]

            for docker_path in docker_paths:
                try:
                    # Check if docker command exists
                    result = subprocess.run(
                        [docker_path, "--version"],
                        capture_output=True,
                        text=True,
                        timeout=5,
                    )

                    if result.returncode != 0:
                        continue

                    # Check if Docker daemon is accessible
                    ps_result = subprocess.run(
                        [docker_path, "ps"],
                        capture_output=True,
                        text=True,
                        timeout=5,
                    )

                    if ps_result.returncode == 0:
                        # Found working docker!
                        self._docker_cmd = docker_path
                        return True

                    # Check for version mismatch error
                    if (
                        "too old" in ps_result.stderr
                        or "upgrade your client" in ps_result.stderr
                    ):
                        continue  # Try next docker path

                except (FileNotFoundError, subprocess.SubprocessError):
                    continue

            # If we get here, no working Docker was found
            # Check default docker command for better error messages
            result = subprocess.run(
                ["docker", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode != 0:
                raise RuntimeError(
                    "Docker is not installed. Please install Docker to use the sandbox feature."
                )

            # Docker exists but daemon is not accessible
            ps_result = subprocess.run(
                ["docker", "ps"],
                capture_output=True,
                text=True,
                timeout=5,
            )

            in_devcontainer = self._is_in_devcontainer()
            error_msg = ps_result.stderr.strip()

            # Check for version mismatch
            if "too old" in error_msg or "upgrade your client" in error_msg:
                if in_devcontainer:
                    raise RuntimeError(
                        "Docker client version mismatch in devcontainer.\n\n"
                        "The Docker CLI installed by devcontainer features is outdated.\n"
                        "To fix this:\n"
                        "1. Run: curl -fsSL https://get.docker.com | sh\n"
                        "2. Ensure /usr/bin/docker is in your PATH before /usr/local/bin\n"
                        '3. Add to your shell config: export PATH="/usr/bin:$PATH"\n'
                        "4. Restart your terminal or rebuild container\n\n"
                        f"Error: {error_msg}"
                    )
                else:
                    raise RuntimeError(
                        f"Docker client version is too old.\n"
                        f"Please update Docker to a newer version.\n"
                        f"Error: {error_msg}"
                    )

            if in_devcontainer:
                raise RuntimeError(
                    "Docker daemon not accessible from devcontainer.\n\n"
                    "To enable Docker in your devcontainer:\n"
                    "1. Update .devcontainer/devcontainer.json with:\n"
                    '   "mounts": ["source=/var/run/docker.sock,target=/var/run/docker.sock,type=bind"],\n'
                    '   "features": {"ghcr.io/devcontainers/features/docker-outside-of-docker:1": {}}\n'
                    "2. Rebuild container: Ctrl+Shift+P → 'Dev Containers: Rebuild Container'\n\n"
                    "See DEVCONTAINER_DOCKER_SETUP.md for detailed instructions."
                )
            else:
                raise RuntimeError(
                    f"Docker daemon not accessible: {error_msg}\n\n"
                    "Ensure Docker is running: sudo systemctl start docker"
                )

        except (subprocess.SubprocessError, FileNotFoundError):
            in_devcontainer = self._is_in_devcontainer()
            if in_devcontainer:
                raise RuntimeError(
                    "Docker not found in devcontainer.\n\n"
                    "To enable Docker in your devcontainer:\n"
                    "1. Copy .devcontainer/devcontainer.docker-enabled.json to devcontainer.json\n"
                    "2. Rebuild container: Ctrl+Shift+P → 'Dev Containers: Rebuild Container'\n\n"
                    "See DEVCONTAINER_DOCKER_SETUP.md for detailed instructions."
                )
            else:
                raise RuntimeError(
                    "Docker is not installed.\n\n"
                    "Install Docker:\n"
                    "  - Linux: sudo apt-get install docker.io\n"
                    "  - Mac: brew install --cask docker\n"
                    "  - Windows: Install Docker Desktop\n\n"
                    "Then ensure Docker daemon is running."
                )

    async def execute(
        self,
        test_script: str = "",
        server_script: Optional[str] = None,
        requirements: Optional[str] = None,
        timeout: int = 300,
        **kwargs,
    ) -> ToolResult:
        """Execute test script in Docker sandbox with optional server.

        Args:
            test_script: Python test script content
            server_script: Optional server script to run alongside tests
            requirements: Optional requirements.txt content for dependencies
            timeout: Timeout in seconds (default: 300)

        Returns:
            ToolResult: Execution result with output/error
        """
        try:
            # Create temporary directory for sandbox files
            with tempfile.TemporaryDirectory() as tmpdir:
                tmppath = Path(tmpdir)

                # Write test script
                test_file = tmppath / "test_api.py"
                test_file.write_text(test_script)

                # Write server script if provided
                if server_script:
                    server_file = tmppath / "server.py"
                    server_file.write_text(server_script)

                # Write requirements
                req_file = tmppath / "requirements.txt"
                if requirements:
                    req_file.write_text(requirements)
                else:
                    # Default requirements for API testing
                    req_file.write_text(
                        "pytest>=7.0.0\n"
                        "requests>=2.28.0\n"
                        "flask>=2.0.0\n"
                        "flask-cors>=4.0.0\n"
                    )

                # Create Dockerfile
                dockerfile = tmppath / "Dockerfile"
                dockerfile_content = self._generate_dockerfile(
                    has_server=server_script is not None
                )
                dockerfile.write_text(dockerfile_content)

                # Create entrypoint script
                entrypoint = tmppath / "entrypoint.sh"
                entrypoint_content = self._generate_entrypoint(
                    has_server=server_script is not None
                )
                entrypoint.write_text(entrypoint_content)
                entrypoint.chmod(0o755)

                # Build Docker image
                image_name = f"seekcli-sandbox-{os.getpid()}"
                build_result = await self._build_image(tmppath, image_name)
                if not build_result.success:
                    return build_result

                # Run container
                run_result = await self._run_container(image_name, timeout=timeout)

                # Cleanup image
                await self._cleanup_image(image_name)

                return run_result

        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Docker sandbox execution failed: {str(e)}",
            )

    def _generate_dockerfile(self, has_server: bool = False) -> str:
        """Generate Dockerfile content.

        Args:
            has_server: Whether a server script is included

        Returns:
            str: Dockerfile content
        """
        return f"""FROM python:3.11-slim

WORKDIR /sandbox

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    curl \\
    && rm -rf /var/lib/apt/lists/*

# Copy files
COPY requirements.txt .
COPY test_api.py .
{"COPY server.py ." if has_server else ""}
COPY entrypoint.sh .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Set entrypoint
ENTRYPOINT ["/sandbox/entrypoint.sh"]
"""

    def _generate_entrypoint(self, has_server: bool = False) -> str:
        """Generate entrypoint script.

        Args:
            has_server: Whether to start a server

        Returns:
            str: Entrypoint script content
        """
        if has_server:
            return """#!/bin/bash
set -e

echo "Starting server..."
python server.py > /tmp/server.log 2>&1 &
SERVER_PID=$!

# Wait for server to be ready
echo "Waiting for server to start..."
sleep 3

# Check if server is running
if ! kill -0 $SERVER_PID 2>/dev/null; then
    echo "ERROR: Server failed to start"
    cat /tmp/server.log
    exit 1
fi

echo "Server started (PID: $SERVER_PID)"
echo "Running tests..."

# Run tests
pytest test_api.py -v --tb=short

# Capture test exit code
TEST_EXIT=$?

# Always show server logs
echo ""
echo "Stopping server..."
kill $SERVER_PID 2>/dev/null || true
wait $SERVER_PID 2>/dev/null || true

echo ""
echo "=============== Server Logs ==============="
cat /tmp/server.log 2>/dev/null || echo "No server logs available"
echo "==========================================="

exit $TEST_EXIT
"""
        else:
            return """#!/bin/bash
set -e

echo "Running tests..."
pytest test_api.py -v --tb=short
"""

    async def _build_image(self, build_context: Path, image_name: str) -> ToolResult:
        """Build Docker image.

        Args:
            build_context: Path to build context directory
            image_name: Name for the image

        Returns:
            ToolResult: Build result
        """
        try:
            process = await asyncio.create_subprocess_exec(
                self._docker_cmd,
                "build",
                "-t",
                image_name,
                str(build_context),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=120)

            if process.returncode != 0:
                return ToolResult(
                    success=False,
                    output=stdout.decode("utf-8", errors="ignore"),
                    error=f"Docker build failed: {stderr.decode('utf-8', errors='ignore')}",
                )

            return ToolResult(
                success=True,
                output=f"Docker image built: {image_name}",
                error="",
            )

        except asyncio.TimeoutError:
            return ToolResult(
                success=False,
                output="",
                error="Docker build timed out after 120 seconds",
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Docker build error: {str(e)}",
            )

    async def _run_container(self, image_name: str, timeout: int = 300) -> ToolResult:
        """Run Docker container.

        Args:
            image_name: Name of the image to run
            timeout: Timeout in seconds

        Returns:
            ToolResult: Execution result
        """
        try:
            process = await asyncio.create_subprocess_exec(
                self._docker_cmd,
                "run",
                "--rm",
                "--network",
                "bridge",
                image_name,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=timeout
            )

            output = stdout.decode("utf-8", errors="ignore")
            error = stderr.decode("utf-8", errors="ignore")

            success = process.returncode == 0

            return ToolResult(
                success=success,
                output=output,
                error=error if not success else "",
            )

        except asyncio.TimeoutError:
            return ToolResult(
                success=False,
                output="",
                error=f"Docker container execution timed out after {timeout} seconds",
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Docker run error: {str(e)}",
            )

    async def _cleanup_image(self, image_name: str) -> None:
        """Remove Docker image.

        Args:
            image_name: Name of the image to remove
        """
        try:
            await asyncio.create_subprocess_exec(
                self._docker_cmd,
                "rmi",
                "-f",
                image_name,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
        except Exception:
            # Ignore cleanup errors
            pass
