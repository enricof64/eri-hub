#!/usr/bin/env python3
"""Build the hub's generated files from the items' own files.

    python3 tools/build_index.py            # rewrite: meta computed fields, index.json, NOTICE, README catalog
    python3 tools/build_index.py --check    # CI: fail if anything would change

Computed, never hand-edited:
- skills/<id>/meta.json: `chars`, `tokens`, `sha256` (of the SKILL.md body);
- agents/<id>/meta.json: `sha256` (of the agent.json bytes);
- index.json (format "second-brain-hub/index", version 1), with one
  `variants` entry per language (path, sha256, name, description). A collection listed in SPLIT_COLLECTIONS
  has its own index file (index-<name>.json, the same format); index.json then carries a `more` list pointing
  at it. A reader that does not know `more` sees exactly the items index.json lists (nothing breaks), one
  that does merges the parts. Each file stays under the validator's size cap;
- NOTICE (the hub's notice + every item's NOTICE, in index order);
- the catalog block of README.md (between the `catalog:begin` / `catalog:end`
  markers): counts, collections, every skill and agent preset. Edit the text
  around the markers by hand, never inside them.

The body hash is the one Second Brain computes (brain-assist
assist/skills/__init__.py `parse_skill_md` + `sha256`): the SKILL.md with
CRLF -> LF, the front matter removed, surrounding whitespace stripped,
sha256 of the UTF-8 bytes. Token estimate: ceil(chars / 4), as ERI does.

Standard library only. Output is deterministic (no timestamps), so the
committed files can be compared byte for byte.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
REPO = "enricof64/eri-hub"
# Collections that get their own index file (tag -> file at the repository root). index.json lists them
# under `more`. Add a collection here when index.json would outgrow the size cap (tools/validate.py).
SPLIT_COLLECTIONS = {"collection:ecc-commands": "index-ecc-commands.json"}
COMMAND_TAG = "command"          # an imported slash command (a skill whose id starts with cmd-)
NEEDS_TEXT = {"needs:ecc-runtime": "ECC plugin or CLI", "needs:ccg-workflow": "ccg-workflow runtime",
              "needs:claude-code": "Claude Code paths or tools", "needs:git": "git or gh",
              "needs:shell": "shell tools", "needs:mcp": "an MCP server"}
_FM = re.compile(r"\A\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        v = v[1:-1]
    return v


def parse_skill_md(text: str) -> Tuple[Dict[str, str], str]:
    """(front matter as flat strings, body) — the same subset ERI reads."""
    text = (text or "").replace("\r\n", "\n")
    m = _FM.match(text)
    if not m:
        return {}, text.strip()
    meta: Dict[str, str] = {}
    for line in m.group(1).split("\n"):
        if not line or line[0] in " \t#-" or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip().lower()
        if re.fullmatch(r"[a-z0-9_-]+", k) and k not in meta:
            meta[k] = _unquote(v)
    return meta, text[m.end():].strip()


def front_matter(text: str) -> Tuple[Dict[str, str], str]:
    """Like parse_skill_md, but also reads YAML block scalars (`key: >` /
    `key: |` followed by indented lines), plain scalars folded over indented
    continuation lines, and quoted strings, as upstream
    skills use them. Used for verbatim third-party skills' name/description."""
    text = (text or "").replace("\r\n", "\n")
    m = _FM.match(text)
    if not m:
        return {}, text.strip()
    meta: Dict[str, str] = {}
    lines = m.group(1).split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line or line[0] in " \t#-" or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip().lower(), v.strip()
        if not re.fullmatch(r"[a-z0-9_-]+", k) or k in meta:
            continue
        if v[:1] in (">", "|"):
            block = []
            while i < len(lines) and (not lines[i].strip() or lines[i][:1] in " \t"):
                block.append(lines[i].strip())
                i += 1
            if v[0] == ">":
                v = " ".join(x for x in block if x)
            else:
                v = "\n".join(block).strip()
        else:
            # plain scalar folded over indented continuation lines (YAML)
            while v and i < len(lines) and lines[i][:1] in " \t" and lines[i].strip() \
                    and not lines[i].strip().startswith("#"):
                v += " " + lines[i].strip()
                i += 1
            if v[:1] in "'\"" and v[-1:] == v[:1] and len(v) >= 2:
                v = v[1:-1]
        meta[k] = v
    return meta, text[m.end():].strip()


ERI_MAX_CHARS = 40000           # brain-assist SKILLS_MAX_CHARS default (SPEC §42.8)
ERI_ALWAYS_MAX_CHARS = 6000     # brain-assist SKILLS_ALWAYS_MAX_CHARS default
HUB_FILES = {"meta.json", "NOTICE"}
SCRIPT_SUFFIXES = {".sh", ".bash", ".zsh", ".py", ".js", ".cjs", ".mjs", ".ts", ".rb", ".pl", ".ps1",
                   ".bat", ".cmd", ".php", ".go", ".rs", ".lua", ".exe", ".jar", ".wasm"}
FLAG_RX = [
    ("shell_pipe", re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z)?sh\b")),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("private_address", re.compile(r"\b(192\.168|10\.\d{1,3}|172\.(1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")),
    ("hidden_chars", re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]")),
]


def skill_files(d: Path) -> List[Dict[str, Any]]:
    """Every file of a skill folder except the hub's own (meta.json, NOTICE):
    path relative to the folder, size, sha256."""
    out = []
    for p in sorted(d.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(d).as_posix()
        if rel in HUB_FILES:
            continue
        data = p.read_bytes()
        out.append({"path": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return out


def is_script(d: Path, rel: str) -> bool:
    p = d / rel
    return (Path(rel).suffix.lower() in SCRIPT_SUFFIXES or "scripts/" in f"/{rel}"
            or bool(p.stat().st_mode & 0o111))


def skill_flags(d: Path, files: List[Dict[str, Any]], fm: Dict[str, str], body: str, mode: str) -> List[str]:
    """What the installer should show next to a skill (never a reason to
    refuse it here: verbatim upstream content is reported, not edited)."""
    flags = set()
    if len(body) > ERI_MAX_CHARS:
        flags.add("too_long_for_eri")
    if mode == "always" and len(body) > ERI_ALWAYS_MAX_CHARS:
        flags.add("too_long_for_always")
    if any(not re.fullmatch(r"SKILL(\.[a-z]{2}(-[A-Z]{2})?)?\.md", f["path"]) for f in files):
        flags.add("bundled_files")
    if any(k in fm for k in ("allowed-tools", "tools")):
        flags.add("declares_tools")
    raw = (d / "SKILL.md").read_text(encoding="utf-8")
    fm_raw = raw.split("\n---", 1)[0]
    if re.search(r"^[a-z0-9_-]+:\s*[>|]", fm_raw, re.M) or re.search(r"^(name|description):\s*\S.*\n[ \t]+\S", fm_raw, re.M):
        flags.add("multiline_front_matter")
    for f in files:
        p = d / f["path"]
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for name, rx in FLAG_RX:
            if rx.search(text):
                flags.add(name)
    return sorted(flags)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def load(p: Path) -> Dict[str, Any]:
    return json.loads(p.read_text(encoding="utf-8"))


def item_dirs(kind: str) -> List[Path]:
    d = ROOT / kind
    return sorted(x for x in d.iterdir() if x.is_dir()) if d.is_dir() else []


def skill_file(lang: str, base: str) -> str:
    """SKILL.md for the base language, SKILL.<lang>.md for a variant."""
    return "SKILL.md" if lang == base else f"SKILL.{lang}.md"


def agent_file(lang: str, base: str) -> str:
    """agent.json for the base language, i18n/<lang>.json for a variant."""
    return "agent.json" if lang == base else f"i18n/{lang}.json"


def agent_texts(d: Path, lang: str, base: str) -> Dict[str, Any]:
    """Name/description/instructions/starters of an agent in `lang`: the
    variant's keys, then English, then the base file (the same fallback the
    installer applies)."""
    preset = load(d / "agent.json")
    layers = []
    for lg in (lang, "en"):
        f = d / agent_file(lg, base)
        if f.is_file():
            layers.append(load(f))
    layers.append(preset)
    out: Dict[str, Any] = {}
    for k in ("name", "description", "instructions", "starters"):
        out[k] = next((x[k] for x in layers if k in x), None)
    return out


def skill_entry(d: Path) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    meta = load(d / "meta.json")
    raw = (d / "SKILL.md").read_text(encoding="utf-8")
    _, body = parse_skill_md(raw)
    fm, _ = front_matter(raw)
    verbatim = (meta.get("source") or {}).get("kind") == "verbatim"
    if verbatim:
        # upstream's own words, read properly (block scalars included)
        meta["name"] = fm.get("name") or meta.get("name")
        meta["description"] = (fm.get("description") or meta.get("description") or "")[:1024]
    meta["chars"] = len(body)
    meta["tokens"] = (len(body) + 3) // 4
    meta["sha256"] = sha256_text(body)
    if (d / "NOTICE").is_file():
        meta["notice"] = "NOTICE"
    else:
        meta.pop("notice", None)
    files = skill_files(d)
    meta["files"] = files
    meta["has_scripts"] = any(is_script(d, f["path"]) for f in files)
    meta["flags"] = skill_flags(d, files, fm, body, meta.get("mode", ""))
    entry = {k: meta[k] for k in ("id", "name", "description", "languages", "multilingual", "mode", "version",
                                  "licence", "source", "authors", "tags", "chars", "tokens", "sha256",
                                  "has_scripts", "flags") if k in meta}
    # the per-file list (path, bytes, sha256) stays in meta.json: the index must
    # stay small (ERI refuses an index over SKILLS_IMPORT_MAX_BYTES, 128 KiB)
    entry["bundle"] = {"files": len(files), "bytes": sum(f["bytes"] for f in files)}
    entry["meta"] = f"skills/{d.name}/meta.json"
    entry["path"] = f"skills/{d.name}/SKILL.md"
    langs = list(meta.get("languages") or [])
    variants: Dict[str, Any] = {}
    for lg in langs:
        f = d / skill_file(lg, langs[0])
        if not f.is_file():
            continue
        vfm, vbody = front_matter(f.read_text(encoding="utf-8"))
        variants[lg] = {"path": f"skills/{d.name}/{f.name}", "sha256": sha256_text(vbody),
                        "name": vfm.get("name", ""), "description": vfm.get("description", "")[:1024]}
    entry["variants"] = variants
    if "notice" in meta:
        entry["notice"] = f"skills/{d.name}/NOTICE"
    return meta, entry


def agent_entry(d: Path) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    meta = load(d / "meta.json")
    preset = load(d / "agent.json")
    meta["sha256"] = hashlib.sha256((d / "agent.json").read_bytes()).hexdigest()
    if (d / "NOTICE").is_file():
        meta["notice"] = "NOTICE"
    else:
        meta.pop("notice", None)
    entry = {k: meta[k] for k in ("id", "name") if k in meta}
    entry["emoji"] = preset.get("emoji") or ""
    entry.update({k: meta[k] for k in ("description", "languages", "multilingual", "version", "licence",
                                       "source", "authors", "tags", "sha256", "requires") if k in meta})
    entry["path"] = f"agents/{d.name}/agent.json"
    langs = list(meta.get("languages") or [])
    variants: Dict[str, Any] = {}
    for lg in langs:
        f = d / agent_file(lg, langs[0])
        if not f.is_file():
            continue
        t = agent_texts(d, lg, langs[0])
        variants[lg] = {"path": f"agents/{d.name}/{agent_file(lg, langs[0])}",
                        "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
                        "name": t["name"] or "", "description": t["description"] or ""}
    entry["variants"] = variants
    if "notice" in meta:
        entry["notice"] = f"agents/{d.name}/NOTICE"
    return meta, entry


HEADER = """Second Brain Hub
Copyright (c) 2026 Enrico Ferrero

The hub's own code and documentation are under the MIT License (LICENSE).
Every skill and agent keeps its own licence, recorded in its meta.json and in
index.json. Items derived from third-party works carry that work's notice,
collected below. This file is generated by tools/build_index.py: edit the
items' NOTICE files, not this one.
"""


# ── README catalog ────────────────────────────────────────────────────────────
CATALOG_BEGIN = "<!-- catalog:begin (generated by tools/build_index.py; do not edit) -->"
CATALOG_END = "<!-- catalog:end -->"
_GH = re.compile(r"https://github\.com/([^/\s]+/[^/\s#]+)")
_UNSAFE = re.compile(
    r"\befcc\.io\b|\.ts\.net\b|\.home\.arpa\b|\.lan\b|\bjarvis\b"
    r"|\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    r"|\b(192\.168|10\.\d{1,3}|172\.(1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"
    r"|[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]", re.I)


def _one_line(text: str, limit: int = 110) -> str:
    """First sentence of a description, markdown-safe, at most `limit` characters."""
    t = re.sub(r"\s+", " ", text or "").strip()
    m = re.match(r"(.+?[.!?])(\s|$)", t)
    if m and len(m.group(1)) >= 25:
        t = m.group(1)
    if len(t) > limit:
        t = t[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:- ") + "…"
    if _UNSAFE.search(t):
        t = ""
    return t.replace("|", "/").replace("<", "&lt;").replace(">", "&gt;")


def _origin(e: Dict[str, Any]) -> str:
    m = _GH.match(e.get("source", {}).get("upstream", "") or "")
    return m.group(1) if m else "ERI"


def _commits(entries: List[Dict[str, Any]]) -> str:
    refs = sorted({(e["source"].get("upstream_ref") or "")[:7] for e in entries} - {""})
    return ", ".join(f"`{r}`" for r in refs[:3]) + (" …" if len(refs) > 3 else "") if refs else "—"


def _kinds(entries: List[Dict[str, Any]]) -> str:
    k = sorted({e["source"]["kind"] for e in entries})
    return " / ".join(k)


def _needs(e: Dict[str, Any]) -> str:
    n = [NEEDS_TEXT[t] for t in e.get("tags", []) if t in NEEDS_TEXT]
    return ", ".join(n) if n else "nothing (plain text)"


def catalog_block(items: List[Dict[str, Any]], agents: List[Dict[str, Any]]) -> str:
    cmds = [e for e in items if COMMAND_TAG in e.get("tags", [])]
    skills = [e for e in items if COMMAND_TAG not in e.get("tags", [])]

    def groups(items):
        g: Dict[str, List[Dict[str, Any]]] = {}
        for e in items:
            g.setdefault(_origin(e), []).append(e)
        # ERI's own first, then the biggest collections, then by name
        return sorted(g.items(), key=lambda kv: (kv[0] != "ERI", -len(kv[1]), kv[0].lower()))

    def link(o: str) -> str:
        return "ERI originals" if o == "ERI" else f"[{o}](https://github.com/{o})"

    lic = sorted({e["licence"] for e in items + agents})
    modes: Dict[str, int] = {}
    for e in skills:
        modes[e["mode"]] = modes.get(e["mode"], 0) + 1
    L: List[str] = []
    L.append(f"**{len(skills)} skills, {len(cmds)} slash-command prompts and {len(agents)} agent presets**, all under "
             f"permissive licences ({', '.join(lic)}). Skill modes: "
             + ", ".join(f"{n} `{m}`" for m, n in sorted(modes.items())) + "; every command is `on_request`.")
    L.append("")
    L.append(f"### Skills ({len(skills)})")
    L.append("")
    L.append("| Collection | Skills | Kind | Licence | Pinned commit |")
    L.append("|---|---|---|---|---|")
    sg = groups(skills)
    for o, es in sg:
        L.append(f"| {link(o)} | {len(es)} | {_kinds(es)} | {' / '.join(sorted({e['licence'] for e in es}))} | {_commits(es)} |")
    L.append("")
    for o, es in sg:
        L.append(f"<details><summary>{link(o)} — {len(es)} skill{'s' if len(es) != 1 else ''}</summary>")
        L.append("")
        for e in sorted(es, key=lambda x: x["id"]):
            d = _one_line(e.get("description", ""))
            L.append(f"- [`{e['id']}`](skills/{e['id']}) `{e['mode']}`" + (f" — {d}" if d else ""))
        L.append("")
        L.append("</details>")
        L.append("")
    if cmds:
        L.append(f"### Slash commands ({len(cmds)})")
        L.append("")
        L.append("Prompts written as slash commands upstream. Here each one is a `cmd-<name>` skill whose text is the "
                 "upstream file, unchanged, recommended mode `on_request`; ERI offers it like any skill (a person or an "
                 "agent asks for it by name). *Needs* is a hint computed from the text, not a guarantee: a command that "
                 "names shell tools, git, an MCP server or the ECC plugin only works where the agent has them.")
        L.append("")
        L.append("| Collection | Commands | Licence | Pinned commit |")
        L.append("|---|---|---|---|")
        cg = groups(cmds)
        for o, es in cg:
            L.append(f"| {link(o)} | {len(es)} | {' / '.join(sorted({e['licence'] for e in es}))} | {_commits(es)} |")
        L.append("")
        for o, es in cg:
            L.append(f"<details><summary>{link(o)} — {len(es)} command{'s' if len(es) != 1 else ''}</summary>")
            L.append("")
            L.append("| Command | What it does | Needs |")
            L.append("|---|---|---|")
            for e in sorted(es, key=lambda x: x["id"]):
                d = _one_line(e.get("description", ""), 100)
                L.append(f"| [`{e['id']}`](skills/{e['id']}) | {d} | {_needs(e)} |")
            L.append("")
            L.append("</details>")
            L.append("")
    L.append(f"### Agent presets ({len(agents)})")
    L.append("")
    ag = groups(agents)
    L.append("| Collection | Presets | Kind | Licence |")
    L.append("|---|---|---|---|")
    for o, es in ag:
        L.append(f"| {link(o)} | {len(es)} | {_kinds(es)} | {' / '.join(sorted({e['licence'] for e in es}))} |")
    L.append("")
    for o, es in ag:
        L.append(f"<details><summary>{link(o)} — {len(es)} preset{'s' if len(es) != 1 else ''}</summary>")
        L.append("")
        L.append("| Preset | What it does | Needs | Languages |")
        L.append("|---|---|---|---|")
        for e in sorted(es, key=lambda x: x["id"]):
            req = e.get("requires", {})
            needs = []
            if req.get("tool_servers"):
                needs.append("a tool server you host")
            if req.get("connectors"):
                needs.append("connectors")
            if req.get("device"):
                needs.append("phone actions")
            d = _one_line(e.get("description", ""), 100)
            L.append(f"| [`{e['id']}`](agents/{e['id']}) {e.get('emoji', '')} {_one_line(e['name'], 40)} | {d} | "
                     f"{', '.join(needs) or 'built-in tools'} | {', '.join(e['languages'])} |")
        L.append("")
        L.append("</details>")
        L.append("")
    return "\n".join(L).rstrip() + "\n"


def with_catalog(readme: str, block: str) -> str:
    a, b = readme.find(CATALOG_BEGIN), readme.find(CATALOG_END)
    if a < 0 or b < a:
        raise SystemExit("README.md: the catalog markers are missing (" + CATALOG_BEGIN + " ... " + CATALOG_END + ")")
    return readme[: a + len(CATALOG_BEGIN)] + "\n\n" + block + "\n" + readme[b:]


def index_files(skills: List[Dict[str, Any]], agents: List[Dict[str, Any]],
                crews: List[Dict[str, Any]] = ()) -> Dict[Path, str]:
    """index.json plus one index file per split collection (see SPLIT_COLLECTIONS)."""
    main: List[Dict[str, Any]] = []
    parts: Dict[str, List[Dict[str, Any]]] = {}
    for e in skills:
        f = next((SPLIT_COLLECTIONS[t] for t in e.get("tags", []) if t in SPLIT_COLLECTIONS), None)
        (parts.setdefault(f, []) if f else main).append(e)
    head = {"format": "second-brain-hub/index", "version": 1, "repo": REPO}
    out: Dict[Path, str] = {}
    top = dict(head, skills=main, agents=agents)
    if crews:
        top["crews"] = list(crews)           # the templates, whole: a few KB each, data only (schema/crew.schema.json)
    more = [{"path": f, "collection": tag.split(":", 1)[1], "skills": len(parts[f]), "agents": 0}
            for tag, f in SPLIT_COLLECTIONS.items() if f in parts]
    if more:
        top["more"] = more
    out[ROOT / "index.json"] = dump(top)
    for f, es in parts.items():
        out[ROOT / f] = dump(dict(head, skills=es, agents=[]))
    return out


def build() -> Dict[Path, str]:
    """Path -> expected content of every generated file."""
    out: Dict[Path, str] = {}
    skills, agents, notices = [], [], []
    for d in item_dirs("skills"):
        meta, entry = skill_entry(d)
        out[d / "meta.json"] = dump(meta)
        skills.append(entry)
        if "notice" in entry:
            notices.append((entry["path"], (d / "NOTICE").read_text(encoding="utf-8").strip()))
    for d in item_dirs("agents"):
        meta, entry = agent_entry(d)
        out[d / "meta.json"] = dump(meta)
        agents.append(entry)
        if "notice" in entry:
            notices.append((entry["path"], (d / "NOTICE").read_text(encoding="utf-8").strip()))
    crews = [load(d / "crew.json") for d in sorted((ROOT / "crews").iterdir()) if (d / "crew.json").is_file()] \
        if (ROOT / "crews").is_dir() else []
    out.update(index_files(skills, agents, crews))
    parts = [HEADER]
    for path, text in notices:
        parts.append(f"{'=' * 78}\n{path}\n{'=' * 78}\n\n{text}\n")
    out[ROOT / "NOTICE"] = "\n".join(parts)
    out[ROOT / "README.md"] = with_catalog((ROOT / "README.md").read_text(encoding="utf-8"),
                                           catalog_block(skills, agents))
    return out


def main(argv: List[str]) -> int:
    check = "--check" in argv
    stale = []
    for p, text in build().items():
        cur = p.read_text(encoding="utf-8") if p.is_file() else None
        if cur == text:
            continue
        stale.append(p.relative_to(ROOT).as_posix())
        if not check:
            p.write_text(text, encoding="utf-8")
    if check and stale:
        print("Out of date (run: python3 tools/build_index.py):", *stale, sep="\n  ")
        return 1
    print(("up to date" if check else "written: " + (", ".join(stale) or "nothing changed")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
