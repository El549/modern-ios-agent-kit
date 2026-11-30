#!/usr/bin/env bash
set -euo pipefail

# One-line installer for modern-ios-agent-kit
# Usage (remote):
#   curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/install.sh | bash
# Usage (local checkout):
#   ./install.sh

INSTALL_DIR="${IOS_AGENT_KIT_DIR:-$HOME/.agents/modern-ios-agent-kit}"
BIN_DIR="${IOS_AGENT_KIT_BIN_DIR:-$HOME/.local/bin}"
REPO_URL="${IOS_AGENT_KIT_REPO:-https://github.com/El549/modern-ios-agent-kit.git}"

SCRIPT_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

mkdir -p "$(dirname "$INSTALL_DIR")" "$BIN_DIR"

if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/bin/ios-agent-init" ]; then
  echo "Detected local repository at $SCRIPT_DIR"
  if [ "$SCRIPT_DIR" != "$INSTALL_DIR" ]; then
    rm -rf "$INSTALL_DIR"
    ln -s "$SCRIPT_DIR" "$INSTALL_DIR"
    echo "Linked $INSTALL_DIR -> $SCRIPT_DIR"
  fi
else
  if [ -d "$INSTALL_DIR/.git" ]; then
    echo "Updating existing installation at $INSTALL_DIR..."
    git -C "$INSTALL_DIR" pull --ff-only
  else
    if [ -e "$INSTALL_DIR" ]; then
      echo "Removing previous non-git directory at $INSTALL_DIR..."
      rm -rf "$INSTALL_DIR"
    fi
    echo "Cloning modern-ios-agent-kit into $INSTALL_DIR..."
    git clone --depth 1 "$REPO_URL" "$INSTALL_DIR"
  fi
fi

chmod +x "$INSTALL_DIR/bin/ios-agent-init" "$INSTALL_DIR/bin/lib/init.py"
ln -sf "$INSTALL_DIR/bin/ios-agent-init" "$BIN_DIR/ios-agent-init"

echo ""
echo "✅ Installed ios-agent-init -> $BIN_DIR/ios-agent-init"

if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
  echo ""
  echo "⚠ $BIN_DIR is not currently in your PATH. Add it to ~/.zshrc:"
  echo "  echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.zshrc && source ~/.zshrc"
fi

echo ""
echo "Next step: cd into any iOS project root and run:"
echo "  ios-agent-init"
