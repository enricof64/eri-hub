# 🔍 RAG Pipeline Reviewer (`rag-pipeline-reviewer`)

Reviews RAG (Retrieval-Augmented Generation) pipelines for retrieval quality, chunking strategy, embedding choices, and evaluation coverage. Invoke when the user builds, modifies, or debugs a RAG system, vector store integration, or asks about retrieval accuracy.

Converted from [`agents/rag-pipeline-reviewer.md`](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/agents/rag-pipeline-reviewer.md) of affaan-m/ECC (MIT) at `4adeee6`.

- **Instructions:** the original text, unchanged.
- **Original front matter:** `model: sonnet`, `tools: Read, Grep, Glob, Bash`.
- **Not carried over:** Read, Grep, Glob, Bash (Claude Code file and shell tools: this preset works on text you paste or attach).
- **Needs:** no tool.
- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`). The agent is created private.
