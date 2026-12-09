# 🧭 Graph Architect (`graph-architect`)

An architect that **queries the code graph first** (`list_repos`, `get_graph_report`, `query_graph`, `explain_node`, `path_between`, `affected_by`) and says plainly
when a repository has no graph, asking the person what to do. It cannot build a graph: the host does it nightly (`update-graphs.sh`).

- **Needs:** the ERI coding MCP server registered as `eri-coding`.
- **Instructions:** original, English with an Italian variant. Read only.
