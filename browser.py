#!/usr/bin/env python3
"""Launch a Chromium-based browser with CDP and configure Playwright MCP."""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
CDP_PROFILE_DIR = SCRIPT_DIR / "cdp-profile"
CONFIG_PATH = SCRIPT_DIR / "config.json"

CHROMIUM_FLAGS = [
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
]

POLL_INTERVAL_S = 0.4
POLL_TIMEOUT_S = 20.0


# ---------------------------------------------------------------------------
# Browser registry -- preference order matters (open-source first)
# ---------------------------------------------------------------------------

class BrowserDef:
    """Definition of a supported browser with per-platform paths."""

    __slots__ = (
        "name", "display_name",
        "win_local", "win_progfiles", "win_registry_exe",
        "mac_app_name", "mac_exe_name", "mac_bundle_id",
        "linux_bins", "flatpak_id",
        "path_names",
    )

    def __init__(
        self,
        name: str,
        display_name: str,
        *,
        win_local: list[str] | None = None,
        win_progfiles: list[str] | None = None,
        win_registry_exe: str | None = None,
        mac_app_name: str | None = None,
        mac_exe_name: str | None = None,
        mac_bundle_id: str | None = None,
        linux_bins: list[str] | None = None,
        flatpak_id: str | None = None,
        path_names: list[str] | None = None,
    ):
        self.name = name
        self.display_name = display_name
        self.win_local = win_local or []
        self.win_progfiles = win_progfiles or []
        self.win_registry_exe = win_registry_exe
        self.mac_app_name = mac_app_name
        self.mac_exe_name = mac_exe_name
        self.mac_bundle_id = mac_bundle_id
        self.linux_bins = linux_bins or []
        self.flatpak_id = flatpak_id
        self.path_names = path_names or []


BROWSERS: list[BrowserDef] = [
    BrowserDef(
        "chromium", "Chromium",
        win_local=[r"Chromium\Application\chrome.exe"],
        win_progfiles=[r"Chromium\Application\chrome.exe"],
        win_registry_exe="chromium.exe",
        mac_app_name="Chromium", mac_exe_name="Chromium",
        mac_bundle_id="org.chromium.Chromium",
        linux_bins=[
            "/usr/bin/chromium", "/usr/bin/chromium-browser",
            "/snap/bin/chromium",
            "/usr/local/bin/chromium", "/usr/local/bin/chromium-browser",
        ],
        flatpak_id="org.chromium.Chromium",
        path_names=["chromium", "chromium-browser"],
    ),
    BrowserDef(
        "brave", "Brave",
        win_local=[r"BraveSoftware\Brave-Browser\Application\brave.exe"],
        win_progfiles=[r"BraveSoftware\Brave-Browser\Application\brave.exe"],
        win_registry_exe="brave.exe",
        mac_app_name="Brave Browser", mac_exe_name="Brave Browser",
        mac_bundle_id="com.brave.Browser",
        linux_bins=[
            "/usr/bin/brave-browser", "/usr/bin/brave-browser-stable",
            "/snap/bin/brave",
        ],
        flatpak_id="com.brave.Browser",
        path_names=["brave-browser", "brave-browser-stable"],
    ),
    BrowserDef(
        "vivaldi", "Vivaldi",
        win_local=[r"Vivaldi\Application\vivaldi.exe"],
        win_progfiles=[r"Vivaldi\Application\vivaldi.exe"],
        mac_app_name="Vivaldi", mac_exe_name="Vivaldi",
        mac_bundle_id="com.vivaldi.Vivaldi",
        linux_bins=["/usr/bin/vivaldi", "/usr/bin/vivaldi-stable"],
        flatpak_id="com.vivaldi.Vivaldi",
        path_names=["vivaldi", "vivaldi-stable"],
    ),
    BrowserDef(
        "chrome", "Google Chrome",
        win_local=[
            r"Google\Chrome\Application\chrome.exe",
            r"Google\Chrome SxS\Application\chrome.exe",
        ],
        win_progfiles=[r"Google\Chrome\Application\chrome.exe"],
        # No win_registry_exe -- chrome.exe collides with Chromium in App Paths
        mac_app_name="Google Chrome", mac_exe_name="Google Chrome",
        mac_bundle_id="com.google.Chrome",
        linux_bins=[
            "/usr/bin/google-chrome-stable", "/usr/bin/google-chrome",
            "/usr/bin/google-chrome-beta", "/usr/bin/google-chrome-unstable",
            "/usr/local/bin/google-chrome",
        ],
        flatpak_id="com.google.Chrome",
        path_names=["google-chrome", "google-chrome-stable"],
    ),
    BrowserDef(
        "edge", "Microsoft Edge",
        win_progfiles=[r"Microsoft\Edge\Application\msedge.exe"],
        win_registry_exe="msedge.exe",
        mac_app_name="Microsoft Edge", mac_exe_name="Microsoft Edge",
        mac_bundle_id="com.microsoft.edgemac",
        linux_bins=[
            "/usr/bin/microsoft-edge", "/usr/bin/microsoft-edge-stable",
        ],
        flatpak_id="com.microsoft.Edge",
        path_names=["microsoft-edge", "microsoft-edge-stable"],
    ),
    BrowserDef(
        "opera", "Opera",
        win_local=[r"Programs\Opera\opera.exe"],
        win_progfiles=[r"Opera\opera.exe"],
        mac_app_name="Opera", mac_exe_name="Opera",
        mac_bundle_id="com.operasoftware.Opera",
        linux_bins=["/usr/bin/opera", "/snap/bin/opera"],
        path_names=["opera"],
    ),
    BrowserDef(
        "iron", "SRWare Iron",
        win_local=[r"SRWare Iron\iron.exe"],
        win_progfiles=[r"SRWare Iron\iron.exe"],
        linux_bins=["/usr/bin/iron"],
        path_names=["iron"],
    ),
    BrowserDef(
        "thorium", "Thorium",
        win_local=[r"Thorium\Application\thorium.exe"],
        win_progfiles=[r"Thorium\Application\thorium.exe"],
        mac_app_name="Thorium", mac_exe_name="Thorium",
        linux_bins=["/usr/bin/thorium-browser", "/usr/bin/thorium"],
        path_names=["thorium-browser", "thorium"],
    ),
    BrowserDef(
        "arc", "Arc",
        win_local=[r"Arc\Application\arc.exe"],
        mac_app_name="Arc", mac_exe_name="Arc",
        mac_bundle_id="company.thebrowser.Browser",
        path_names=["arc"],
    ),
    BrowserDef(
        "yandex", "Yandex Browser",
        win_local=[r"Yandex\YandexBrowser\Application\browser.exe"],
        mac_app_name="Yandex", mac_exe_name="Yandex",
        mac_bundle_id="ru.yandex.desktop.yandex-browser",
        linux_bins=["/usr/bin/yandex-browser", "/usr/bin/yandex-browser-stable"],
        path_names=["yandex-browser", "yandex-browser-stable"],
    ),
]

BROWSER_NAMES = {b.name: b for b in BROWSERS}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run_quiet(args: list[str], timeout: float = 5.0) -> str | None:
    """Run a command and return stripped stdout, or None on failure."""
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=timeout,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return None


# ---------------------------------------------------------------------------
# Per-browser platform search
# ---------------------------------------------------------------------------

def _find_browser_windows(b: BrowserDef) -> str | None:
    """Search Windows-specific locations for a single browser definition."""
    local = os.environ.get("LOCALAPPDATA", "")
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")

    # User-local installs
    if local:
        for rel in b.win_local:
            candidate = os.path.join(local, rel)
            if os.path.isfile(candidate):
                return candidate

    # System installs
    for base in (pf, pf86):
        for rel in b.win_progfiles:
            candidate = os.path.join(base, rel)
            if os.path.isfile(candidate):
                return candidate

    # Windows registry App Paths
    if b.win_registry_exe:
        path = _win_registry_app_path(b.win_registry_exe)
        if path:
            return path

    return None


def _find_browser_macos(b: BrowserDef) -> str | None:
    """Search macOS-specific locations for a single browser definition."""
    if b.mac_app_name and b.mac_exe_name:
        home = Path.home()
        for base in ("/Applications", str(home / "Applications")):
            candidate = f"{base}/{b.mac_app_name}.app/Contents/MacOS/{b.mac_exe_name}"
            if os.path.isfile(candidate):
                return candidate

    # Spotlight search by bundle ID
    if b.mac_bundle_id:
        path = _mac_spotlight_find(b.mac_bundle_id)
        if path:
            return path

    return None


def _find_browser_linux(b: BrowserDef) -> str | None:
    """Search Linux-specific locations for a single browser definition."""
    # Static paths
    for candidate in b.linux_bins:
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate

    # Flatpak
    if b.flatpak_id:
        for flatpak_base in (Path.home() / ".local/share/flatpak/exports/bin",
                             Path("/var/lib/flatpak/exports/bin")):
            candidate = str(flatpak_base / b.flatpak_id)
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate

    return None


def _find_browser_path(b: BrowserDef) -> str | None:
    """Search PATH for a single browser definition."""
    for name in b.path_names:
        found = shutil.which(name)
        if found:
            return found
    return None


def find_single_browser(b: BrowserDef) -> str | None:
    """Find a specific browser across all platform-appropriate locations."""
    system = platform.system()
    if system == "Windows":
        result = _find_browser_windows(b)
        if result:
            return result
    elif system == "Darwin":
        result = _find_browser_macos(b)
        if result:
            return result
    else:
        result = _find_browser_linux(b)
        if result:
            return result
    return _find_browser_path(b)


# ---------------------------------------------------------------------------
# Platform-specific dynamic discovery (catches unlisted installs)
# ---------------------------------------------------------------------------

def _win_registry_app_path(exe_name: str) -> str | None:
    """Query Windows registry App Paths for a specific executable."""
    try:
        import winreg
    except ImportError:
        return None
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            key_path = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe_name}"
            with winreg.OpenKey(hive, key_path) as key:
                val, _ = winreg.QueryValueEx(key, None)
                if val and os.path.isfile(val):
                    return val
        except OSError:
            continue
    return None


def _win_registry_uninstall_scan() -> list[str]:
    """Scan Windows Uninstall registry keys for browser executables."""
    try:
        import winreg
    except ImportError:
        return []

    found: list[str] = []
    uninstall_roots = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    browser_keywords = tuple(b.name for b in BROWSERS)
    exe_names = ("chrome.exe", "msedge.exe", "brave.exe", "chromium.exe",
                 "iron.exe", "vivaldi.exe", "opera.exe")

    for hive, root_path in uninstall_roots:
        try:
            with winreg.OpenKey(hive, root_path) as root_key:
                i = 0
                while True:
                    try:
                        subkey_name = winreg.EnumKey(root_key, i)
                        i += 1
                    except OSError:
                        break
                    lower = subkey_name.lower()
                    if not any(kw in lower for kw in browser_keywords):
                        continue
                    try:
                        with winreg.OpenKey(root_key, subkey_name) as subkey:
                            install_loc, _ = winreg.QueryValueEx(subkey, "InstallLocation")
                            if not install_loc:
                                continue
                            for exe in exe_names:
                                for path in (os.path.join(install_loc, exe),
                                             os.path.join(install_loc, "Application", exe)):
                                    if os.path.isfile(path):
                                        found.append(path)
                    except OSError:
                        continue
        except OSError:
            continue

    # Deduplicate
    seen: set[str] = set()
    deduped: list[str] = []
    for p in found:
        norm = os.path.normcase(os.path.normpath(p))
        if norm not in seen:
            seen.add(norm)
            deduped.append(p)
    return deduped


def _mac_spotlight_find(bundle_id: str) -> str | None:
    """Use macOS Spotlight to locate a browser by bundle identifier."""
    output = _run_quiet(["mdfind", f"kMDItemCFBundleIdentifier == '{bundle_id}'"])
    if not output:
        return None
    for app_path in output.splitlines():
        app_path = app_path.strip()
        if not app_path.endswith(".app"):
            continue
        exe_dir = os.path.join(app_path, "Contents", "MacOS")
        if not os.path.isdir(exe_dir):
            continue
        try:
            for entry in os.listdir(exe_dir):
                full = os.path.join(exe_dir, entry)
                if os.path.isfile(full) and os.access(full, os.X_OK):
                    return full
        except OSError:
            continue
    return None


CHROMIUM_IDENTIFIERS = ("chrom", "brave", "edge", "vivaldi", "opera", "iron")


def _linux_discover_default_browser() -> str | None:
    """Check if the Linux default browser is Chromium-based."""
    output = _run_quiet(["xdg-settings", "get", "default-web-browser"])
    if not output:
        return None
    browser_name = output.strip()
    if browser_name.endswith(".desktop"):
        browser_name = browser_name[:-len(".desktop")]
    lower = browser_name.lower()
    if not any(ident in lower for ident in CHROMIUM_IDENTIFIERS):
        return None
    return shutil.which(browser_name)


def _linux_alternatives() -> list[str]:
    """Check /etc/alternatives for Chromium-based browsers."""
    found: list[str] = []
    for alt in ("/etc/alternatives/chromium", "/etc/alternatives/google-chrome",
                "/etc/alternatives/x-www-browser", "/etc/alternatives/gnome-www-browser"):
        if os.path.isfile(alt) and os.access(alt, os.X_OK):
            real = os.path.realpath(alt)
            lower = os.path.basename(real).lower()
            if os.path.isfile(real) and any(i in lower for i in CHROMIUM_IDENTIFIERS):
                found.append(real)
    return found


# ---------------------------------------------------------------------------
# Main find function
# ---------------------------------------------------------------------------

def find_browser(name: str | None = None) -> tuple[str | None, str | None]:
    """Find a browser executable. Returns (path, display_name) or (None, None).

    If name is given, search only for that browser (by name or as a raw path).
    Otherwise, search config.json then all browsers in preference order.
    """
    # Explicit name: treat as known browser name or raw path
    if name:
        if os.path.isfile(name):
            return name, os.path.basename(name)
        if name in BROWSER_NAMES:
            b = BROWSER_NAMES[name]
            path = find_single_browser(b)
            if path:
                return path, b.display_name
            return None, b.display_name
        # Try as a PATH command
        found = shutil.which(name)
        if found:
            return found, name
        return None, name

    # config.json override
    override = _load_config_chromium_path()
    if override:
        return override, os.path.basename(override)

    # Search all browsers in preference order
    for b in BROWSERS:
        path = find_single_browser(b)
        if path:
            return path, b.display_name

    # Platform-specific dynamic fallbacks
    system = platform.system()
    if system == "Windows":
        for path in _win_registry_uninstall_scan():
            return path, os.path.basename(path)
    elif system == "Darwin":
        pass  # Spotlight already checked per-browser above
    else:
        default = _linux_discover_default_browser()
        if default:
            return default, os.path.basename(default)
        for alt in _linux_alternatives():
            return alt, os.path.basename(alt)

    return None, None


def load_config() -> dict:
    """Load config.json and return the parsed dict (empty dict if missing)."""
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError) as exc:
        print(f"Warning: failed to read {CONFIG_PATH}: {exc}")
        return {}


def _load_config_chromium_path() -> str | None:
    """Read chromium_path from config.json."""
    config = load_config()
    chromium_path = config.get("chromium_path")
    if chromium_path and os.path.isfile(chromium_path):
        return chromium_path
    if chromium_path:
        print(f"Warning: configured chromium_path does not exist: {chromium_path}")
    return None


# ---------------------------------------------------------------------------
# CDP probe / launch / wait
# ---------------------------------------------------------------------------

def probe_cdp(port: int) -> bool:
    """Check whether CDP is already listening on the given port."""
    try:
        req = urllib.request.Request(f"http://localhost:{port}/json/version", method="GET")
        with urllib.request.urlopen(req, timeout=2) as resp:
            if resp.status != 200:
                return False
            data = json.loads(resp.read())
            return "webSocketDebuggerUrl" in data
    except (urllib.error.URLError, OSError, json.JSONDecodeError, KeyError, ValueError):
        return False


def launch_browser(exe: str, port: int, headless: bool,
                   url: str | None = None) -> subprocess.Popen[bytes]:
    """Start a Chromium-based browser detached from the current terminal."""
    args = [
        exe,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={CDP_PROFILE_DIR}",
        *CHROMIUM_FLAGS,
    ]
    if headless:
        args.append("--headless=new")
    if url:
        args.append(url)

    kwargs: dict = {
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if platform.system() == "Windows":
        DETACHED_PROCESS = 0x00000008
        CREATE_NEW_PROCESS_GROUP = 0x00000200
        kwargs["creationflags"] = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True

    return subprocess.Popen(args, **kwargs)


def wait_for_cdp(port: int, proc: subprocess.Popen[bytes] | None = None) -> bool:
    """Poll CDP endpoint until it responds or timeout is reached."""
    deadline = time.monotonic() + POLL_TIMEOUT_S
    while time.monotonic() < deadline:
        if probe_cdp(port):
            return True
        if proc is not None and proc.poll() is not None:
            print(f"Error: Browser process exited immediately (code {proc.returncode}).",
                  file=sys.stderr)
            return False
        time.sleep(POLL_INTERVAL_S)
    return False


def _write_mcp_config(port: int) -> None:
    """Write .claude/mcp.json with the correct CDP port and resolved npx path."""
    mcp_dir = SCRIPT_DIR / ".claude"
    mcp_dir.mkdir(exist_ok=True)
    mcp_path = mcp_dir / "mcp.json"

    # Resolve full path to npx so MCP subprocess can find it
    # even when node is installed via nvm/fnm/volta (not in default PATH)
    npx_cmd = shutil.which("npx") or "npx"

    config = {
        "mcpServers": {
            "playwright": {
                "command": npx_cmd,
                "args": [
                    "-y", "@playwright/mcp@latest",
                    "--cdp-endpoint", f"http://localhost:{port}",
                    "--codegen", "none",
                    "--snapshot-mode", "none",
                ],
            }
        }
    }
    with open(mcp_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
        f.write("\n")


def list_browsers() -> None:
    """Print all supported browsers and whether they are found."""
    print("Supported browsers (in preference order):\n")
    for b in BROWSERS:
        path = find_single_browser(b)
        if path:
            print(f"  {b.display_name:<20} {path}")
        else:
            print(f"  {b.display_name:<20} (not found)")
    print()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _resolve_port(cli_port: int) -> int:
    """Determine the port: CLI flag wins, then config.json, then default 9222."""
    if cli_port != 9222:
        return cli_port
    config = load_config()
    cfg_port = config.get("port")
    if cfg_port is not None:
        try:
            cfg_port = int(cfg_port)
            if 1 <= cfg_port <= 65535:
                return cfg_port
            print(f"Warning: port {cfg_port} in config.json is out of range, using 9222.",
                  file=sys.stderr)
        except (ValueError, TypeError):
            print(f"Warning: invalid port in config.json: {cfg_port!r}, using 9222.",
                  file=sys.stderr)
    return 9222


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Launch a Chromium-based browser with CDP for Playwright MCP",
    )
    parser.add_argument(
        "--port", type=int, default=9222,
        help="CDP remote debugging port (default: 9222, or set in config.json)",
    )
    parser.add_argument(
        "--headless", action="store_true",
        help="run browser in headless mode",
    )
    parser.add_argument(
        "--url", type=str, default=None,
        help="URL to open on launch",
    )
    parser.add_argument(
        "--browser", type=str, default=None,
        metavar="NAME",
        help="browser to use: " + ", ".join(b.name for b in BROWSERS)
             + ", or a full path to an executable",
    )
    parser.add_argument(
        "--list-browsers", action="store_true",
        help="list detected browsers and exit",
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="show detailed detection and launch steps",
    )
    args = parser.parse_args()

    if args.list_browsers:
        list_browsers()
        return

    port = _resolve_port(args.port)

    if not 1 <= port <= 65535:
        print(f"Error: Port must be between 1 and 65535, got {port}.", file=sys.stderr)
        sys.exit(1)

    if args.verbose:
        print(f"Port: {port}")
        print(f"Profile: {CDP_PROFILE_DIR}")
        print(f"Config: {CONFIG_PATH} ({'found' if CONFIG_PATH.is_file() else 'not found'})")
        print()

    # Reuse existing browser if CDP is already responding
    if probe_cdp(port):
        print(f"Browser already running on port {port} -- reusing.")
        _write_mcp_config(port)
        return

    # Locate browser
    if args.verbose:
        print("Searching for browsers...")
        for b in BROWSERS:
            path = find_single_browser(b)
            status = path if path else "not found"
            print(f"  {b.display_name}: {status}")
        print()

    exe, display = find_browser(args.browser)
    if not exe:
        if args.browser:
            print(f"Error: Could not find browser '{args.browser}'.", file=sys.stderr)
        else:
            print("Error: Could not find a Chromium-based browser.", file=sys.stderr)
        print(file=sys.stderr)
        print("Options:", file=sys.stderr)
        print("  --browser NAME     Select a specific browser by name", file=sys.stderr)
        print("  --browser /path    Use a browser at a specific path", file=sys.stderr)
        print("  --list-browsers    Show all detected browsers", file=sys.stderr)
        print("  config.json        Set chromium_path (copy config.example.json)", file=sys.stderr)
        sys.exit(1)

    print(f"Using {display}: {exe}")
    print(f"Launching with CDP on port {port}...")

    if args.verbose:
        print(f"Flags: {' '.join(CHROMIUM_FLAGS)}")
        if args.headless:
            print("Mode: headless")
        if args.url:
            print(f"Opening: {args.url}")

    # Launch
    try:
        proc = launch_browser(exe, port, args.headless, args.url)
    except OSError as exc:
        print(f"Error: Failed to launch browser: {exc}", file=sys.stderr)
        sys.exit(1)

    # Wait for CDP
    if not wait_for_cdp(port, proc):
        if proc.poll() is not None:
            print(f"  The browser exited with code {proc.returncode}.", file=sys.stderr)
            print(f"  Try deleting the cdp-profile/ directory and running again.", file=sys.stderr)
        else:
            print(file=sys.stderr)
            print(f"Error: CDP did not respond within {POLL_TIMEOUT_S:.0f} seconds.", file=sys.stderr)
            print(f"Verify manually:", file=sys.stderr)
            print(f"  curl http://localhost:{port}/json/version", file=sys.stderr)
            print(file=sys.stderr)
            print("Possible causes:", file=sys.stderr)
            print(f"  - Port {port} is already in use", file=sys.stderr)
            print(f"  - Browser failed to start (check for error dialogs)", file=sys.stderr)
            print(f"  - Firewall blocking localhost connections", file=sys.stderr)
        sys.exit(1)

    # Warn about npx
    if not shutil.which("npx"):
        print()
        print("Warning: npx not found in PATH.")
        print("  Playwright MCP requires Node.js with npx.")
        print("  Install from: https://nodejs.org/")

    # Write .claude/mcp.json with the resolved port so it always matches
    _write_mcp_config(port)

    print(f"Ready -- CDP listening on http://localhost:{port}")


if __name__ == "__main__":
    main()
