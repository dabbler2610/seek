# Using Docker Sandbox in a Devcontainer

## Problem
When running inside a devcontainer, Docker is not directly available because the devcontainer itself is already running inside Docker. You'll see:
```bash
$ docker --version
bash: docker: command not found
```

## Solutions

There are 3 approaches to enable Docker inside a devcontainer:

### Option 1: Docker-outside-of-Docker (Recommended) ✅

This approach uses the host's Docker daemon from inside the devcontainer by mounting the Docker socket.

#### Setup Steps:

1. **Update `.devcontainer/devcontainer.json`**:
```json
{
  "build": {
    "dockerfile": "Dockerfile"
  },
  "mounts": [
    "source=/var/run/docker.sock,target=/var/run/docker.sock,type=bind"
  ],
  "features": {
    "ghcr.io/devcontainers/features/docker-outside-of-docker:1": {}
  },
  "remoteUser": "seek-dev",
  "workspaceMount": "source=${localWorkspaceFolder},target=/home/seek-dev/seek,type=bind,consistency=cached",
  "workspaceFolder": "/home/seek-dev/seek"
}
```

2. **Rebuild the devcontainer**:
   - Press `Ctrl+Shift+P`
   - Select "Dev Containers: Rebuild Container"
   - Wait for rebuild to complete

3. **Verify Docker access**:
```bash
docker --version
docker ps
```

#### Advantages:
- ✅ Uses host Docker (no nested Docker overhead)
- ✅ Fast and efficient
- ✅ Images cached on host
- ✅ Simple setup

#### Considerations:
- Containers run on the host, not inside devcontainer
- Docker socket permissions may need adjustment
- **Important**: The Docker feature may install an outdated Docker CLI. If you see "client version X.XX is too old" errors:
  ```bash
  # Install newer Docker CLI
  curl -fsSL https://get.docker.com | sh

  # Fix PATH to prioritize /usr/bin/docker over /usr/local/bin/docker
  ./fix_docker_path.sh

  # Or manually add to ~/.bashrc:
  echo 'export PATH="/usr/bin:$PATH"' >> ~/.bashrc
  source ~/.bashrc
  ```

---

### Option 2: Docker-in-Docker (DinD)

Run a separate Docker daemon inside the devcontainer.

#### Setup:
```json
{
  "features": {
    "ghcr.io/devcontainers/features/docker-in-docker:2": {}
  },
  "privileged": true
}
```

#### Advantages:
- ✅ True isolation
- ✅ Separate Docker daemon

#### Disadvantages:
- ❌ Higher resource usage
- ❌ Slower
- ❌ More complex

---

### Option 3: Fallback to Host Docker CLI

If you can't modify devcontainer config, you can manually install Docker CLI:

```bash
# Install Docker CLI only (inside devcontainer)
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh --dry-run  # CLI only, no daemon

# Add user to docker group
sudo usermod -aG docker $USER
newgrp docker

# Test
docker --version
```

Then manually mount the socket:
```bash
# Check if socket exists
ls -la /var/run/docker.sock

# If not, you'll need to rebuild devcontainer with socket mount
```

---

## Quick Start (Recommended Path)

### 1. Update devcontainer configuration

Create/update `.devcontainer/devcontainer.json`:

```json
{
  "build": {
    "dockerfile": "Dockerfile"
  },
  "customizations": {
    "vscode": {
      "extensions": [
        "ms-python.python",
        "ms-azuretools.vscode-docker",
        "ms-python.black-formatter",
        "ms-python.flake8",
        "ms-python.isort",
        "tamasfe.even-better-toml"
      ]
    }
  },
  "runArgs": [
    "--hostname=seekcli-ai"
  ],
  "mounts": [
    "source=/var/run/docker.sock,target=/var/run/docker.sock,type=bind"
  ],
  "features": {
    "ghcr.io/devcontainers/features/docker-outside-of-docker:1": {}
  },
  "remoteUser": "seek-dev",
  "workspaceMount": "source=${localWorkspaceFolder},target=/home/seek-dev/seek,type=bind,consistency=cached",
  "workspaceFolder": "/home/seek-dev/seek"
}
```

### 2. Rebuild devcontainer

```
Ctrl+Shift+P → "Dev Containers: Rebuild Container"
```

### 3. Verify setup

```bash
# Check Docker CLI
docker --version

# Check Docker daemon access
docker ps

# Test with hello-world
docker run --rm hello-world
```

### 4. Test seekcli sandbox

```bash
# Run the test
poetry run python test_docker_sandbox.py

# Or use the UI
poetry run seekcli
>> generate tests for ./test_sample_api.yaml
# Click "Execute Tests"
```

---

## Troubleshooting

### Issue: "Cannot connect to Docker daemon"

**Check socket permissions**:
```bash
ls -la /var/run/docker.sock
```

**Solution**:
```bash
# Add yourself to docker group
sudo usermod -aG docker $USER
newgrp docker

# Or fix socket permissions
sudo chmod 666 /var/run/docker.sock
```

### Issue: "Permission denied" when running Docker

**Solution**:
```bash
# Restart devcontainer after adding to docker group
# Ctrl+Shift+P → "Dev Containers: Rebuild Container"
```

### Issue: Docker socket not mounted

**Check**:
```bash
ls -la /var/run/docker.sock
```

If file doesn't exist, the socket wasn't mounted. Rebuild devcontainer with updated config.

### Issue: "docker: command not found" after rebuild

**Check if feature installed**:
```bash
which docker
```

If not found, the feature didn't install. Try manually:
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
```

### Issue: "client version X.XX is too old"

This happens when the devcontainer feature installs an outdated Docker CLI that's incompatible with the host's Docker daemon.

**Error example**:
```
Error response from daemon: client version 1.43 is too old.
Minimum supported API version is 1.44, please upgrade your client to a newer version
```

**Solution**:
```bash
# Install newer Docker CLI
curl -fsSL https://get.docker.com | sh

# Fix PATH priority (use our helper script)
./fix_docker_path.sh

# Or manually add to ~/.bashrc:
echo 'export PATH="/usr/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc

# Verify
docker --version  # Should show v29+ now
docker ps         # Should work without errors
```

The fix ensures `/usr/bin/docker` (newer) is used instead of `/usr/local/bin/docker` (older from feature).

---

## Security Considerations

### Docker Socket Access

Mounting `/var/run/docker.sock` gives the devcontainer **full control** over the host's Docker daemon. This means:

⚠️ **Security Implications**:
- Container can create/delete other containers
- Can access host filesystem via volume mounts
- Can run privileged containers

✅ **Safe for**:
- Local development
- Trusted devcontainers
- Personal machines

❌ **Not recommended for**:
- Untrusted code
- Shared/production environments
- Public CI/CD without isolation

### Best Practices

1. **Use in trusted environments only**
2. **Don't expose devcontainer to internet**
3. **Review Dockerfile before building**
4. **Use Docker-in-Docker for untrusted code**

---

## Alternative: Mock Docker for Testing

If you can't enable Docker, the DockerSandboxTool can be modified to detect the environment and fall back gracefully:

```python
# In docker_sandbox.py
def _check_docker_available(self) -> bool:
    try:
        result = subprocess.run(["docker", "--version"], ...)
        return result.returncode == 0
    except:
        # Fallback: use local execution instead
        return False
```

Then tests would run locally without Docker isolation (less secure but functional).

---

## Summary

**Recommended Setup**:
1. Add Docker socket mount to `devcontainer.json`
2. Add `docker-outside-of-docker` feature
3. Rebuild devcontainer
4. Verify with `docker --version`
5. Run seekcli sandbox tests

This gives you full Docker capabilities inside your devcontainer! 🐳
