#!/bin/bash
# CogniSort Installation Script
# Usage: ./install.sh

set -e

echo "Installing CogniSort..."

# Install package
pip install -e .

# Create bin symlink
mkdir -p ~/.local/bin
ln -sf "$(pwd)/bin/cognisort" ~/.local/bin/cognisort

# Run setup
echo ""
echo "Running MCP setup..."
python3 setup.py --all

echo ""
echo "✅ Installation complete!"
echo ""
echo "Commands available:"
echo "  cognisort --help      Show help"
echo "  cognisort run         Start MCP server"
echo "  cognisort setup       Configure integrations"
echo ""
echo "Make sure ~/.local/bin is in your PATH"
echo "To add: export PATH=\$PATH:\$HOME/.local/bin"