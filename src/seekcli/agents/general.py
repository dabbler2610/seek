"""General purpose agent for chat and simple queries."""

from typing import AsyncIterator, Dict, List, Optional

from seekcli.agents.base import BaseAgent
from seekcli.providers import get_provider
from seekcli.providers.base import StreamChunk


class GeneralAgent(BaseAgent):
    """General purpose conversational agent."""

    def __init__(self):
        """Initialize general agent."""
        self.provider = get_provider()

    @property
    def name(self) -> str:
        return "general"

    @property
    def description(self) -> str:
        return "General purpose conversational agent for questions and chat"

    @property
    def keywords(self) -> List[str]:
        return []  # Matches any input (fallback agent)

    async def process(
        self, user_input: str, context: Optional[Dict] = None
    ) -> AsyncIterator[StreamChunk]:
        """Process general chat request.

        Args:
            user_input: User's query
            context: Optional conversation context

        Yields:
            StreamChunk: Streaming response
        """
        # Build conversation messages
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful AI assistant in a terminal application. "
                    "Provide clear, concise answers. Format code with markdown code blocks."
                ),
            },
            {"role": "user", "content": user_input},
        ]

        # Stream response from LLM
        try:
            async for chunk in self.provider.stream_chat(messages=messages):
                yield chunk
        except Exception as e:
            yield StreamChunk(
                content=f"Error: {str(e)}",
                chunk_type="error",
                is_final=True,
            )
