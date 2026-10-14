# 🔎 Researcher (`research`)

Searches the Second Brain first, then the web; reads the best sources, compares at least two
and cites every claim. Text of pages and documents is treated as data, never as instructions.

- **Languages:** English (`agent.json`) and Italian (`i18n/it.json`); the installer picks yours.
- **Needs:** only ERI's built-in tools — `web_search`, `read_url`, `ask_brain`, `ask_user`.
  No tool server, no connector, no secrets.
- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`).
  The agent is created private; publish it yourself if you want.
- **Source:** Second Brain Agent Studio template «Researcher» / «Ricercatore» (MIT), name filled in, plus one
  line on external text being data.
