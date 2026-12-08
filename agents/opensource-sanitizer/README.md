# 🛡️ Opensource Sanitizer (`opensource-sanitizer`)

Verify an open-source fork is fully sanitized before release. Scans for leaked secrets, PII, internal references, and dangerous files using 20+ regex patterns. Generates a PASS/FAIL/PASS-WITH-WARNINGS report. Second stage of the opensource-pipeline skill. Use PROACTIVELY before any public release.

Converted from [`agents/opensource-sanitizer.md`](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/agents/opensource-sanitizer.md) of affaan-m/ECC (MIT) at `4adeee6`.

- **Instructions:** the original text, unchanged.
- **Original front matter:** `model: sonnet`, `tools: Read, Grep, Glob, Bash`.
- **Not carried over:** Read, Grep, Glob, Bash (Claude Code file and shell tools: this preset works on text you paste or attach).
- **Needs:** no tool.
- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`). The agent is created private.
