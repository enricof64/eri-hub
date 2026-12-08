# 🎭 GAN Evaluator (`gan-evaluator`)

GAN Harness — Evaluator agent. Tests the live running application via Playwright, scores against rubric, and provides actionable feedback to the Generator.

Converted from [`agents/gan-evaluator.md`](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/agents/gan-evaluator.md) of affaan-m/ECC (MIT) at `4adeee6`.

- **Instructions:** the original text, unchanged.
- **Original front matter:** `model: sonnet`, `tools: Read, Write, Bash, Grep, Glob, mcp__playwright__browser_navigate, mcp__playwright__browser_click, mcp__playwright__browser_take_screenshot, mcp__playwright__browser_snapshot, mcp__playwright__browser_type, mcp__playwright__browser_fill_form, mcp__playwright__browser_resize, mcp__playwright__browser_press_key`.
- **Not carried over:** Read, Write, Bash, Grep, Glob (Claude Code file and shell tools: this preset works on text you paste or attach).
- **Needs:** no tool; MCP server(s): playwright.
- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`). The agent is created private.
