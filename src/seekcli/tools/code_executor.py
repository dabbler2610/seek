"""Code executor tool using E2B sandbox (or fallback local execution)."""

import asyncio
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from seekcli.config import get_settings
from seekcli.tools.base import BaseTool, ToolResult


class CodeExecutorTool(BaseTool):
    """Tool for executing code in a sandbox environment."""

    def __init__(self):
        """Initialize code executor."""
        self.settings = get_settings()
        self.e2b_available = bool(self.settings.e2b_api_key)

    @property
    def name(self) -> str:
        return "code_executor"

    @property
    def description(self) -> str:
        return (
            "Execute Python code safely in a sandbox environment. "
            "Returns stdout, stderr, and exit code."
        )

    async def _execute_local(self, code: str, timeout: int) -> ToolResult:
        """Execute code locally using subprocess (fallback)."""
        try:
            # Create temp file
            with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
                f.write(code)
                temp_path = f.name

            try:
                # Execute in subprocess with timeout
                process = await asyncio.create_subprocess_exec(
                    "python",
                    temp_path,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )

                try:
                    stdout, stderr = await asyncio.wait_for(
                        process.communicate(), timeout=timeout
                    )

                    return ToolResult(
                        success=process.returncode == 0,
                        output=stdout.decode("utf-8"),
                        error=(
                            stderr.decode("utf-8") if process.returncode != 0 else None
                        ),
                        metadata={
                            "exit_code": process.returncode,
                            "execution_mode": "local",
                        },
                    )

                except asyncio.TimeoutError:
                    process.kill()
                    return ToolResult(
                        success=False,
                        output=None,
                        error=f"Execution timed out after {timeout}s",
                    )

            finally:
                # Cleanup temp file
                Path(temp_path).unlink(missing_ok=True)

        except Exception as e:
            return ToolResult(
                success=False, output=None, error=f"Local execution error: {str(e)}"
            )

    async def _execute_e2b(self, code: str, timeout: int) -> ToolResult:
        """Execute code in E2B sandbox (requires API key)."""
        try:
            # Import E2B lazily
            from e2b_code_interpreter import AsyncCodeInterpreter

            async with AsyncCodeInterpreter(
                api_key=self.settings.e2b_api_key
            ) as sandbox:
                execution = await sandbox.notebook.exec_cell(code, timeout=timeout)

                # Combine all outputs
                output_lines = []
                error_lines = []

                for result in execution.results:
                    if hasattr(result, "text"):
                        output_lines.append(result.text)
                    elif hasattr(result, "html"):
                        output_lines.append(result.html)

                if execution.error:
                    error_lines.append(str(execution.error))

                return ToolResult(
                    success=not execution.error,
                    output="\n".join(output_lines) if output_lines else "",
                    error="\n".join(error_lines) if error_lines else None,
                    metadata={
                        "execution_mode": "e2b_sandbox",
                        "logs": execution.logs,
                    },
                )

        except ImportError:
            # Fall back to local if E2B not installed
            return await self._execute_local(code, timeout)
        except Exception as e:
            return ToolResult(
                success=False, output=None, error=f"E2B execution error: {str(e)}"
            )

    async def execute(
        self,
        code: str,
        language: str = "python",
        timeout: Optional[int] = None,
        **kwargs,
    ) -> ToolResult:
        """Execute code in sandbox.

        Args:
            code: Code to execute
            language: Programming language (currently only Python)
            timeout: Execution timeout in seconds

        Returns:
            ToolResult: Execution result
        """
        if language != "python":
            return ToolResult(
                success=False,
                output=None,
                error=f"Language '{language}' not supported. Only Python is supported.",
            )

        if not code or not code.strip():
            return ToolResult(
                success=False,
                output=None,
                error="Code cannot be empty",
            )

        timeout = timeout or self.settings.sandbox_timeout

        # Use E2B if available, otherwise local execution
        if self.e2b_available:
            return await self._execute_e2b(code, timeout)
        else:
            return await self._execute_local(code, timeout)
