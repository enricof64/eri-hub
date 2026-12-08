# 📐 Spec Miner (`spec-miner`)

Extracts behavioral specs from existing codebases for OpenSpec. Produces flat Requirement and Invariant blocks with structured metadata (entities, enforced, id, test anchors). Outputs openspec/specs/<capability>/spec.md. Fully self-bootstrapping — no dependency on codebase-onboarding. Use when onboarding a brownfield project to spec-driven development.

Converted from [`agents/spec-miner.md`](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/agents/spec-miner.md) of affaan-m/ECC (MIT) at `4adeee6`.

- **Instructions:** the original text, unchanged.
- **Original front matter:** `model: opus`, `tools: Read, Grep, Glob, Bash, Write`.
- **Not carried over:** Read, Grep, Glob, Bash, Write (Claude Code file and shell tools: this preset works on text you paste or attach).
- **Needs:** no tool.
- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`). The agent is created private.
