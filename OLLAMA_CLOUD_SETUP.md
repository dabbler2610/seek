# Ollama Cloud Configuration

## Issue Resolved
Fixed HTTP 401 unauthorized error when connecting to Ollama Cloud with the `gpt-oss:120b-cloud` model.

## Root Cause
The application was configured to connect to the local Ollama server (`http://127.0.0.1:11434`) instead of the Ollama Cloud API endpoint (`https://ollama.com`).

## Solution
Updated the base URL configuration to use Ollama Cloud's endpoint.

## Configuration

### Environment Variables
The application reads configuration from environment variables. You have two options:

#### Option 1: Using `.env` file (Recommended)
Create a `.env` file in the project root:

```env
# Ollama Cloud Configuration
OLLAMA_BASE_URL=https://ollama.com
OLLAMA_MODEL=gpt-oss:120b-cloud

# API Key - can be set here or at OS level
OLLAMA_API_KEY=your_api_key_here
```

#### Option 2: OS-level Environment Variables
Set the environment variables at the OS level:

```bash
export OLLAMA_BASE_URL=https://ollama.com
export OLLAMA_MODEL=gpt-oss:120b-cloud
export OLLAMA_API_KEY=your_api_key_here
```

### Switching Between Local and Cloud

#### For Ollama Cloud (Remote Models)
```env
OLLAMA_BASE_URL=https://ollama.com
OLLAMA_API_KEY=your_api_key_here
OLLAMA_MODEL=gpt-oss:120b-cloud
```

#### For Local Ollama Server
```env
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_API_KEY=
OLLAMA_MODEL=llama3.2:latest
```

## Available Cloud Models
As of December 2025, some available Ollama Cloud models include:

- `gpt-oss:120b` - GPT-OSS 120B parameter model
- `gpt-oss:20b` - GPT-OSS 20B parameter model
- `deepseek-v3.2` - DeepSeek V3.2
- `qwen3-coder:480b` - Qwen3 Coder 480B
- `mistral-large-3:675b` - Mistral Large 3 675B
- And many more...

Run `curl -H "Authorization: Bearer $OLLAMA_API_KEY" https://ollama.com/api/tags` to see the full list.

## Authentication
The Ollama provider automatically reads the `OLLAMA_API_KEY` from:
1. `.env` file (if present)
2. OS-level environment variables
3. Settings configuration

The API key is sent as a Bearer token in the Authorization header:
```
Authorization: Bearer your_api_key_here
```

## Testing Configuration

### Test Provider Availability
```bash
poetry run python -c "
import asyncio
from seekcli.providers.ollama import OllamaProvider
from seekcli.config import get_settings

get_settings.cache_clear()

async def test():
    provider = OllamaProvider()
    print(f'Base URL: {provider.base_url}')
    print(f'Model: {provider.model}')
    print(f'Available: {await provider.is_available()}')
    await provider.close()

asyncio.run(test())
"
```

### Test Streaming Chat
```bash
poetry run python -c "
import asyncio
from seekcli.providers.ollama import OllamaProvider
from seekcli.config import get_settings

get_settings.cache_clear()

async def test():
    provider = OllamaProvider()
    messages = [{'role': 'user', 'content': 'Say hello'}]

    async for chunk in provider.stream_chat(messages):
        print(chunk.content, end='', flush=True)

    await provider.close()

asyncio.run(test())
"
```

### Test Full Application
```bash
poetry run seekcli
```

Then use the `/connect` command to verify provider status:
```
>> /connect
```

## Troubleshooting

### Error: "unauthorized" or HTTP 401
- Verify `OLLAMA_API_KEY` is set correctly
- Check that you're using the correct base URL (`https://ollama.com`)
- Ensure the API key has not expired

### Error: "Cannot connect to Ollama"
- Check your internet connection
- Verify the base URL is correct
- Try `curl https://ollama.com/api/tags` to test connectivity

### Settings Not Loading
- Clear the settings cache: `get_settings.cache_clear()`
- Check that `.env` file is in the project root
- Verify environment variables are exported correctly

## Implementation Details

### Files Modified
1. **`.env`** - Created with cloud configuration
2. **`.env.example`** - Updated with cloud and local options

### Provider Implementation
The `OllamaProvider` class in `src/seekcli/providers/ollama.py`:
- Reads settings from `Settings` class
- Automatically adds `Authorization` header when API key is present
- Uses httpx for async HTTP with connection pooling
- Supports both local and cloud endpoints seamlessly

### Settings Management
The `Settings` class in `src/seekcli/config/settings.py`:
- Uses `pydantic-settings` for environment variable management
- Loads from `.env` file automatically
- Supports OS-level environment variables
- Caches settings with `@lru_cache` for performance

## Security Notes
- Never commit `.env` file with real API keys to version control
- `.env` is already in `.gitignore`
- Use OS-level environment variables in production
- Rotate API keys periodically
- Use different keys for development and production
