# SEEK CLI

```
███████╗███████╗███████╗██╗  ██╗      ██████╗██╗     ██╗
██╔════╝██╔════╝██╔════╝██║ ██╔╝     ██╔════╝██║     ██║
███████╗█████╗  █████╗  █████╔╝█████╗██║     ██║     ██║
╚════██║██╔══╝  ██╔══╝  ██╔═██╗╚════╝██║     ██║     ██║
███████║███████╗███████╗██║  ██╗     ╚██████╗███████╗██║
╚══════╝╚══════╝╚══════╝╚═╝  ╚═╝      ╚═════╝╚══════╝╚═╝
```

**An Agentic AI Ecosystem in Your Terminal**

---

## ⚠️ Special Note

🎉 **This project was completely vibe-coded for a Hackathon!** 🎉

This is an **unfinished product** built with passion, creativity, and a lot of late-night coding sessions. While it's functional and demonstrates exciting capabilities, expect rough edges, experimental features, and areas that need polish. We're continuously improving it, and contributions are welcome!

**Status**: 🚧 Active Development | Version 0.1.0

---

## 🤔 What is SEEK CLI?

SEEK CLI is a **terminal-first agentic AI ecosystem** that brings intelligent AI agents directly into your command-line workflow. Built with Python and powered by LLMs (like Ollama), SEEK CLI provides a beautiful, interactive terminal UI where specialized AI agents help you with various development and DevOps tasks.

Think of it as having multiple AI assistants living in your terminal, each specialized for different tasks:
- 🧪 **OpenAPI Test Generator** - Automatically generates pytest tests from OpenAPI specs
- 🔌 **Remote Connect Agent** - Intelligently manages SSH connections with natural language commands
- 📊 **Log Analyzer** - Analyzes application logs and provides insights
- 💬 **General Agent** - Handles conversational queries and general assistance

### Key Highlights

- **Terminal-Native UI**: Built with [Textual](https://textual.textualize.io/), providing a rich, responsive TUI experience
- **Agentic Architecture**: Multiple specialized agents with automatic intent routing
- **Streaming Responses**: Real-time streaming of agent responses for immediate feedback
- **Natural Language Understanding**: Describe what you want, agents figure out the how
- **Multi-Provider Support**: Currently supports Ollama (OpenAI and Anthropic coming soon)
- **Docker Sandbox Execution**: Safely execute generated tests in isolated containers

---

## ✨ Main Features

### 🤖 Intelligent Agent System

**Multi-Agent Orchestration**
- Automatic agent selection based on user intent
- Manual agent selection via `/agent` command
- Context-aware agent routing with keyword matching
- Seamless agent switching during conversations

**Specialized Agents**

1. **OpenAPI Test Generator Agent**
   - Generates pytest test suites from OpenAPI specifications
   - Creates mock API servers for testing
   - Executes tests in Docker sandboxes
   - Handles both file-based and inline OpenAPI specs
   - Interactive file picker for spec selection

2. **Remote Connect Agent** ⭐ *New Enhancement*
   - Natural language to shell command translation
   - SSH connection management with password/key authentication
   - Command confirmation modal before execution
   - Dangerous command detection and warnings
   - Real-time command output streaming

3. **Log Analyzer Agent**
   - Analyzes application logs for errors, warnings, and patterns
   - Provides insights and recommendations
   - Supports multiple log formats
   - Interactive file picker for log file selection
   - Intelligent log parsing and filtering

4. **General Agent**
   - Handles general conversational queries
   - Fallback agent for non-specialized requests
   - Context-aware responses
   - Code explanations and documentation help

## 📸 Screenshots

<div align="center">

### Main Interface
![SEEK CLI Main Interface](seek-cli_UI_1.png)

### Command Window
![SEEK CLI Streaming](seek-cli_UI_2.png)

### Provider Selection
![SEEK CLI Provider Selection](seek-cli_UI_4.png)

### Model Selection
![SEEK CLI Model Selection](seek-cli_UI_5.png)

### Agent Selection
![SEEK CLI Agent Selection](seek-cli_UI_3.png)

### Context File Selection
![SEEK CLI Context File selection](seek-cli_UI_6.png)

### Generation Rendering
![SEEK CLI Generation Rendering](seek-cli_UI_7.png)

</div>

---

### 🎨 Beautiful Terminal UI

- **Rich Text Rendering**: Syntax highlighting, markdown support, and beautiful formatting
- **Interactive Elements**:
  - Command auto-completion with fuzzy matching
  - File/directory pickers with tree navigation
  - Confirmation modals for critical actions
  - Progress indicators and status messages
- **Responsive Layout**: Adapts to terminal size and maintains readability
- **Theming**: Custom color scheme optimized for readability
- **Smooth Scrolling**: Efficient rendering of large outputs

### 🔄 Real-Time Streaming

- **Chunk-based Streaming**: Responses stream in real-time as agents process
- **Structured Output**: Different chunk types (thinking, tool_call, result, error)
- **Progress Feedback**: See agent reasoning and tool execution in real-time
- **Cancellable Operations**: Interrupt long-running tasks with keyboard shortcuts

### 🛠️ Developer Tools

- **Docker Integration**: Sandbox execution environment for generated tests
- **SSH Client**: Built-in SSH connection pooling and management
- **File Operations**: Read, write, and manipulate files with proper error handling
- **OpenAPI Parser**: Parse and validate OpenAPI 3.x specifications
- **Code Executor**: Safe code execution in isolated environments

### 🔐 Security Features

- **Command Confirmation**: User approval required before executing SSH commands
- **Dangerous Pattern Detection**: Warns about potentially risky shell commands
- **Sandbox Isolation**: Tests run in Docker containers, isolated from host
- **Credential Management**: Secure handling of SSH passwords and keys
- **Input Sanitization**: Rich markup escaping to prevent injection attacks

---

## 🚀 How to Setup

### Prerequisites

- **Python**: 3.10 or higher
- **Poetry**: Python dependency management tool
- **Ollama**: Local LLM server (for AI capabilities)
- **Docker**: (Optional) Required for test execution in sandboxes
- **Terminal**: Modern terminal with true color support recommended

### Step 1: Install Poetry

If you don't have Poetry installed:

```bash
# Linux/macOS/WSL
curl -sSL https://install.python-poetry.org | python3 -

# Or using pipx
pipx install poetry
```

### Step 2: Install Ollama

SEEK CLI uses Ollama for running local LLMs:

```bash
# Linux
curl -fsSL https://ollama.com/install.sh | sh

# macOS
brew install ollama

# Start Ollama service
ollama serve

# Pull a model (in a new terminal)
ollama pull llama3.2  # or qwen2.5-coder, codellama, etc.
```

### Step 3: Clone and Install SEEK CLI

```bash
# Clone the repository
git clone https://github.com/dabbler2610/seek.git
cd seek

# Install dependencies with Poetry (creates in-project .venv)
poetry install

# Verify installation
poetry run seekcli --version
```

### Step 4: Configure Settings (Optional)

Create a `.env` file in the project root or configure via environment variables:

```bash
# LLM Provider Settings
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2

# SSH Settings
SSH_CONNECT_TIMEOUT=30
SSH_COMMAND_TIMEOUT=300

# Docker Settings
DOCKER_ENABLED=true
```

### Step 5: Run SEEK CLI

```bash
# Launch the TUI application
poetry run seekcli

# Or using the module directly
poetry run python -m seekcli.main
```

### Docker Setup (Optional)

For running generated tests in Docker sandboxes:

```bash
# Ensure Docker is running
docker --version

# Pull base Python image (used for test execution)
docker pull python:3.11-slim
```

### Development Setup

For development with hot-reload and debugging:

```bash
# Install with dev dependencies
poetry install --with dev

# Run with Textual dev console for debugging
poetry run textual run --dev src/seekcli/main.py

# Run textual console in separate terminal for live logs
poetry run textual console
```

---

## 📚 Commands Available

SEEK CLI provides several built-in commands that can be used in the prompt area:

### Core Commands

| Command | Description | Usage |
|---------|-------------|-------|
| `/exit` | Exit the application | `/exit` |
| `/help` | Show help information with available commands | `/help` |
| `/clear` | Clear the response area/screen | `/clear` |

### Agent & Provider Management

| Command | Description | Usage |
|---------|-------------|-------|
| `/agent` | Show available agents and manually select one | `/agent` then choose from list |
| `/connect` | Show LLM providers list and select/configure | `/connect` then choose provider |

### File & Directory Operations

| Command | Description | Usage |
|---------|-------------|-------|
| `@filename` | Reference a file in your prompt | `Analyze @app.log for errors` |
| `@directory/` | Reference a directory | `List files in @src/` |

**Note**: Type `@` and start typing to trigger file picker with fuzzy search.

### Navigation & Shortcuts

| Shortcut | Action |
|----------|--------|
| `Tab` | Cycle through command suggestions |
| `Shift+Tab` | Reverse cycle through suggestions |
| `Enter` | Submit prompt / Accept suggestion |
| `Shift+Down` | Insert newline in prompt (multi-line input) |
| `Ctrl+X` | Exit application |
| `Esc` | Cancel/Close modals and pickers |
| `↑/↓` | Navigate lists and trees |

### Agent-Specific Usage

#### OpenAPI Test Generator

```bash
# With file path
Generate tests for @specs/petstore.yaml

# With inline spec
Generate tests from this OpenAPI spec:
{paste spec here}

# With requirements
Generate tests for @api-spec.yaml using requests and pytest-asyncio
```

#### Remote Connect Agent

```bash
# Natural language commands (new!)
connect to 192.168.1.100 user admin password secret123 list files in /var/log

# Connection test (no command)
connect to server.example.com user devops password mypass

# With SSH key
ssh to 10.0.0.5 user root key ~/.ssh/id_rsa check disk usage

# Traditional command syntax (still supported)
connect remote machine 192.168.1.100 user admin password secret run command ls -la
```

**Note**: The agent will generate the appropriate shell command and ask for confirmation before execution.

#### Log Analyzer Agent

```bash
# Analyze a log file
Analyze @/var/log/app.log for errors and warnings

# With file picker
Analyze application logs for performance issues

# Specific analysis
Find all HTTP 500 errors in @nginx-access.log and group by endpoint
```

#### General Agent

```bash
# Conversational queries
What is the difference between async and await in Python?

# Code explanations
Explain how this function works: {paste code}

# Documentation help
How do I use pytest fixtures?
```

---

## 📖 Usage Examples

### Example 1: Generate API Tests

```
> Generate pytest tests for @openapi-spec.yaml

[Agent Selected: openapi_test_generator]
[Thinking] Analyzing OpenAPI specification...
[Tool Call] Parsing OpenAPI spec: openapi-spec.yaml
[Result] Found 5 endpoints: GET /users, POST /users, ...
[Thinking] Generating comprehensive test suite...

✅ Test generation complete!

💾 Do you want to save the generated test?
[YES - Save to default location] [NO - Discard]

> YES

📁 Saved to: seek-cli/generation/agents/api-tester/tests/test_generation_01.py

🚀 Do you want to run the recently saved test?
[YES - Execute in Docker sandbox] [NO - Skip execution]

> YES

🐳 Starting Docker sandbox...
✅ Tests passed: 12/12
```

### Example 2: SSH with Natural Language

```
> connect to 10.0.0.50 user ubuntu password mypass show last 50 lines of system log

[Agent Selected: remote_connect]
[Thinking] Analyzing SSH connection request...
[Thinking] Generating shell command from your request...

⚠️ Command to be Executed:
tail -n 50 /var/log/syslog

Host: ubuntu@10.0.0.50
Press TAB to navigate • Enter: select • Esc: cancel

[YES - Execute command] [NO - Cancel]

> YES

[Tool Call] Executing SSH command: tail -n 50 /var/log/syslog
[Result] Command executed successfully:
Dec 10 10:23:45 server systemd[1]: Started Session...
Dec 10 10:24:12 server kernel: [UFW BLOCK] IN=eth0...
...

✅ SSH command completed on 10.0.0.50
```

### Example 3: Analyze Logs

```
> Analyze @application.log and find all error patterns

[Agent Selected: log_analyzer]
[Thinking] Reading and analyzing log file...
[Tool Call] Parsing log file: application.log

📊 Log Analysis Summary:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total Entries: 1,247
Time Range: 2025-12-09 to 2025-12-10

🔴 Errors: 23
  - DatabaseConnectionError: 12 occurrences
  - TimeoutException: 8 occurrences
  - ValueError: 3 occurrences

🟡 Warnings: 45

💡 Recommendations:
  1. Database connection pool may need tuning
  2. Consider increasing timeout values for API calls
  3. Validate input data before processing
```

---

## 🏗️ Project Structure

```
seek/
├── src/seekcli/
│   ├── __init__.py           # App metadata and styling
│   ├── main.py               # CLI entry point (Typer)
│   ├── appUI.py              # Main TUI application (Textual)
│   ├── orchestrator.py       # Agent routing and management
│   ├── log_renderer.py       # Response formatting and rendering
│   │
│   ├── agents/               # Specialized AI agents
│   │   ├── base.py           # Abstract agent interface
│   │   ├── general.py        # General conversation agent
│   │   ├── openapi_test_generator.py
│   │   ├── remote_connect.py # SSH agent with NL commands
│   │   └── log_analyzer.py   # Log analysis agent
│   │
│   ├── providers/            # LLM provider integrations
│   │   ├── base.py           # Provider interface
│   │   └── ollama.py         # Ollama implementation
│   │
│   ├── tools/                # Utility tools for agents
│   │   ├── ssh_client.py     # SSH operations
│   │   ├── docker_sandbox.py # Docker execution
│   │   ├── file_ops.py       # File operations
│   │   ├── openapi_parser.py # OpenAPI parsing
│   │   └── log_parser.py     # Log file parsing
│   │
│   ├── config/               # Configuration management
│   │   └── settings.py       # Settings with Pydantic
│   │
│   └── appcss/               # TUI styling
│       └── main.tcss         # Textual CSS
│
├── tests/                    # Test suites
├── .github/                  # GitHub configs and docs
│   └── issue_res_docs/       # Implementation documentation
├── pyproject.toml            # Poetry dependencies
└── README.md                 # This file
```

---

## 🔧 Configuration

### Environment Variables

SEEK CLI can be configured via environment variables or a `.env` file:

```bash
# LLM Provider
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
OLLAMA_API_KEY=  # Optional, if using remote Ollama

# SSH Settings
SSH_CONNECT_TIMEOUT=30        # Connection timeout in seconds
SSH_COMMAND_TIMEOUT=300       # Command execution timeout in seconds

# Docker Settings
DOCKER_ENABLED=true           # Enable Docker sandbox execution
```

### Changing LLM Models

Use the `/connect` command in the app to select different Ollama models:

1. Type `/connect` and press Enter
2. Select your provider (currently only Ollama)
3. Choose from available models on your system

Recommended models:
- `llama3.2` - Good balance of speed and capability
- `qwen2.5-coder` - Excellent for code generation
- `codellama` - Specialized for coding tasks
- `mistral` - Fast and efficient

---

## 🤝 Contributing

We welcome contributions! Since this was vibe-coded for a hackathon, there's plenty of room for improvement:

### Areas for Contribution

- 🐛 Bug fixes and stability improvements
- ✨ New agent implementations
- 🎨 UI/UX enhancements
- 📚 Documentation and examples
- 🧪 Test coverage
- 🔌 Additional LLM provider integrations (OpenAI, Anthropic)
- 🛠️ New tools for agents

### Development Guidelines

```bash
# Fork and clone
git clone https://github.com/yourusername/seek.git

# Create a branch
git checkout -b feature/your-feature

# Make changes and test
poetry install
poetry run seekcli

# Submit a pull request
```

For detailed contribution guidelines, see [CONTRIBUTORS.md](CONTRIBUTORS.md)

---

## 📝 License

MIT License - See [LICENSE](LICENSE) file for details.

This project is open source and welcomes contributions from the community!

---

## 👥 Credits

### Core Team (AgentX)

- Hiran Das ([@hirandas2610](https://github.com/hirandas2610)) aka ([@dabbler2610](https://github.com/dabbler2610))
- Samiksha Kombe ([@samiksha-kombe](https://github.com/samiksha-kombe)) - Agent Development
- Sushmita Das Sharma ([@sushmitadassharma](https://github.com/sushmitadassharma)) - UI/UX Design
- Azeem ([@Azzy3267](https://github.com/Azzy3267)) - Testing & QA
- Akshay ([@Aksthing](https://github.com/Aksthing)) - Documentation & Integration

**Built with**: Python, Textual, Typer, Rich, Ollama, and lots of ☕

For full contributor list, see [CONTRIBUTORS.md](CONTRIBUTORS.md)

---

## 🙏 Acknowledgments

- [Textual](https://textual.textualize.io/) - Amazing TUI framework
- [Ollama](https://ollama.com/) - Local LLM inference
- [Typer](https://typer.tiangolo.com/) - Modern CLI framework
- [Rich](https://rich.readthedocs.io/) - Beautiful terminal formatting

---

## 📬 Contact

- GitHub: [@dabbler2610](https://github.com/dabbler2610)
- Email: dabbler2610@proton.me
- Project: [github.com/dabbler2610/seek](https://github.com/dabbler2610/seek)

---

**⚡ Powered by AgentX** | *Built with passion for the terminal enthusiasts* 🚀
