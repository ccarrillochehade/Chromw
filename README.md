# claude-browser-control

**Give Claude Code eyes and hands in your browser.** One script opens a shared browser window and drops you into a Claude Code session that's ready to use it. You watch. Claude fills out forms, clicks buttons, reads tables. You jump in whenever you want.

## Quickstart

**Windows:**
```
browse.cmd
```

**macOS / Linux:**
```bash
./browse.sh
```

That's it. A browser opens, Claude Code starts, greets you, and is ready for browser tasks.

## Try It

Once Claude Code is running, try these prompts. Each uses a free, public website -- no accounts needed:

**Read and analyze a data table:**
> *"Go to https://the-internet.herokuapp.com/tables and tell me: who has the highest due amount? Sort the table by last name to verify."*

**Fill out a form:**
> *"Open https://demoqa.com/text-box, fill in the form with realistic test data, and submit it."*

**Log in and browse a demo store:**
> *"Go to https://www.saucedemo.com -- the login credentials are shown on the page. Log in, add the cheapest item to the cart, and go to checkout."*

**Summarize live content:**
> *"Open https://news.ycombinator.com, read the top 5 stories, and give me a one-sentence summary of each."*

Claude reads the live page, clicks elements, fills fields, and reports back -- all in a browser window you can watch in real time.

## How It Works

```
browse.cmd / browse.sh
   |
   +--> python browser.py     (finds & launches browser with remote debugging)
   |
   +--> claude                 (starts Claude Code, browser-aware)
   |
   You  <---->  [ Browser Window ]  <---->  Claude Code
                  (one window, two drivers)
```

The script auto-detects any Chromium-based browser on your system, launches it with a separate profile so it doesn't interfere with your normal browsing, and starts Claude Code with instructions to use it.

## Taking Turns

While Claude is working (you'll see it thinking in the terminal), let it drive the browser. When Claude returns to the prompt, the window is yours. If you do click something mid-turn, Claude will notice the changed page and adapt -- but it's cleaner to take turns.

## Prerequisites

You need four things installed before running. Here's how to check and install each one:

### 1. Python 3.8+

Check: `python --version` (Windows) or `python3 --version` (macOS/Linux)

Install:
- **Windows**: Download from [python.org](https://www.python.org/downloads/). During install, check **"Add Python to PATH"**.
- **macOS**: `brew install python` or download from [python.org](https://www.python.org/downloads/)
- **Linux**: `sudo apt install python3` (Debian/Ubuntu) or `sudo dnf install python3` (Fedora)

### 2. Node.js 18+ with npx

Check: `npx --version`

Install: Download from [nodejs.org](https://nodejs.org/) (LTS recommended). npx is included automatically.

### 3. Claude Code

Check: `claude --version`

Install and authenticate:
```bash
npm install -g @anthropic-ai/claude-code
claude  # follow the login prompts on first run
```

You need an active [Anthropic account](https://console.anthropic.com/) with API access or a Claude subscription.

### 4. A Chromium-based browser

The launcher auto-detects your browser. See [Supported Browsers](#supported-browsers) below for the full list.

- **Windows**: Edge is pre-installed on Windows 10/11 -- you're likely already set.
- **macOS/Linux**: Install Chrome, Chromium, or Brave if you don't have one.

## CLI Flags

All flags pass through from the launcher scripts to `browser.py`:

```bash
# Use a specific browser
browse.cmd --browser brave

# Open a specific page on launch
browse.cmd --url https://example.com

# Custom port
browse.cmd --port 9333

# Headless mode (no visible window -- Claude still controls it)
browse.cmd --headless

# Troubleshoot detection
python browser.py --verbose
python browser.py --list-browsers
```

### Running the parts separately

```bash
# Step 1: start the browser
python browser.py

# Step 2: start Claude Code from this directory
claude
```

When running separately, Claude Code picks up `.claude/mcp.json` and `CLAUDE.md` automatically, but won't get the browser-aware greeting -- use `browse.cmd`/`browse.sh` for the full experience.

## Configuration

For persistent settings, copy `config.example.json` to `config.json` (gitignored):

```json
{
  "chromium_path": "",
  "port": 9222
}
```

| Field | Description |
|-------|-------------|
| `chromium_path` | Full path to browser executable. Leave empty for auto-detection. |
| `port` | CDP port. CLI `--port` overrides this. Default: 9222. |

The port is kept in sync automatically -- `browser.py` updates `.claude/mcp.json` with the resolved port on every launch, so you never have a mismatch.

## If Auto-Detection Misses Your Browser

First, check what's detected:

```bash
python browser.py --list-browsers
```

If your browser isn't listed, either select it by name or path:

```bash
browse.cmd --browser /path/to/your/browser
```

Or create a persistent config:

```bash
cp config.example.json config.json
```

```json
{
  "chromium_path": "/path/to/your/browser"
}
```

## Supported Browsers

Any Chromium-based browser works. Listed in detection preference order (open-source first):

| Browser | Windows | macOS | Linux | Name for `--browser` |
|---------|---------|-------|-------|---------------------|
| **Chromium** | AppData, Program Files, Registry | /Applications, Spotlight | /usr/bin, Snap, Flatpak | `chromium` |
| **Brave** | AppData, Program Files, Registry | /Applications, Spotlight | /usr/bin, Snap, Flatpak | `brave` |
| **Vivaldi** | AppData, Program Files | /Applications, Spotlight | /usr/bin, Flatpak | `vivaldi` |
| **Google Chrome** | AppData, Program Files | /Applications, Spotlight | /usr/bin, Flatpak | `chrome` |
| **Microsoft Edge** | Program Files, Registry | /Applications, Spotlight | /usr/bin, Flatpak | `edge` |
| **Opera** | AppData, Program Files | /Applications, Spotlight | /usr/bin, Snap | `opera` |
| **SRWare Iron** | AppData, Program Files | -- | /usr/bin | `iron` |
| **Thorium** | AppData, Program Files | /Applications | /usr/bin | `thorium` |
| **Arc** | AppData | /Applications, Spotlight | -- | `arc` |
| **Yandex Browser** | AppData | /Applications, Spotlight | /usr/bin | `yandex` |

On all platforms, PATH lookup is used as a final fallback. On Windows, the Registry (`App Paths` + `Uninstall` keys) catches non-standard install locations. On macOS, Spotlight (`mdfind`) finds browsers anywhere on disk. On Linux, `xdg-settings`, `/etc/alternatives`, Snap, and Flatpak are all checked.

### Why not Firefox?

This tool uses the Chrome DevTools Protocol (CDP) to share a browser window between you and Claude Code. CDP is built into Chromium-based browsers only. Firefox uses a different remote debugging protocol that is not compatible.

### How is this different from `claude --chrome`?

Claude Code has a built-in `--chrome` flag that connects to your running Chrome/Edge via a browser extension. Both approaches work -- they're complementary:

| | `claude --chrome` | This tool |
|---|---|---|
| **Setup** | Install browser extension | Just run `browse.cmd` / `browse.sh` |
| **Profile** | Your real browser (cookies, logins, tabs) | Isolated clean profile |
| **Browsers** | Chrome and Edge only | Any Chromium-based (10 browsers) |
| **Side-by-side** | Attaches to your daily browser | Separate instance, daily browser untouched |
| **Headless mode** | No | Yes (`--headless`) |
| **Config** | Managed by extension | Full control (port, browser, config.json) |

**Use `claude --chrome`** when you want Claude to see your logged-in sessions and existing tabs.

**Use this tool** when you want isolation, reproducibility, headless mode, or a dedicated browser for automation work.

## Why a Separate Browser Profile?

The browser launches with `--user-data-dir=cdp-profile/` (gitignored). This is separate from your normal profile because:

- **Chromium silently ignores a second launch** if another instance uses the same profile. A dedicated profile guarantees the debug-enabled instance starts reliably.
- **Your daily browsing is untouched.** Bookmarks, cookies, and extensions are not affected.

## Using from Python Scripts

You can also connect your own scripts to the running browser:

```bash
pip install playwright
```

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://localhost:9222")
    page = browser.contexts[0].pages[0]
    print(page.title())
```

## Troubleshooting

### "Could not find a Chromium-based browser"

Run `python browser.py --list-browsers` to see what's detected. Install any Chromium-based browser, or set `chromium_path` in `config.json`, or use `--browser /path/to/executable`.

### Browser exited immediately

Delete `cdp-profile/` and try again -- a corrupt profile is the most common cause.

### CDP not responding

```bash
curl http://localhost:9222/json/version
```

Check that port 9222 isn't used by another process and your firewall allows localhost.

### npx not found

Install Node.js from [nodejs.org](https://nodejs.org/). npx is included with Node.js.

If you use **nvm**, **fnm**, or **volta**: `browse.sh` sources them automatically. If it still can't find npx, make sure your default node version is set (e.g. `nvm alias default node`).

### Playwright MCP tools not appearing (Claude falls back to raw commands)

This usually means npx couldn't be found when Claude Code spawned the MCP server. Check:
1. Run `/mcp` in Claude Code -- is `playwright` listed? If not, the MCP server failed to start.
2. Run `python browser.py --verbose` -- it resolves the full path to npx and writes it into `.claude/mcp.json`.
3. Check `.claude/mcp.json` -- the `command` field should be a full path (e.g. `/Users/you/.nvm/versions/node/v20/bin/npx`), not just `npx`.
4. Restart the session via `browse.cmd` / `browse.sh` to pick up the fixed config.

### Claude doesn't use the browser

Use `browse.cmd` / `browse.sh` instead of running `claude` directly. The launch scripts pass `--mcp-config` to ensure the Playwright MCP server is loaded.

### Browser was closed during a session

If Claude detects the connection is lost, it will ask you before restarting. You can also tell it directly: *"the browser was closed, please restart it."*
