"""Settings management using environment variables."""

from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Ollama Configuration
    ollama_base_url: str = Field(
        default="http://127.0.0.1:11434", description="Ollama server base URL"
    )
    ollama_api_key: Optional[str] = Field(
        default=None, description="Ollama API key (optional)"
    )
    ollama_model: str = Field(
        default="gpt-oss:120b-cloud", description="Default Ollama model"
    )

    # Provider Configuration
    default_provider: str = Field(default="ollama", description="Default LLM provider")

    # Agent Configuration
    agent_timeout: int = Field(
        default=300, description="Agent execution timeout (seconds)"
    )
    enable_debug: bool = Field(default=False, description="Enable debug logging")

    # SSH Configuration (for Remote Connect Agent)
    ssh_connection_timeout: int = Field(
        default=30, description="SSH connection timeout"
    )
    ssh_command_timeout: int = Field(
        default=60, description="SSH command execution timeout"
    )

    # Code Execution (for OpenAPI Test Generator)
    e2b_api_key: Optional[str] = Field(
        default=None, description="E2B Code Interpreter API key"
    )
    sandbox_timeout: int = Field(default=120, description="Sandbox execution timeout")

    def get_ollama_base_url(self) -> str:
        """Get Ollama base URL, ensuring it's properly formatted."""
        url = self.ollama_base_url.rstrip("/")
        return url


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
