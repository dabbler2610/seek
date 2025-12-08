"""File operations tool."""

import aiofiles
from pathlib import Path
from typing import Optional

from seekcli.tools.base import BaseTool, ToolResult


class FileOperationsTool(BaseTool):
    """Tool for reading and writing files."""

    @property
    def name(self) -> str:
        return "file_operations"

    @property
    def description(self) -> str:
        return "Read and write files. Operations: read, write, exists"

    async def execute(
        self, operation: str, file_path: str, content: Optional[str] = None, **kwargs
    ) -> ToolResult:
        """Execute file operation.

        Args:
            operation: Operation type (read, write, exists)
            file_path: Path to file
            content: Content to write (for write operation)

        Returns:
            ToolResult: Operation result
        """
        try:
            path = Path(file_path).expanduser()

            if operation == "read":
                if not path.exists():
                    return ToolResult(
                        success=False,
                        output=None,
                        error=f"File not found: {file_path}",
                    )

                async with aiofiles.open(path, "r") as f:
                    content = await f.read()

                return ToolResult(
                    success=True,
                    output=content,
                    metadata={"size": len(content), "path": str(path)},
                )

            elif operation == "write":
                if content is None:
                    return ToolResult(
                        success=False,
                        output=None,
                        error="Content is required for write operation",
                    )

                # Create parent directories if needed
                path.parent.mkdir(parents=True, exist_ok=True)

                async with aiofiles.open(path, "w") as f:
                    await f.write(content)

                return ToolResult(
                    success=True,
                    output=f"Written {len(content)} bytes to {file_path}",
                    metadata={"size": len(content), "path": str(path)},
                )

            elif operation == "exists":
                exists = path.exists()
                return ToolResult(
                    success=True,
                    output=exists,
                    metadata={"path": str(path), "exists": exists},
                )

            else:
                return ToolResult(
                    success=False,
                    output=None,
                    error=f"Unknown operation: {operation}",
                )

        except Exception as e:
            return ToolResult(
                success=False, output=None, error=f"File operation error: {str(e)}"
            )
