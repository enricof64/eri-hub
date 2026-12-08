# ⚙️ Agent Evaluator (`agent-evaluator`)

Evaluates agent output against 5-axis quality rubric (accuracy, completeness, clarity, actionability, conciseness). Use after any non-trivial task when the user wants a quality assessment, or when the agent-self-evaluation skill is active. Produces structured scorecard with evidence and improvement suggestions.

Converted from [`agents/agent-evaluator.md`](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/agents/agent-evaluator.md) of affaan-m/ECC (MIT) at `4adeee6`.

- **Instructions:** the original text, unchanged.
- **Original front matter:** `model: sonnet`, `tools: Read, Grep, Glob, Bash`.
- **Not carried over:** Read, Grep, Glob, Bash (Claude Code file and shell tools: this preset works on text you paste or attach).
- **Needs:** no tool.
- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`). The agent is created private.
