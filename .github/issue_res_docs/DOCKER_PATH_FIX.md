# Docker PATH Fix for Devcontainer

## Problem

When using the `docker-outside-of-docker` feature in a devcontainer, it may install an outdated Docker CLI (v24.x) in `/usr/local/bin/docker`. When you later install a newer Docker CLI (v29.x) using `get.docker.com`, it gets installed to `/usr/bin/docker`.

Since `/usr/local/bin` typically appears before `/usr/bin` in PATH, the old version is used by default, causing errors:

```
Error response from daemon: client version 1.43 is too old.
Minimum supported API version is 1.44, please upgrade your client to a newer version
```

## Solution

The `fix_docker_path.sh` script resolves this by:
1. Adding `/usr/bin` to the front of your PATH
2. Updating your shell configuration files (`.bashrc`, `.bash_profile`)
3. Verifying both Docker versions and connection

## Usage

### Quick Fix

```bash
# Run the fix script
./fix_docker_path.sh

# Apply changes
source ~/.bashrc

# Verify
docker --version  # Should show v29.x
docker ps         # Should work without errors
```

### What the Script Does

1. **Updates Shell Configuration**:
   ```bash
   export PATH="/usr/bin:$PATH"
   ```
   This ensures `/usr/bin/docker` (newer) is found before `/usr/local/bin/docker` (older).

2. **Checks Both Versions**:
   - `/usr/bin/docker`: Docker v29.1.2 (newer, working)
   - `/usr/local/bin/docker`: Docker v24.0.7 (older, incompatible)

3. **Verifies Connection**:
   Tests that Docker can connect to the daemon successfully.

### Manual Alternative

If you prefer to fix it manually:

```bash
# Add to ~/.bashrc
echo 'export PATH="/usr/bin:$PATH"' >> ~/.bashrc

# Apply changes
source ~/.bashrc

# Verify
which docker      # Should show /usr/bin/docker
docker --version  # Should show v29+
docker ps         # Should work
```

## Why This Happens

1. **Devcontainer feature** (`docker-outside-of-docker:1`) installs Docker CLI v24.0.7 to `/usr/local/bin`
2. You run `curl -fsSL https://get.docker.com | sh` which installs Docker CLI v29.1.2 to `/usr/bin`
3. Default PATH has `/usr/local/bin` before `/usr/bin`, so the old version is used
4. Old client (v24.x, API 1.43) is incompatible with newer daemon (API 1.44+)

## Integration with SeekCLI

The SeekCLI Docker sandbox now automatically detects this situation:

```python
# In docker_sandbox.py
def _check_docker_available(self):
    # Try multiple Docker paths in order
    docker_paths = ["/usr/bin/docker", "/usr/local/bin/docker", "docker"]

    for docker_path in docker_paths:
        # Test if this Docker version works
        if can_connect_to_daemon(docker_path):
            self._docker_cmd = docker_path  # Use the working one
            return True
```

This means SeekCLI will:
1. Try `/usr/bin/docker` first (newer version)
2. Fall back to `/usr/local/bin/docker` if needed
3. Use whichever version can successfully connect to the daemon
4. Provide helpful error messages if all versions fail

## Verification

After running the fix, you should see:

```bash
$ docker --version
Docker version 29.1.2, build 890dcca

$ which docker
/usr/bin/docker

$ docker ps
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
# (empty list is fine - means Docker is working)

$ poetry run seekcli
# App should start without Docker errors
```

## Troubleshooting

### Fix didn't work after running script

Make sure you applied the changes:
```bash
source ~/.bashrc
# Or close and reopen your terminal
```

### Still getting version errors

Check which Docker is being used:
```bash
which docker
/usr/bin/docker --version
/usr/local/bin/docker --version
```

### Want to permanently remove old Docker

```bash
# Remove old Docker CLI (optional)
sudo rm /usr/local/bin/docker

# Now only the new version exists
which docker  # /usr/bin/docker
```

## Related Files

- `fix_docker_path.sh` - This fix script
- `DEVCONTAINER_DOCKER_SETUP.md` - Full devcontainer Docker setup guide
- `src/seekcli/tools/docker_sandbox.py` - Smart Docker detection logic
- `.devcontainer/devcontainer.docker-enabled.json` - Devcontainer configuration

## Additional Resources

- [Docker Install Script](https://get.docker.com)
- [Docker Outside of Docker Feature](https://github.com/devcontainers/features/tree/main/src/docker-outside-of-docker)
- [Devcontainer Specification](https://containers.dev/)
