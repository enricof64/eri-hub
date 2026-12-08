# ⚙️ Chief Of Staff (`chief-of-staff`)

Personal communication chief of staff that triages email, Slack, LINE, and Messenger. Classifies messages into 4 tiers (skip/info_only/meeting_info/action_required), generates draft replies, and enforces post-send follow-through via hooks. Use when managing multi-channel communication workflows.

Converted from [`agents/chief-of-staff.md`](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/agents/chief-of-staff.md) of affaan-m/ECC (MIT) at `4adeee6`.

- **Instructions:** the original text, unchanged.
- **Original front matter:** `model: sonnet`, `tools: Read, Grep, Glob, Bash, Edit, Write`.
- **Not carried over:** Read, Grep, Glob, Bash, Edit, Write (Claude Code file and shell tools: this preset works on text you paste or attach).
- **Needs:** no tool.
- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`). The agent is created private.
