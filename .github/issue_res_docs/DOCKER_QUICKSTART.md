# Quick Start: Docker Sandbox in Devcontainer

## 🚀 TL;DR - Fast Setup

```bash
# 1. Fix Docker PATH (one-time setup)
./fix_docker_path.sh
source ~/.bashrc

# 2. Verify Docker works
docker --version  # Should show v29+
docker ps         # Should connect without errors

# 3. Start the app
poetry run seekcli

# 4. (Optional) Test Docker sandbox
poetry run python verify_docker.py
```

## ❌ Common Error

**Symptom**: App crashes on startup with:
```
RuntimeError: Docker daemon not accessible from devcontainer.
client version 1.43 is too old. Minimum supported API version is 1.44
```

**Cause**: Old Docker CLI (v24) being used instead of new Docker CLI (v29)

**Fix**: Run `./fix_docker_path.sh` and restart terminal

## ✅ What Should Work

After the fix:
- ✅ `seekcli` starts without errors
- ✅ `docker ps` shows container list
- ✅ `docker --version` shows v29.1.2+
- ✅ `which docker` shows `/usr/bin/docker`
- ✅ OpenAPI test generation and execution works

## 📚 Full Documentation

- **PATH Fix Details**: See `DOCKER_PATH_FIX.md`
- **Complete Setup Guide**: See `DEVCONTAINER_DOCKER_SETUP.md`
- **Fix Summary**: See `DOCKER_VERSION_FIX.md`

## 🔧 Troubleshooting

### App still crashes after fix?
```bash
# Make sure you sourced the changes
source ~/.bashrc

# Or restart terminal
exit
# (open new terminal)
```

### Docker command not found?
```bash
# Install Docker
curl -fsSL https://get.docker.com | sh
./fix_docker_path.sh
source ~/.bashrc
```

### Permission denied?
```bash
sudo chmod 666 /var/run/docker.sock
```

## 🎯 Using the Docker Sandbox Feature

Once setup is complete:

1. **Start the app**:
   ```bash
   poetry run seekcli
   ```

2. **Generate tests** for an OpenAPI spec:
   ```
   >> generate tests for ./api_spec.yaml
   ```

3. **Execute tests** in Docker sandbox:
   - Click "Execute Tests" button
   - Tests run in isolated Docker container
   - Flask server auto-generated from spec
   - Results shown in real-time

## 🎉 That's It!

The Docker sandbox should now work seamlessly. The app automatically:
- Detects the correct Docker version
- Uses the working installation
- Provides helpful errors if something's wrong
