# 🔮 ERI Tarot (`eri-tarot`)

> **Requires a self-hosted Tarot server.** This preset only drives a Tarot install you already
> run (FastAPI + Postgres + web app, with its own MCP server `tarot-mcp`). Without it the agent
> has no tools.

The person dictates or photographs the cards they drew; ERI Tarot fills in the spread in Tarot,
lets Tarot run its own multi-phase analysis, returns that analysis **verbatim** with the link to
the reading, then offers to add it to a *percorso* (Tarot topic). It never draws, invents or
interprets cards itself.

- **Languages:** English (`agent.json`) and Italian (`i18n/it.json`); the installer picks yours.
- **Needs:**
  - tool server template `eri-tarot` (slug `tarot`, MCP), registered by **you** in
    Studio → Sorgenti di strumenti → ERI Tarot with **your** base URL and token. The hub ships
    no host, URL or token;
  - ERI built-in tool `ask_user`.
- **Tools:** patterns only (`mcp__tarot__list_*`, `mcp__tarot__create_reading*`, …), so the
  preset survives an install made before the server is registered. Nothing destructive
  (`delete_*`, sessions, daily draws) is reachable. Writes (create a reading, add it to a
  percorso) go through ERI's approval.
- **Multi-user:** Tarot maps each Second Brain person to their own Tarot profile (the server
  operator's user map); see Second Brain SPEC §43.3.
- **Source:** Second Brain packaged preset `brain-assist/presets/eri-tarot.json` (MIT): Italian text unchanged, English translated. Tarot stores card names in Italian; the English variant passes those to the tools.
