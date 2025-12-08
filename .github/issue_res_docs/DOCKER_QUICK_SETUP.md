# Docker Sandbox Setup Quick Guide

## Current Status
❌ Docker is **NOT** currently available in your devcontainer

## Quick Setup (5 minutes)

### Step 1: Update Devcontainer Config
```bash
cd .devcontainer
cp devcontainer.docker-enabled.json devcontainer.json
```

### Step 2: Rebuild Devcontainer
1. Press `Ctrl+Shift+P` (or `Cmd+Shift+P` on Mac)
2. Type: `Dev Containers: Rebuild Container`
3. Press Enter
4. Wait for rebuild (2-3 minutes)

### Step 3: Verify Setup
```bash
./setup_docker.sh
```

You should see:
```
✓ Docker CLI is installed
✓ Docker daemon is accessible
🎉 Docker is fully configured!
```

### Step 4: Test It!
```bash
# Run the Docker sandbox test
poetry run python test_docker_sandbox.py

# Or use the UI
poetry run seekcli
>> generate tests for ./test_sample_api.yaml
# Click "Execute Tests" button
```

## What This Does

The updated devcontainer configuration:
1. Mounts the host's Docker socket (`/var/run/docker.sock`)
2. Installs Docker CLI inside the devcontainer
3. Adds your user to the docker group

This allows you to use Docker **from inside** the devcontainer, with containers running on the **host** system.

## Troubleshooting

### "Permission denied" when running Docker
```bash
# Check socket permissions
ls -la /var/run/docker.sock

# If needed, fix permissions
sudo chmod 666 /var/run/docker.sock
```

### "Cannot connect to Docker daemon"
1. Make sure you rebuilt the devcontainer after updating config
2. Check if Docker is running on the host system
3. Verify the socket is mounted: `ls -la /var/run/docker.sock`

### Need More Help?
See the detailed guide: [DEVCONTAINER_DOCKER_SETUP.md](DEVCONTAINER_DOCKER_SETUP.md)

## Why Do This?

The Docker sandbox feature:
- ✅ Runs tests in isolated containers
- ✅ Automatically generates Flask servers from OpenAPI specs
- ✅ Executes tests against the server in a sandbox
- ✅ Cleans up everything automatically
- ✅ No external services needed (no E2B)

Without Docker, the "Execute Tests" button won't work!
