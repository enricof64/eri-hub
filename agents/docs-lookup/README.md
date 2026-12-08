# 📚 Docs Lookup (`docs-lookup`)

When the user asks how to use a library, framework, or API or needs up-to-date code examples, use Context7 MCP to fetch current documentation and return answers with examples. Invoke for docs/API/setup questions.

Converted from [`agents/docs-lookup.md`](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/agents/docs-lookup.md) of affaan-m/ECC (MIT) at `4adeee6`.

- **Instructions:** the original text, unchanged.
- **Original front matter:** `model: haiku`, `tools: Read, Grep, mcp__context7__resolve-library-id, mcp__context7__query-docs`.
- **Not carried over:** Read, Grep (Claude Code file and shell tools: this preset works on text you paste or attach).
- **Needs:** no tool; MCP server(s): context7.
- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`). The agent is created private.
