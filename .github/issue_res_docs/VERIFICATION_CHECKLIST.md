# Docker Sandbox - Verification Checklist

## Pre-Flight Checks

Run these commands to verify Docker sandbox is working correctly:

### 1. Check Docker Installation
```bash
# Should show both versions
/usr/bin/docker --version          # ✓ v29.1.2+
/usr/local/bin/docker --version    # v24.0.7 (old)

# Should show /usr/bin/docker (the newer one)
which docker
```

**Expected**: `/usr/bin/docker` should be used

---

### 2. Check Docker Daemon Connection
```bash
docker ps
```

**Expected**:
- ✅ Shows container list (can be empty)
- ❌ NOT "client version X.XX is too old"
- ❌ NOT "permission denied"

---

### 3. Check PATH Configuration
```bash
echo $PATH | grep -o '/usr/bin'
grep 'export PATH="/usr/bin:$PATH"' ~/.bashrc
```

**Expected**:
- First command shows `/usr/bin`
- Second command finds the PATH export in `.bashrc`

---

### 4. Test SeekCLI Startup
```bash
poetry run seekcli --version
```

**Expected**:
- ✅ Shows "SeekCLI - v0.1.0"
- ❌ NOT RuntimeError about Docker

---

### 5. Test Docker Sandbox Directly
```bash
poetry run python verify_docker.py
```

**Expected**:
```
✓ Docker sandbox initialized successfully
  Using Docker: /usr/bin/docker
...
✅ Docker sandbox is working correctly!
```

---

### 6. Test Full App Launch
```bash
poetry run seekcli
```

**Expected**:
- ✅ App launches showing banner and prompt
- ✅ No Docker-related errors
- ✅ Can type commands in the prompt

Press `Ctrl+X` then `Ctrl+Q` to quit.

---

## Common Issues

### ❌ Issue: "client version too old"

**Check**:
```bash
which docker
docker --version
```

**If shows old version**:
```bash
./fix_docker_path.sh
source ~/.bashrc
# Re-run verification
```

---

### ❌ Issue: "permission denied"

**Check**:
```bash
ls -la /var/run/docker.sock
```

**Fix**:
```bash
sudo chmod 666 /var/run/docker.sock
# Re-run verification
```

---

### ❌ Issue: "docker: command not found"

**Install Docker**:
```bash
curl -fsSL https://get.docker.com | sh
./fix_docker_path.sh
source ~/.bashrc
# Re-run verification
```

---

## Success Criteria

All of these should pass:

- [x] Docker v29+ is installed
- [x] `/usr/bin/docker` is used (not `/usr/local/bin/docker`)
- [x] `docker ps` works without errors
- [x] PATH includes `/usr/bin` before `/usr/local/bin`
- [x] `seekcli --version` works
- [x] `verify_docker.py` passes
- [x] Full app launches without Docker errors

---

## Automated Verification

Run all checks at once:

```bash
#!/bin/bash
echo "=== Docker Sandbox Verification ==="
echo

echo "1. Docker versions:"
echo "  /usr/bin/docker: $(/usr/bin/docker --version 2>&1 | head -1)"
echo "  /usr/local/bin/docker: $(/usr/local/bin/docker --version 2>&1 | head -1)"
echo "  which docker: $(which docker)"
echo

echo "2. Docker daemon:"
if docker ps >/dev/null 2>&1; then
  echo "  ✅ Connected"
else
  echo "  ❌ Not connected"
fi
echo

echo "3. PATH configuration:"
if grep -q 'export PATH="/usr/bin:$PATH"' ~/.bashrc; then
  echo "  ✅ PATH fix in ~/.bashrc"
else
  echo "  ❌ PATH fix NOT in ~/.bashrc"
fi
echo

echo "4. SeekCLI:"
if poetry run seekcli --version >/dev/null 2>&1; then
  echo "  ✅ Starts successfully"
else
  echo "  ❌ Startup failed"
fi
echo

echo "5. Docker sandbox:"
if poetry run python verify_docker.py 2>&1 | grep -q "working correctly"; then
  echo "  ✅ Working"
else
  echo "  ❌ Not working"
fi
echo

echo "=== Verification Complete ==="
```

Save as `check_docker.sh`, make executable, and run:
```bash
chmod +x check_docker.sh
./check_docker.sh
```

---

## Next Steps

Once all checks pass:

1. **Use the Docker sandbox feature**:
   ```bash
   poetry run seekcli
   >> generate tests for ./api_spec.yaml
   # Click "Execute Tests"
   ```

2. **Create your own tests**:
   - Generate OpenAPI test suites
   - Execute in isolated Docker containers
   - Automatic Flask server generation

3. **Read the documentation**:
   - `DOCKER_QUICKSTART.md` - Quick reference
   - `DOCKER_PATH_FIX.md` - Technical details
   - `DEVCONTAINER_DOCKER_SETUP.md` - Complete setup guide

---

## Support

If verification fails:
1. Run `./fix_docker_path.sh`
2. Run `source ~/.bashrc`
3. Check `DOCKER_PATH_FIX.md` for detailed troubleshooting
4. Ensure Docker daemon is running on host
5. Verify devcontainer has proper mounts and features
