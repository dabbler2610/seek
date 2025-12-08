# Docker Sandbox Test Execution Feature

## Overview

The OpenAPI Test Generator agent now includes full Docker-based sandbox execution. When tests are generated from an OpenAPI spec, the agent:

1. **Generates pytest test code** from the API specification
2. **Generates a Flask server implementation** matching the spec
3. **Offers to execute tests** in an isolated Docker container
4. **Runs server and tests together** in the sandbox
5. **Returns test results** with full output

## Architecture

### Components

#### 1. DockerSandboxTool (`tools/docker_sandbox.py`)
- Manages Docker container lifecycle
- Builds custom images with Python 3.11
- Installs dependencies automatically
- Orchestrates server + test execution
- Handles cleanup

#### 2. Enhanced OpenAPI Agent (`agents/openapi_test_generator.py`)
- Generates test code from endpoints
- **NEW**: Generates Flask server from spec
- **NEW**: Offers execution via save modal
- Streams results back to UI

#### 3. Enhanced FileSaveModal (`appUI.py`)
- Shows "Save" button (save tests locally)
- **NEW**: Shows "Execute Tests" button (run in Docker)
- **NEW**: Shows "Cancel" button
- Metadata-driven UI (buttons appear based on agent capabilities)

## Workflow

### User Experience

1. **Generate Tests**
   ```
   >> generate tests for ./api_spec.yaml
   ```

2. **Agent Processes**
   - Parses OpenAPI spec
   - Generates pytest test code (streamed to UI)
   - Generates Flask server code (background)
   - Shows save modal with 3 options

3. **User Chooses Action**
   - **Save**: Saves test file locally
   - **Execute Tests**: Runs in Docker sandbox
   - **Cancel**: Dismisses without action

4. **Docker Execution** (if chosen)
   - Builds Docker image with Python 3.11
   - Installs pytest, requests, flask, flask-cors
   - Copies test and server scripts
   - Starts Flask server on port 8000
   - Waits for server ready
   - Runs pytest tests
   - Returns results (pass/fail + output)
   - Cleans up container and image

### Technical Flow

```
User Input
    ↓
OpenAPI Agent
    ├── Parse Spec
    ├── Generate Tests (LLM)
    ├── Generate Server (LLM)
    └── Yield save_prompt chunk
         ↓
AppUI
    ├── Show FileSaveModal
    │    ├── [Save] button
    │    ├── [Execute Tests] button
    │    └── [Cancel] button
    │
    └── User clicks "Execute Tests"
         ↓
DockerSandboxTool
    ├── Create temp directory
    ├── Write test_api.py
    ├── Write server.py
    ├── Write requirements.txt
    ├── Generate Dockerfile
    ├── Generate entrypoint.sh
    ├── Build Docker image
    ├── Run container
    │    ├── Start Flask server
    │    ├── Wait for ready
    │    ├── Run pytest
    │    └── Return output
    ├── Cleanup image
    └── Return ToolResult
         ↓
AppUI
    └── Display results
```

## Docker Implementation Details

### Generated Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /sandbox

# Install system dependencies
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Copy files
COPY requirements.txt .
COPY test_api.py .
COPY server.py .
COPY entrypoint.sh .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Set entrypoint
ENTRYPOINT ["/sandbox/entrypoint.sh"]
```

### Entrypoint Script

```bash
#!/bin/bash
set -e

echo "Starting server..."
python server.py &
SERVER_PID=$!

# Wait for server to be ready
echo "Waiting for server to start..."
sleep 3

# Check if server is running
if ! kill -0 $SERVER_PID 2>/dev/null; then
    echo "ERROR: Server failed to start"
    exit 1
fi

echo "Server started (PID: $SERVER_PID)"
echo "Running tests..."

# Run tests
pytest test_api.py -v --tb=short

# Capture test exit code
TEST_EXIT=$?

# Cleanup
echo "Stopping server..."
kill $SERVER_PID 2>/dev/null || true
wait $SERVER_PID 2>/dev/null || true

exit $TEST_EXIT
```

### Generated Flask Server Example

```python
from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route('/hello', methods=['GET'])
def hello():
    return jsonify({"message": "Hello World!"}), 200

@app.route('/users', methods=['GET'])
def get_users():
    return jsonify([
        {"id": 1, "name": "Alice"},
        {"id": 2, "name": "Bob"}
    ]), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=False)
```

## Configuration

### Requirements

- Docker installed and running
- Docker daemon accessible
- Minimum 1GB free disk space
- Network access for pulling python:3.11-slim image

### Default Timeouts

- **Build timeout**: 120 seconds
- **Execution timeout**: 300 seconds (5 minutes)
- **Server startup wait**: 3 seconds

### Default Dependencies

```txt
pytest>=7.0.0
requests>=2.28.0
flask>=2.0.0
flask-cors>=4.0.0
```

## Usage Examples

### Example 1: Simple API Test

```
>> generate tests for this spec:

```yaml
openapi: 3.0.0
info:
  title: Hello API
paths:
  /hello:
    get:
      responses:
        '200':
          description: Success
```
```

**Result**: Modal appears with "Execute Tests" button

### Example 2: Complex API with Multiple Endpoints

```
>> generate tests for ./complex_api.yaml
```

**Features**:
- ✅ All endpoints tested
- ✅ Server implements all routes
- ✅ Parametrized tests where appropriate
- ✅ Error scenarios covered

### Example 3: After Generation

**Modal Options**:
1. **Save** → Saves `test_api_generated.py` to chosen path
2. **Execute Tests** → Runs in Docker, shows results
3. **Cancel** → Closes modal

## Error Handling

### Docker Not Available
```
❌ Docker is not available. Please install Docker to use sandbox execution.
```

**Solution**: Install Docker Desktop or docker.io package

### Build Timeout
```
❌ Docker build timed out after 120 seconds
```

**Solution**: Check network connection, increase timeout

### Server Failed to Start
```
ERROR: Server failed to start
```

**Solution**: Check server code, ensure port 8000 is not in use

### Test Failures
```
⚠️  Test execution completed with errors:

FAILED test_api.py::test_endpoint - assert 500 == 200
```

**This is expected** - indicates actual test failures, not infrastructure issues

## Advantages Over E2B

| Feature | E2B | Docker Sandbox |
|---------|-----|----------------|
| **Setup** | API key required | Local Docker only |
| **Cost** | Paid service | Free |
| **Privacy** | Code sent to cloud | Runs locally |
| **Speed** | Network dependent | Local execution |
| **Customization** | Limited | Full control |
| **Offline** | ❌ No | ✅ Yes |

## Security

### Isolation
- Each execution in fresh container
- No host system access
- Network isolated (bridge mode)
- Containers removed after execution

### Resource Limits
- Timeout prevents runaway processes
- Automatic cleanup on failure
- Image removal after use

## Troubleshooting

### Issue: "docker: command not found"
**Solution**: Install Docker
```bash
# Ubuntu/Debian
sudo apt-get install docker.io
sudo systemctl start docker

# Mac
brew install --cask docker

# Verify
docker --version
```

### Issue: Permission denied
**Solution**: Add user to docker group
```bash
sudo usermod -aG docker $USER
newgrp docker
```

### Issue: Tests always fail
**Checklist**:
1. Check server code generation
2. Verify endpoint URLs match
3. Check test assertions
4. Review pytest output

### Issue: Slow execution
**Causes**:
- First run pulls base image (~100MB)
- Subsequent runs are faster (cached)
- Network speed affects pip install

**Solution**: Base image is cached after first pull

## Future Enhancements

Potential improvements:
- [ ] Custom base images per language
- [ ] Volume mounting for large test suites
- [ ] Parallel test execution
- [ ] Coverage reports
- [ ] Performance benchmarking
- [ ] Multi-container orchestration (Docker Compose)
- [ ] Resource usage metrics

## Files Modified

1. **`src/seekcli/tools/docker_sandbox.py`** - New tool
2. **`src/seekcli/agents/openapi_test_generator.py`** - Server generation + execution
3. **`src/seekcli/appUI.py`** - Execute button + handler
4. **`src/seekcli/appcss/main.tcss`** - Button styling (if needed)

## Testing

Run the integration test:
```bash
poetry run python test_docker_sandbox.py
```

Or test via UI:
```bash
poetry run seekcli
>> generate tests for ./test_sample_api.yaml
# Click "Execute Tests" button
```

## Summary

This feature provides a complete, self-contained testing environment for OpenAPI specs without requiring external services. Users can generate tests, review them, and execute them in an isolated Docker sandbox with a single click, making API testing fast, secure, and convenient.
