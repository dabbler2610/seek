"""Base agent class."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, AsyncIterator, Dict, List, Optional

from seekcli.providers.base import StreamChunk


@dataclass
class AgentResult:
    """Result from agent execution.

    Attributes:
        success: Whether agent completed successfully
        output: Agent output/answer
        error: Error message if failed
        metadata: Additional metadata (tool calls, reasoning, etc.)
    """

    success: bool
    output: str
    error: Optional[str] = None
    metadata: Optional[Dict] = None


class BaseAgent(ABC):
    """Abstract base class for specialized agents."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Agent name."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Agent description and capabilities."""
        pass

    @property
    @abstractmethod
    def keywords(self) -> List[str]:
        """Keywords for intent routing."""
        pass

    @abstractmethod
    async def process(
        self, user_input: str, context: Optional[Dict] = None
    ) -> AsyncIterator[StreamChunk]:
        """Process user request and stream results.

        Args:
            user_input: User's natural language request
            context: Optional context from previous interactions

        Yields:
            StreamChunk: Streaming response chunks (thinking, tool_call, result, answer, error)
        """
        pass

    def matches_intent(self, user_input: str) -> bool:
        """Check if this agent can handle the user's intent.

        Args:
            user_input: User's input text

        Returns:
            bool: True if agent matches the intent
        """
        user_lower = user_input.lower()
        return any(keyword in user_lower for keyword in self.keywords)
