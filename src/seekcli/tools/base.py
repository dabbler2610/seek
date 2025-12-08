"""Base tool interface for agent tools."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class ToolResult:
    """Result from tool execution.

    Attributes:
        success: Whether tool executed successfully
        output: Tool output (string or structured data)
        error: Error message if failed
        metadata: Additional metadata
    """

    success: bool
    output: Any
    error: Optional[str] = None
    metadata: Optional[Dict] = None


class BaseTool(ABC):
    """Abstract base class for tools.

    Tools are reusable components that agents can use to perform
    specific operations (file I/O, API calls, code execution, etc.).
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Tool name."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Tool description for LLM understanding."""
        pass

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """Execute the tool with given parameters.

        Args:
            **kwargs: Tool-specific parameters

        Returns:
            ToolResult: Execution result
        """
        pass

    def to_langchain_tool(self) -> Dict:
        """Convert to LangChain tool format."""
        return {
            "name": self.name,
            "description": self.description,
        }
