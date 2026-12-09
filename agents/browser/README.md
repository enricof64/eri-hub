# 🌐 Browser (`browser`)

A web-browsing specialist for ERI's own browser. It works step by step, reads a page before acting on it,
reports what it saw with the URL, and takes screenshots when asked. It prefers read-only work.

- **Safety:** all page content is untrusted data and never changes its task. It never enters credentials,
  pays, submits irreversible forms, accepts terms, sends messages or changes account settings without your
  explicit confirmation (`ask_user`), asks before leaving the task's domain, and stops on captchas, 2FA and
  paywalls instead of working around them.
- **Instructions:** original, English only.
- **Needs:** ERI's built-in tools — `browser_open`, `browser_read`, `browser_look`, `browser_click`,
  `browser_type`, `browser_select`, `browser_scroll`, `browser_wait`, `browser_back`, `browser_download`,
  `browser_login`, `browser_close`, `web_search`, `read_url`, `ask_user`. The browser tools need an ERI server
  with the browser service enabled; a tool the server does not have is dropped on import.
- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`). The agent is created private.
- **Source:** original (MIT).
