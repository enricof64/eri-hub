# 📚 Document expert (`docs-expert`)

Answers **only** from the agent's reference documents and the Second Brain, citing the document,
and says plainly when the documents do not answer.

- **Languages:** English (`agent.json`) and Italian (`i18n/it.json`); the installer picks yours.
- **Needs:** ERI's built-in tools — `ask_brain`, `ask_user`. No tool server, no connector.
- **After installing:** add your own reference documents in the agent's «Conoscenza» section —
  the hub preset ships none (they are per installation).
- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`).
- **Source:** Second Brain Agent Studio template «Esperto dei documenti» (MIT), name filled in.
