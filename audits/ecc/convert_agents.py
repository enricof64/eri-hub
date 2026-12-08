#!/usr/bin/env python3
"""Convert the audited ECC agents (Claude Code subagent .md files) into hub agent presets.

    python3 audits/ecc/convert_agents.py <ECC clone> --commit <sha>

Mapping rule (also written into every agent's README.md and NOTICE):
  - instructions   = the .md body, byte for byte after the front matter (nothing added, nothing removed)
  - name           = the front-matter `name`, title-cased (acronyms fixed)
  - description    = the front-matter `description`; over 300 characters it is cut at a word with an ellipsis here
                     and kept in full in README.md
  - tools          = `WebSearch` -> web_search, `WebFetch` -> read_url, `mcp__<server>__<tool>` kept as is (tool server
                     required, declared in meta.json). The file/shell tools of Claude Code (Read, Grep, Glob, Bash,
                     Write, Edit) have no counterpart in a Second Brain agent preset and are NOT carried over: the
                     agent works on text you paste or attach. They stay listed in README.md.
  - model          = null (the front-matter model, e.g. sonnet, is Claude-specific; kept in README.md)
  - emoji, colour, starters = hub additions chosen per category (not upstream text)
Only agents whose verdict in audits/ecc/verdicts.json is not blocked/review are converted.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent

ACR = {"cpp": "C++", "csharp": "C#", "fsharp": "F#", "e2e": "E2E", "pr": "PR", "gan": "GAN", "rag": "RAG", "mle": "MLE",
       "seo": "SEO", "a11y": "A11y", "tdd": "TDD", "php": "PHP", "gdscript": "GDScript", "pytorch": "PyTorch",
       "typescript": "TypeScript", "fastapi": "FastAPI", "harmonyos": "HarmonyOS", "ui": "UI", "api": "API", "mle": "MLE"}
LANGS = ["python", "kotlin", "swift", "typescript", "react", "vue", "go", "rust", "java", "cpp", "csharp", "fsharp", "dart",
         "flutter", "django", "fastapi", "php", "ruby", "gdscript", "pytorch", "harmonyos", "bengali"]
# (regex on id, category, emoji, colour, starters)
CATS = [
    (r"reviewer$", "review", "🔍", "#2563eb", ["Review this code:", "Review this diff:"]),
    (r"build-resolver|app-resolver", "build", "🛠️", "#b45309", ["Fix this build error:"]),
    (r"^gan-", "gan", "🎭", "#7c3aed", ["Plan this product:"]),
    (r"architect|^planner$|code-explorer|spec-miner|code-architect", "design", "📐", "#0f766e", ["Plan this feature:", "Map how this works:"]),
    (r"tdd|e2e|pr-test", "test", "🧪", "#15803d", ["Write the tests for this:"]),
    (r"security|silent-failure|opensource-sanitizer", "safety", "🛡️", "#b91c1c", ["Audit this for problems:"]),
    (r"opensource", "oss", "📦", "#475569", ["Prepare this project for open source:"]),
    (r"network|homelab", "network", "🌐", "#0369a1", ["Design or diagnose this network:"]),
    (r"seo|marketing", "marketing", "📣", "#c2410c", ["Help me with this campaign:"]),
    (r"doc|comment|conversation|docs-lookup", "docs", "📚", "#4338ca", ["Update the documentation for this:"]),
    (r"loop|harness|evaluator|performance|refactor|simplifier|chief-of-staff", "ops", "⚙️", "#52525b", ["Take this task:"]),
]


def title(stem: str) -> str:
    return " ".join(ACR.get(w, w.capitalize()) for w in stem.split("-"))[:80]


def cat(stem: str):
    for rx, c, e, col, st in CATS:
        if re.search(rx, stem):
            return c, e, col, st
    return "general", "🤖", "#334155", ["Help me with this:"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clone")
    ap.add_argument("--commit", required=True)
    a = ap.parse_args()
    clone = Path(a.clone)
    ecc_lic = (clone / "LICENSE").read_text(encoding="utf-8").strip()
    verdicts = {r["item"]: r["verdict"] for r in json.loads((HERE / "verdicts.json").read_text())["results"]["agents"]}
    n = 0
    for f in sorted((clone / "agents").glob("*.md")):
        stem = f.stem
        if verdicts.get(stem) in (None, "blocked", "review"):
            print("skipped", stem, verdicts.get(stem))
            continue
        raw = f.read_text(encoding="utf-8")
        m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n(.*)\Z", raw, re.S)
        if not m or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", stem):
            print("cannot convert", stem)
            continue
        fm, body = m.group(1), m.group(2).lstrip("\n")
        desc = re.search(r"^description:\s*(.+)$", fm, re.M).group(1).strip().strip("\"'")
        tools_src = [t.strip() for t in re.search(r"^tools:\s*(.+)$", fm, re.M).group(1).split(",")]
        model_src = (re.search(r"^model:\s*(\S+)", fm, re.M) or [None, "-"])[1]
        tools, dropped, servers = [], [], {}
        for t in tools_src:
            if t == "WebSearch":
                tools.append("web_search")
            elif t == "WebFetch":
                tools.append("read_url")
            elif re.fullmatch(r"mcp__[a-z0-9][a-z0-9-]{0,23}__[A-Za-z0-9_*?-]+", t):
                tools.append(t)
                servers[t.split("__")[1]] = True
            else:
                dropped.append(t)
        tools = list(dict.fromkeys(tools))
        c, emoji, colour, starters = cat(stem)
        short = desc if len(desc) <= 300 else desc[:297].rsplit(" ", 1)[0] + "…"
        preset = {"name": title(stem), "emoji": emoji, "color": colour, "description": short, "visibility": "private",
                  "model": None, "tools": tools, "starters": starters, "instructions": body}
        d = ROOT / "agents" / stem
        (d).mkdir(parents=True, exist_ok=True)
        (d / "agent.json").write_text(json.dumps(preset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tags = ["collection:ecc", c] + [w for w in stem.split("-") if w in LANGS]
        meta = {"id": stem, "name": preset["name"], "description": short, "languages": ["en"], "multilingual": False,
                "version": a.commit[:7], "licence": "MIT",
                "source": {"kind": "adapted", "upstream": f"https://github.com/affaan-m/ECC/blob/{a.commit}/agents/{stem}.md",
                           "upstream_licence": "MIT", "upstream_ref": a.commit,
                           "changes": ("Converted from a Claude Code subagent file to a Second Brain agent preset: instructions are the "
                                       "original body unchanged; name, emoji, colour and starters are hub additions; Claude Code file and "
                                       "shell tools are not carried over; WebSearch/WebFetch map to web_search/read_url.")},
                "authors": ["ECC contributors (affaan-m/ECC)"], "tags": list(dict.fromkeys(tags))[:10], "sha256": "0" * 64,
                "requires": {"eri_tools": sorted(t for t in tools if not t.startswith("mcp__")),
                             "tool_servers": [{"slug": s, "protocol": "mcp", "self_hosted": False,
                                               "note": "The original agent lists tools of this MCP server; register the server in Studio with your own base URL and token."}
                                              for s in servers],
                             "connectors": [], "device": False}}
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        readme = (f"# {emoji} {preset['name']} (`{stem}`)\n\n{desc}\n\n"
                  f"Converted from [`agents/{stem}.md`](https://github.com/affaan-m/ECC/blob/{a.commit}/agents/{stem}.md) "
                  f"of affaan-m/ECC (MIT) at `{a.commit[:7]}`.\n\n"
                  "- **Instructions:** the original text, unchanged.\n"
                  f"- **Original front matter:** `model: {model_src}`, `tools: {', '.join(tools_src)}`.\n"
                  f"- **Not carried over:** {', '.join(dropped) if dropped else 'nothing'}"
                  + (" (Claude Code file and shell tools: this preset works on text you paste or attach).\n" if dropped else ".\n")
                  + "- **Needs:** " + ("ERI built-in tools " + ", ".join(f"`{t}`" for t in meta["requires"]["eri_tools"]) if meta["requires"]["eri_tools"] else "no tool")
                  + (f"; MCP server(s): {', '.join(servers)}" if servers else "") + ".\n"
                  "- **Install:** Studio → Modelli e preset → import `agent.json` (or `POST /v1/agents/import`). The agent is created private.\n")
        (d / "README.md").write_text(readme, encoding="utf-8")
        (d / "NOTICE").write_text(
            f'"{stem}" (agents/{stem}/) is an adaptation of agents/{stem}.md from affaan-m/ECC '
            f"(https://github.com/affaan-m/ECC), commit {a.commit}. Copyright (c) 2026 Affaan Mustafa.\n"
            "The instructions are the original body unchanged; the preset fields around them (name, emoji, colour, "
            "starters) are the hub's own. The original is distributed under this licence:\n\n" + ecc_lic + "\n", encoding="utf-8")
        n += 1
    print(f"{n} agents converted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
