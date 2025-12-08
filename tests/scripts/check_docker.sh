#!/bin/bash
# Automated Docker Sandbox Verification Script

echo "=== Docker Sandbox Verification ==="
echo

# Function to check and report
check_status() {
    if [ $1 -eq 0 ]; then
        echo "  ✅ $2"
        return 0
    else
        echo "  ❌ $2"
        return 1
    fi
}

failures=0

# 1. Check Docker versions
echo "1. Docker Installations:"
if [ -f /usr/bin/docker ]; then
    version=$(/usr/bin/docker --version 2>&1 | head -1)
    echo "  /usr/bin/docker: $version"
else
    echo "  /usr/bin/docker: NOT FOUND"
    ((failures++))
fi

if [ -f /usr/local/bin/docker ]; then
    version=$(/usr/local/bin/docker --version 2>&1 | head -1)
    echo "  /usr/local/bin/docker: $version"
else
    echo "  /usr/local/bin/docker: not found (ok)"
fi

which_docker=$(which docker 2>/dev/null)
echo "  Active (which): $which_docker"
if [[ "$which_docker" == "/usr/bin/docker" ]]; then
    echo "  ✅ Using correct Docker"
else
    echo "  ⚠️  Not using /usr/bin/docker"
    ((failures++))
fi
echo

# 2. Check Docker daemon connection
echo "2. Docker Daemon:"
if docker ps >/dev/null 2>&1; then
    echo "  ✅ Connected successfully"
else
    error=$(docker ps 2>&1)
    echo "  ❌ Connection failed"
    echo "     $error"
    ((failures++))
fi
echo

# 3. Check PATH configuration
echo "3. PATH Configuration:"
if grep -q 'export PATH="/usr/bin:$PATH"' ~/.bashrc 2>/dev/null; then
    echo "  ✅ PATH fix in ~/.bashrc"
else
    echo "  ❌ PATH fix NOT in ~/.bashrc"
    echo "     Run: ./fix_docker_path.sh"
    ((failures++))
fi

if echo "$PATH" | grep -q "^/usr/bin"; then
    echo "  ✅ /usr/bin is first in PATH"
else
    echo "  ⚠️  /usr/bin not first in PATH"
    echo "     Run: source ~/.bashrc"
fi
echo

# 4. Check SeekCLI
echo "4. SeekCLI Application:"
if cd /home/seek-dev/seek 2>/dev/null && poetry run seekcli --version >/dev/null 2>&1; then
    version=$(poetry run seekcli --version 2>&1)
    echo "  ✅ Starts successfully"
    echo "     $version"
else
    echo "  ❌ Startup failed"
    ((failures++))
fi
echo

# 5. Check Docker sandbox tool
echo "5. Docker Sandbox Tool:"
if cd /home/seek-dev/seek 2>/dev/null && [ -f verify_docker.py ]; then
    if timeout 120 poetry run python verify_docker.py 2>&1 | grep -q "working correctly"; then
        echo "  ✅ Docker sandbox working"
    else
        echo "  ❌ Docker sandbox test failed"
        ((failures++))
    fi
else
    echo "  ⚠️  verify_docker.py not found (skipping)"
fi
echo

# Summary
echo "=== Verification Summary ==="
if [ $failures -eq 0 ]; then
    echo "🎉 All checks passed!"
    echo ""
    echo "Docker sandbox is ready to use:"
    echo "  poetry run seekcli"
    exit 0
else
    echo "❌ $failures check(s) failed"
    echo ""
    echo "Common fixes:"
    echo "  1. Run: ./fix_docker_path.sh"
    echo "  2. Run: source ~/.bashrc"
    echo "  3. Check: sudo chmod 666 /var/run/docker.sock"
    echo ""
    echo "See DOCKER_PATH_FIX.md for detailed troubleshooting"
    exit 1
fi
