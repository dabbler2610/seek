"""LLM Provider module - modular provider architecture."""

from typing import Dict, Type

from seekcli.providers.base import BaseLLMProvider, StreamChunk
from seekcli.providers.ollama import OllamaProvider

# Provider Registry - add new providers here
_PROVIDER_REGISTRY: Dict[str, Type[BaseLLMProvider]] = {
    "ollama": OllamaProvider,
    # Future providers:
    # "openai": OpenAIProvider,
    # "anthropic": AnthropicProvider,
    # "google": GoogleProvider,
}


def get_provider(provider_name: str = "ollama") -> BaseLLMProvider:
    """Get an LLM provider instance by name.

    Args:
        provider_name: Name of the provider (default: "ollama")

    Returns:
        BaseLLMProvider: Instantiated provider

    Raises:
        ValueError: If provider_name is not registered
    """
    if provider_name not in _PROVIDER_REGISTRY:
        available = ", ".join(_PROVIDER_REGISTRY.keys())
        raise ValueError(
            f"Provider '{provider_name}' not found. Available providers: {available}"
        )

    provider_class = _PROVIDER_REGISTRY[provider_name]
    return provider_class()


def list_providers() -> list[str]:
    """List all registered provider names."""
    return list(_PROVIDER_REGISTRY.keys())


__all__ = [
    "BaseLLMProvider",
    "StreamChunk",
    "OllamaProvider",
    "get_provider",
    "list_providers",
]
