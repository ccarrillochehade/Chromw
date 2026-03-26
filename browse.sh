#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

# --- Ensure node/npx are in PATH (nvm, fnm, homebrew, volta) ---
# MCP servers are spawned as subprocesses and inherit our PATH.
# Node version managers only set up PATH in interactive shells,
# so we must source them here explicitly.

if [ -z "${NVM_DIR:-}" ]; then
    export NVM_DIR="${HOME}/.nvm"
fi
if [ -s "${NVM_DIR}/nvm.sh" ]; then
    . "${NVM_DIR}/nvm.sh" --no-use 2>/dev/null
    nvm use default --silent 2>/dev/null || true
fi

if command -v fnm &>/dev/null; then
    eval "$(fnm env --shell bash 2>/dev/null)" || true
fi

if [ -s "${HOME}/.volta/bin/volta" ]; then
    export VOLTA_HOME="${HOME}/.volta"
    export PATH="${VOLTA_HOME}/bin:${PATH}"
fi

# Homebrew on macOS (Apple Silicon and Intel)
for brew_node in /opt/homebrew/bin /usr/local/bin; do
    if [ -x "${brew_node}/node" ] && ! command -v node &>/dev/null; then
        export PATH="${brew_node}:${PATH}"
    fi
done

# --- Check prerequisites ---

if ! command -v python3 &>/dev/null; then
    echo "Error: python3 not found in PATH."
    echo "Install Python 3.8+ from https://www.python.org/"
    exit 1
fi

if ! command -v claude &>/dev/null; then
    echo "Error: claude not found in PATH."
    echo "Install Claude Code: https://docs.anthropic.com/en/docs/claude-code"
    exit 1
fi

if ! command -v npx &>/dev/null; then
    echo "Error: npx not found in PATH."
    echo
    echo "Install Node.js (includes npx):"
    if [ "$(uname)" = "Darwin" ]; then
        echo "  brew install node        (recommended)"
        echo "  -- or download from https://nodejs.org/"
    else
        echo "  sudo apt install nodejs npm   (Debian/Ubuntu)"
        echo "  sudo dnf install nodejs       (Fedora)"
        echo "  -- or download from https://nodejs.org/"
    fi
    echo
    echo "  If using nvm:   nvm install --lts"
    echo "  If using fnm:   fnm install --lts"
    exit 1
fi

# --- Launch ---

echo "Starting shared browser..."
python3 browser.py "$@"

echo
echo "Starting Claude Code with shared browser..."
echo
exec claude --name "browse" --mcp-config .claude/mcp.json --allowedTools "mcp__playwright" "Bash(curl:*)" "Bash(python:*)" "Bash(python3:*)" "Bash(node:*)" "Bash(npx:*)" "Bash(which:*)" --append-system-prompt "A shared browser window is open and connected via Playwright MCP. Use it for any web task -- navigate, click, fill forms, read pages, take screenshots. The user sees the browser in real time. Ask before opening new tabs, windows, or restarting the browser. If connection is lost, ask before restarting with: python3 browser.py. On your first response, briefly greet the user and confirm the browser is ready."
