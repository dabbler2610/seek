#!/bin/bash
# Setup script to enable Docker in devcontainer

echo "🐳 SeekCLI Docker Sandbox Setup for Devcontainer"
echo "================================================"
echo ""

# Check if we're in a devcontainer
if [ ! -f "/.dockerenv" ] && [ ! -f "/run/.containerenv" ]; then
    echo "⚠️  This script is meant to be run inside a devcontainer."
    echo "   If you're on a host system, Docker should already be available."
    exit 1
fi

echo "✓ Detected devcontainer environment"
echo ""

# Check if Docker CLI is available
if command -v docker &> /dev/null; then
    echo "✓ Docker CLI is installed"

    # Check if Docker daemon is accessible
    if docker ps &> /dev/null; then
        echo "✓ Docker daemon is accessible"
        echo ""
        echo "🎉 Docker is fully configured!"
        echo ""
        echo "You can now run:"
        echo "  poetry run python test_docker_sandbox.py"
        echo "  poetry run seekcli"
        exit 0
    else
        echo "❌ Docker daemon is NOT accessible"
        echo ""
        echo "This means Docker CLI is installed but can't connect to the daemon."
        echo ""
    fi
else
    echo "❌ Docker CLI is NOT installed"
    echo ""
fi

echo "To fix this, you need to:"
echo ""
echo "1. Update devcontainer configuration:"
echo "   cd .devcontainer"
echo "   cp devcontainer.docker-enabled.json devcontainer.json"
echo ""
echo "2. Rebuild the devcontainer:"
echo "   • Press Ctrl+Shift+P (or Cmd+Shift+P on Mac)"
echo "   • Type: Dev Containers: Rebuild Container"
echo "   • Press Enter"
echo ""
echo "3. After rebuild, run this script again to verify"
echo ""
echo "For detailed instructions, see: DEVCONTAINER_DOCKER_SETUP.md"
echo ""
echo "Quick command to update config:"
echo "  cp .devcontainer/devcontainer.docker-enabled.json .devcontainer/devcontainer.json"
echo ""
