"""Ollama LLM provider implementation with streaming support."""

import json
from typing import AsyncIterator, Dict, List, Optional

import httpx

from seekcli.config import get_settings
from seekcli.providers.base import (
    BaseLLMProvider,
    ProviderError,
    ProviderTimeoutError,
    ProviderUnavailableError,
    StreamChunk,
)


class OllamaProvider(BaseLLMProvider):
    """Ollama provider with streaming chat completion."""

    def __init__(self):
        """Initialize Ollama provider with settings."""
        self.settings = get_settings()
        self.base_url = self.settings.get_ollama_base_url()
        self.model = self.settings.ollama_model
        self.api_key = self.settings.ollama_api_key
        self._client: Optional[httpx.AsyncClient] = None

    def _get_client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client with connection pooling."""
        if self._client is None:
            headers = {}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=httpx.Timeout(300.0, connect=10.0),
                limits=httpx.Limits(max_keepalive_connections=5, max_connections=10),
            )
        return self._client

    async def close(self):
        """Close the HTTP client and cleanup connections."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def is_available(self) -> bool:
        """Check if Ollama server is running and accessible."""
        try:
            client = self._get_client()
            response = await client.get("/api/tags", timeout=5.0)
            return response.status_code == 200
        except Exception:
            return False

    def get_model_name(self) -> str:
        """Get current Ollama model name."""
        return self.model

    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[Dict]] = None,
    ) -> AsyncIterator[StreamChunk]:
        """Stream chat completion from Ollama.

        Args:
            messages: Conversation history
            temperature: Sampling temperature
            max_tokens: Max tokens to generate
            tools: Tool definitions (if supported)

        Yields:
            StreamChunk: Response chunks with content and metadata
        """
        client = self._get_client()

        # Prepare request payload
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature,
            },
        }

        if max_tokens:
            payload["options"]["num_predict"] = max_tokens

        try:
            # Start streaming request
            async with client.stream(
                "POST", "/api/chat", json=payload, timeout=None
            ) as response:
                if response.status_code != 200:
                    error_text = await response.aread()
                    raise ProviderError(
                        f"Ollama API error (HTTP {response.status_code}): {error_text.decode()}"
                    )

                # Process streaming response line by line
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue

                    try:
                        data = json.loads(line)

                        # Check for errors
                        if "error" in data:
                            yield StreamChunk(
                                content=data["error"],
                                chunk_type="error",
                                is_final=True,
                            )
                            return

                        # Extract message content
                        message = data.get("message", {})
                        content = message.get("content", "")

                        # Detect if this is final chunk
                        is_done = data.get("done", False)

                        if content:
                            yield StreamChunk(
                                content=content,
                                chunk_type="text",
                                metadata={},
                                is_final=is_done,
                            )

                        # Send final marker
                        if is_done:
                            if not content:
                                yield StreamChunk(
                                    content="",
                                    chunk_type="text",
                                    is_final=True,
                                )
                            break

                    except json.JSONDecodeError as e:
                        yield StreamChunk(
                            content=f"JSON decode error: {str(e)}",
                            chunk_type="error",
                            is_final=True,
                        )
                        return

        except httpx.TimeoutException as e:
            raise ProviderTimeoutError(f"Ollama request timed out: {str(e)}")
        except httpx.ConnectError as e:
            raise ProviderUnavailableError(
                f"Cannot connect to Ollama at {self.base_url}. "
                f"Please ensure Ollama is running. Error: {str(e)}"
            )
        except Exception as e:
            raise ProviderError(f"Unexpected error streaming from Ollama: {str(e)}")

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit - cleanup connections."""
        await self.close()
