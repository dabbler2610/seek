# SeekCLI - Agentic AI Integration Guide

## 🎉 Integration Complete!

SeekCLI now has a complete modular architecture with Ollama LLM integration and three specialized agents.

## 🏗️ Architecture Overview

### **Modular Providers** (`src/seekcli/providers/`)
- **Base Provider Interface**: `BaseLLMProvider` with shared streaming interface
- **Ollama Provider**: Full Ollama Cloud integration with connection pooling
- **Extensible Registry**: Easy to add OpenAI, Anthropic, Google providers

### **Specialized Agents** (`src/seekcli/agents/`)

1. **OpenAPI Test Generator Agent**
   - Keywords: `openapi`, `swagger`, `api test`, `generate test`, `pytest`
   - Reads OpenAPI/JSON Schema from file
   - Generates pytest code covering all APIs
   - Executes code in sandbox (E2B or local)
   - Returns execution output

2. **Remote Connect Agent**
   - Keywords: `ssh`, `remote`, `connect`, `server`, `execute command`
   - Connects via SSH with IP, username, private key/password
   - **Credentials**: Automatically extracts username and password from natural language
   - Executes shell commands remotely
   - Connection pooling for performance
   - Returns command output

3. **Log Analyzer Agent**
   - Keywords: `log`, `analyze log`, `parse log`, `error log`, `check logs`
   - Reads log files by path
   - Matches patterns via regex (error, warning, timeout, critical, connection)
   - Summarizes issues with LLM insights
   - Returns analysis summary

4. **General Agent** (fallback)
   - Handles all other queries
   - Conversational AI for general questions

### **Shared Tools** (`src/seekcli/tools/`)
- `FileOperationsTool`: Read/write files
- `SSHClientTool`: SSH with connection pooling
- `LogParserTool`: Regex-based log parsing
- `OpenAPIParserTool`: Parse OpenAPI/Swagger specs
- `CodeExecutorTool`: Sandbox execution (E2B or local fallback)

### **Orchestrator** (`src/seekcli/orchestrator.py`)
- **Rule-based routing**: Matches user intent to agent via keywords
- **Progressive rendering**: Streams partial results to UI
- **Error handling**: Displays errors in `.section-error` widget

### **UI Integration** (`src/seekcli/appUI.py`)
- Real-time streaming from Ollama
- Progressive rendering with sections:
  - 🧠 Thinking
  - ⚙️ Tool Call
  - ✅ Result
  - ✨ Answer
  - ❌ Error (new!)
- Auto-scrolling
- Connection status checking

## 🚀 Quick Start

### 1. Install Dependencies
```bash
poetry install
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env if needed (defaults work for local Ollama)
```

### 3. Start Ollama Server
```bash
ollama serve
# Or if already running: curl http://127.0.0.1:11434/api/tags
```

### 4. Run SeekCLI
```bash
poetry run seekcli
```

## 💡 Usage Examples

### General Chat
```
>> What is Python?
```

### SSH Remote Connection
```
>> Connect to server 192.168.1.100 with username admin and execute "df -h"
```
### Remote SSH Connection
```
>> connect to remote 10.19.13.184 with username root password a10Password
>> ssh to 192.168.1.100 user: admin pass: secretpass
>> connect to server 10.0.0.5 as root with password mypass and run "hostname"
```

The agent automatically extracts credentials (username, password, host) from natural language. Supports various formats:
- `username: user password: pass`
- `user=user password=pass`
- `as user with password pass`
- `user / pass`

**Note**: Credentials can also be provided via context for programmatic usage:
```python
context = {
    "ssh_credentials": {
        "private_key_path": "/path/to/key.pem",
        # OR
        "password": "your_password"
    }
}
```

### Log Analysis
```
>> Analyze log file /var/log/app.log for errors and warnings
```

### OpenAPI Test Generation
```
>> Generate pytest tests from OpenAPI spec at ./api/openapi.yaml and execute them
```

## 🔧 Configuration

All settings via environment variables (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama server URL |
| `OLLAMA_API_KEY` | - | Optional API key |
| `OLLAMA_MODEL` | `llama3.2:latest` | Model to use |
| `AGENT_TIMEOUT` | `300` | Agent execution timeout (s) |
| `SSH_CONNECTION_TIMEOUT` | `30` | SSH connection timeout (s) |
| `SSH_COMMAND_TIMEOUT` | `60` | SSH command timeout (s) |
| `E2B_API_KEY` | - | E2B sandbox API key (optional) |
| `SANDBOX_TIMEOUT` | `120` | Code execution timeout (s) |

## 📦 Adding New Components

### Add a New Provider (e.g., OpenAI)

1. Create `src/seekcli/providers/openai.py`:
```python
class OpenAIProvider(BaseLLMProvider):
    async def stream_chat(self, messages, **kwargs):
        # Implementation
        pass
```

2. Register in `src/seekcli/providers/__init__.py`:
```python
_PROVIDER_REGISTRY = {
    "ollama": OllamaProvider,
    "openai": OpenAIProvider,  # Add here
}
```

### Add a New Agent

1. Create `src/seekcli/agents/my_agent.py`:
```python
class MyAgent(BaseAgent):
    @property
    def keywords(self) -> List[str]:
        return ["keyword1", "keyword2"]

    async def process(self, user_input, context):
        # Implementation
        pass
```

2. Register in `src/seekcli/orchestrator.py`:
```python
self._agents = [
    OpenAPITestGeneratorAgent(),
    RemoteConnectAgent(),
    LogAnalyzerAgent(),
    MyAgent(),  # Add here
]
```

### Add a New Tool

1. Create `src/seekcli/tools/my_tool.py`:
```python
class MyTool(BaseTool):
    @property
    def name(self) -> str:
        return "my_tool"

    async def execute(self, **kwargs) -> ToolResult:
        # Implementation
        pass
```

2. Import and use in any agent:
```python
from seekcli.tools.my_tool import MyTool

class MyAgent(BaseAgent):
    def __init__(self):
        self.my_tool = MyTool()
```

## 🧪 Testing

### Test Ollama Connection
```bash
poetry run python -c "from seekcli.providers import get_provider; import asyncio; print(asyncio.run(get_provider().is_available()))"
```

### Test Orchestrator
```bash
poetry run python -c "from seekcli.orchestrator import Orchestrator; o = Orchestrator(); print([a['name'] for a in o.list_agents()])"
```

### Run Application
```bash
poetry run seekcli
```

## 🎨 UI Sections & Styling

CSS classes for streaming sections:
- `.section-thinking` - 🧠 Thinking (cyan border)
- `.section-tool` - ⚙️ Tool Call (cyan border)
- `.section-result` - ✅ Result (cyan border)
- `.section-answer` - ✨ Answer (cyan border)
- `.section-error` - ❌ Error (red border)

## 🐛 Troubleshooting

### Ollama Not Available
```
Error: Cannot connect to Ollama at http://127.0.0.1:11434
```
**Solution**: Start Ollama server with `ollama serve`

### Module Import Errors
```
ModuleNotFoundError: No module named 'seekcli.providers'
```
**Solution**: Run `poetry install` to install all dependencies

### SSH Connection Fails
```
SSH error: Authentication failed
```
**Solution**: Provide valid credentials in context or check SSH key permissions

### E2B Sandbox Not Available
Code executor falls back to local execution if E2B API key not set.
**Solution**: Set `E2B_API_KEY` in `.env` for sandboxed execution

## 📝 Project Structure

```
src/seekcli/
├── __init__.py              # App metadata & utilities
├── main.py                  # CLI entry point
├── appUI.py                 # Textual UI (wired to orchestrator)
├── orchestrator.py          # Intent routing
├── config/
│   ├── __init__.py
│   └── settings.py          # Environment variable loading
├── providers/
│   ├── __init__.py          # Provider registry
│   ├── base.py              # BaseLLMProvider interface
│   └── ollama.py            # Ollama implementation
├── agents/
│   ├── __init__.py
│   ├── base.py              # BaseAgent interface
│   ├── general.py           # General chat agent
│   ├── openapi_test_generator.py
│   ├── remote_connect.py
│   └── log_analyzer.py
├── tools/
│   ├── __init__.py
│   ├── base.py              # BaseTool interface
│   ├── file_ops.py
│   ├── ssh_client.py
│   ├── log_parser.py
│   ├── openapi_parser.py
│   └── code_executor.py
└── appcss/
    └── main.tcss            # Textual CSS styles
```

## 🎯 Features Implemented

✅ Shared base streaming interface for all providers
✅ Rule-based routing for agent selection
✅ Stateful classes with connection pooling (SSH, HTTP)
✅ Error display in `.section-error` widget
✅ Progressive rendering with partial tool results
✅ Environment variable configuration
✅ Modular architecture (easy to extend)
✅ Three specialized agents (OpenAPI, SSH, Log Analysis)
✅ Five shared tools (File, SSH, Log, OpenAPI, Code Executor)
✅ Real-time Ollama streaming
✅ Auto-scrolling UI
✅ Error handling & recovery

## 🚀 Next Steps

### Credential Prompt Widgets (TODO)
Add UI widgets for runtime credential input:
- SSH private key selector
- Password input field
- API key input for E2B

### Enhanced Agent Capabilities
- Multi-step reasoning with LangGraph state machines
- Agent-to-agent communication
- Conversation memory/context

### Additional Providers
- OpenAI GPT-4
- Anthropic Claude
- Google Gemini

### More Agents
- Code Reviewer Agent
- Documentation Generator Agent
- Database Query Agent

## 📚 Dependencies

- `textual` - Terminal UI framework
- `rich` - Rich text formatting
- `typer` - CLI framework
- `httpx` - Async HTTP client (Ollama)
- `pydantic` - Settings management
- `paramiko` - SSH client
- `aiofiles` - Async file I/O
- `pyyaml` - YAML parsing (OpenAPI)

## 📄 License

MIT

---

**Built with ❤️ for terminal-first agentic AI**
