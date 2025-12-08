#!/bin/bash
# Fix Docker PATH for devcontainer
# This ensures /usr/bin/docker (newer version) is used instead of /usr/local/bin/docker (older version from feature)

echo "Adding Docker PATH fix to shell configuration..."

# Add to .bashrc if not already there
if ! grep -q 'export PATH="/usr/bin:$PATH"' ~/.bashrc; then
    echo '' >> ~/.bashrc
    echo '# Prioritize /usr/bin/docker over /usr/local/bin/docker' >> ~/.bashrc
    echo 'export PATH="/usr/bin:$PATH"' >> ~/.bashrc
    echo "✓ Added PATH fix to ~/.bashrc"
else
    echo "✓ PATH fix already in ~/.bashrc"
fi

# Add to .bash_profile if it exists
if [ -f ~/.bash_profile ]; then
    if ! grep -q 'export PATH="/usr/bin:$PATH"' ~/.bash_profile; then
        echo '' >> ~/.bash_profile
        echo '# Prioritize /usr/bin/docker over /usr/local/bin/docker' >> ~/.bash_profile
        echo 'export PATH="/usr/bin:$PATH"' >> ~/.bash_profile
        echo "✓ Added PATH fix to ~/.bash_profile"
    else
        echo "✓ PATH fix already in ~/.bash_profile"
    fi
fi

echo ""
echo "Current Docker versions:"
echo "  /usr/bin/docker: $(/usr/bin/docker --version 2>/dev/null || echo 'not found')"
echo "  /usr/local/bin/docker: $(/usr/local/bin/docker --version 2>/dev/null || echo 'not found')"
echo ""
echo "Testing Docker connection:"
if /usr/bin/docker ps >/dev/null 2>&1; then
    echo "✓ Docker is working!"
else
    echo "✗ Docker connection failed"
    echo "  Try: sudo chmod 666 /var/run/docker.sock"
fi
echo ""
echo "🎉 Setup complete! Please run: source ~/.bashrc"
echo "   Or restart your terminal for changes to take effect."
