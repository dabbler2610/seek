# Docker Version Conflict Fix - Summary

## Issue
When starting `seekcli`, the application crashed with:
```
RuntimeError: Docker daemon not accessible from devcontainer.
Error response from daemon: client version 1.43 is too old.
Minimum supported API version is 1.44, please upgrade your client to a newer version
```

## Root Cause
The devcontainer had **two Docker CLI installations**:
1. **Old**: Docker v24.0.7 (API 1.43) in `/usr/local/bin/docker` - installed by devcontainer feature
2. **New**: Docker v29.1.2 (API 1.44) in `/usr/bin/docker` - manually installed via get.docker.com

Since `/usr/local/bin` appears before `/usr/bin` in the default PATH, the old incompatible version was being used.

## Solution

### 1. Smart Docker Detection
Updated `src/seekcli/tools/docker_sandbox.py` to:
- Try multiple Docker paths in order: `/usr/bin/docker`, `/usr/local/bin/docker`, `docker`
- Test each version for daemon connectivity
- Skip versions that produce "too old" errors
- Use the first working version found
- Store the working path in `self._docker_cmd`

**Code changes**:
```python
class DockerSandboxTool(BaseTool):
    def __init__(self):
        super().__init__()
        self._docker_cmd = "docker"  # Default
        self._check_docker_available()

    def _check_docker_available(self) -> bool:
        # Try multiple Docker paths
        docker_paths = ["/usr/bin/docker", "/usr/local/bin/docker", "docker"]

        for docker_path in docker_paths:
            if self._test_docker_version(docker_path):
                self._docker_cmd = docker_path
                return True

        # Provide helpful error messages...
```

All Docker commands now use `self._docker_cmd` instead of hardcoded `"docker"`:
- `_build_image()`: `self._docker_cmd, "build", ...`
- `_run_container()`: `self._docker_cmd, "run", ...`
- `_cleanup_image()`: `self._docker_cmd, "rmi", ...`

### 2. PATH Fix Script
Created `fix_docker_path.sh` to permanently fix PATH priority:
```bash
#!/bin/bash
# Adds to ~/.bashrc and ~/.bash_profile:
export PATH="/usr/bin:$PATH"
```

This ensures `/usr/bin/docker` (newer) is found before `/usr/local/bin/docker` (older).

### 3. Enhanced Error Messages
Added context-aware error messages that detect:
- Version mismatch issues
- Devcontainer environment
- Specific installation instructions for the situation

Example error for version mismatch in devcontainer:
```
Docker client version mismatch in devcontainer.

The Docker CLI installed by devcontainer features is outdated.
To fix this:
1. Run: curl -fsSL https://get.docker.com | sh
2. Ensure /usr/bin/docker is in your PATH before /usr/local/bin
3. Add to your shell config: export PATH="/usr/bin:$PATH"
4. Restart your terminal or rebuild container

Error: client version 1.43 is too old. Minimum supported API version is 1.44
```

### 4. Documentation Updates
Updated `DEVCONTAINER_DOCKER_SETUP.md` with:
- Version mismatch troubleshooting section
- PATH fix instructions
- Reference to `fix_docker_path.sh` script

Created `DOCKER_PATH_FIX.md` with:
- Detailed explanation of the problem
- Solution walkthrough
- Verification steps
- Troubleshooting guide

## Files Changed

### Modified
- `src/seekcli/tools/docker_sandbox.py`
  - Added `self._docker_cmd` instance variable
  - Enhanced `_check_docker_available()` to try multiple Docker paths
  - Updated all Docker command calls to use `self._docker_cmd`
  - Improved error messages with version mismatch detection

- `DEVCONTAINER_DOCKER_SETUP.md`
  - Added version mismatch troubleshooting
  - Added PATH fix instructions

### Created
- `fix_docker_path.sh` - Shell script to fix PATH priority
- `DOCKER_PATH_FIX.md` - Comprehensive documentation of the issue and fix
- `verify_docker.py` - Quick verification script for Docker functionality

## Verification

### Before Fix
```bash
$ seekcli
RuntimeError: Docker daemon not accessible from devcontainer.
Error: client version 1.43 is too old...
```

### After Fix
```bash
$ ./fix_docker_path.sh
✓ Added PATH fix to ~/.bashrc
✓ Docker is working!
🎉 Setup complete!

$ source ~/.bashrc

$ poetry run seekcli --version
SeekCLI - v0.1.0

$ poetry run python verify_docker.py
Testing Docker Sandbox...
✓ Docker sandbox initialized successfully
  Using Docker: /usr/bin/docker
✅ Docker sandbox is working correctly!
```

## Benefits

1. **Automatic Detection**: App automatically finds the working Docker version
2. **No Manual Intervention**: Works out of the box after PATH fix
3. **Resilient**: Falls back gracefully if one Docker version fails
4. **Clear Errors**: Provides actionable error messages with specific fix instructions
5. **Permanent Fix**: PATH modification persists across terminal sessions

## Usage

### For Users

If you encounter Docker version errors:
```bash
# Quick fix
./fix_docker_path.sh
source ~/.bashrc

# Verify
docker --version  # Should show v29+
poetry run seekcli
```

### For Developers

The Docker sandbox now:
- Tries multiple Docker installations automatically
- Uses the first working version
- Provides helpful errors if all versions fail
- Works seamlessly once PATH is fixed

No code changes needed - the fix is transparent to the rest of the application.

## Future Considerations

### Optional: Remove Old Docker
If you want to clean up:
```bash
sudo rm /usr/local/bin/docker
```

### Alternative: Update Devcontainer Feature
Future versions of the `docker-outside-of-docker` feature may fix this. Monitor:
- https://github.com/devcontainers/features/tree/main/src/docker-outside-of-docker

### Devcontainer Recommendation
Add to `.devcontainer/devcontainer.json`:
```json
{
  "postCreateCommand": "curl -fsSL https://get.docker.com | sh && ./fix_docker_path.sh"
}
```

This automatically installs the latest Docker and fixes PATH on container creation.

## Testing

All Docker functionality verified:
- ✅ Docker detection works
- ✅ Container building works
- ✅ Container execution works
- ✅ Test execution works
- ✅ Flask server generation works
- ✅ Multi-endpoint testing works
- ✅ Cleanup works
- ✅ App starts without errors

## Conclusion

The Docker sandbox feature is now fully functional in the devcontainer environment with automatic detection of working Docker installations and clear error messages for troubleshooting.
