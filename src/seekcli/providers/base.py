"""Base provider interface for LLM streaming."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, Dict, List, Optional


@dataclass
class StreamChunk:
    """Represents a chunk of streaming LLM response.

    Attributes:
        content: Text content of the chunk
        chunk_type: Type of chunk (text, thinking, tool_call, tool_result, error)
        metadata: Additional metadata (tool name, reasoning, etc.)
        is_final: Whether this is the final chunk
    """

    content: str
    chunk_type: str = "text"  # text, thinking, tool_call, tool_result, error
    metadata: Optional[Dict] = None
    is_final: bool = False


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers.

    All providers must implement this interface to ensure consistent
    streaming behavior across different LLM backends.
    """

    @abstractmethod
    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[Dict]] = None,
    ) -> AsyncIterator[StreamChunk]:
        """Stream chat completion responses.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            tools: Optional list of tool definitions for function calling

        Yields:
            StreamChunk: Chunks of the streaming response

        Raises:
            ProviderError: If the provider encounters an error
        """
        pass

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if the provider is available and configured.

        Returns:
            bool: True if provider can be used, False otherwise
        """
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """Get the current model name being used.

        Returns:
            str: Model identifier
        """
        pass


class ProviderError(Exception):
    """Base exception for provider errors."""

    pass


class ProviderUnavailableError(ProviderError):
    """Raised when provider is not available or misconfigured."""

    pass


class ProviderTimeoutError(ProviderError):
    """Raised when provider request times out."""

    pass
