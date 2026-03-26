@echo off
setlocal

cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Error: python not found in PATH.
    echo Install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)

where claude >nul 2>nul
if errorlevel 1 (
    echo Error: claude not found in PATH.
    echo Install Claude Code: https://docs.anthropic.com/en/docs/claude-code
    pause
    exit /b 1
)

echo Starting shared browser...
python browser.py %*
if errorlevel 1 (
    echo.
    echo Browser failed to start. See errors above.
    pause
    exit /b 1
)

echo.
echo Starting Claude Code with shared browser...
echo.
claude --name "browse" --mcp-config .claude/mcp.json --allowedTools "mcp__playwright" "Bash(curl:*)" "Bash(python:*)" "Bash(python3:*)" "Bash(node:*)" "Bash(npx:*)" "Bash(which:*)" --append-system-prompt "A shared browser window is open and connected via Playwright MCP. Use it for any web task -- navigate, click, fill forms, read pages, take screenshots. The user sees the browser in real time. Ask before opening new tabs, windows, or restarting the browser. If connection is lost, ask before restarting with: python browser.py. On your first response, briefly greet the user and confirm the browser is ready."
