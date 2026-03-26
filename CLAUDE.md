# CLAUDE.md

A shared browser window is available in this session via Playwright MCP.
You have full browser control: navigate, click, fill forms, read content,
take screenshots. Use it whenever the user asks you to do anything involving
a web page or web search.

## On session start

When you first see the user's prompt, greet them briefly and confirm that
the shared browser is connected. For example:

"Browser connected -- ready to browse. What would you like me to do?"

Keep it short. Do not explain the architecture or how MCP works.

## Using the browser

- The Playwright MCP server is pre-configured and connects automatically on
  first browser tool use. No setup needed.
- The browser window is visible to the user. They see everything you do in
  real time.
- You and the user share the same window. While you are working, the user
  will not interact with the browser. When you return to the prompt, they may.
- If a browser action fails (element not found, page changed), take a fresh
  snapshot before retrying -- the user may have navigated elsewhere.

## IMPORTANT: Snapshot workflow

Automatic page snapshots are DISABLED to save context. After navigating to a
page, you will only see the URL and title -- not the page content. You MUST
take an explicit snapshot before interacting with elements:

1. **Navigate** to the page (response is small -- just URL and title).
2. **Take a snapshot** using `browser_snapshot` to see the page structure
   and get element refs. Use the `selector` parameter to read only the part
   you need (e.g. `selector: "form"`, `selector: "table"`, `selector: "main"`).
   Use `depth` to limit tree depth for a high-level overview.
3. **Interact** using the element refs from the snapshot (click, fill, etc.).
4. **After actions that change the page** (form submit, navigation, click that
   loads content), take another targeted snapshot to see the new state.

This keeps responses small and avoids flooding the context with 10k+ tokens
of page structure on every single action.

## Cookie banners

The browser uses a separate profile (`cdp-profile/`). Sites see it as a first
visit and may show cookie consent banners. Handle them as follows:

- If a cookie banner is blocking interaction, dismiss it quickly by clicking
  "Reject all", "Necessary only", or the most privacy-preserving option.
- Do not accept all/marketing/tracking cookies unless the user specifically
  asks you to.
- Do not mention the cookie banner to the user unless it cannot be dismissed
  or requires a decision (e.g. a paywall disguised as consent).
- Cookie choices persist in the profile -- the banner will not appear again
  on the same site in future sessions.

## If the browser connection is lost

If a Playwright action fails with a connection error, the browser was likely
closed. Do NOT restart it automatically. Instead:

1. Tell the user the browser connection was lost.
2. Ask if they want you to restart it.
3. Only if the user confirms, run: `python browser.py`

This command is safe and idempotent -- it checks if CDP is already responding
and skips the launch if so. After restarting, retry your browser action.

## Opening new pages

You do not need to restart the browser to visit new URLs. Navigate to a new
URL in the current tab using Playwright MCP. Ask the user before opening
additional tabs.

## Things to avoid

- Never launch or close the browser without the user's explicit consent.
- Do not modify `.claude/mcp.json` or `browser.py` during a session.
- Do not open new browser windows or tabs without asking first.
