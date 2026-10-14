#!/usr/bin/env python3
"""Build the hub's generated files from the items' own files.

    python3 tools/build_index.py            # rewrite: meta computed fields, index.json, NOTICE
    python3 tools/build_index.py --check    # CI: fail if anything would change

Computed, never hand-edited:
- skills/<id>/meta.json: `chars`, `tokens`, `sha256` (of the SKILL.md body);
- agents/<id>/meta.json: `sha256` (of the agent.json bytes);
- index.json (format "second-brain-hub/index", version 1), with one
  `variants` entry per language (path, sha256, name, description);
- NOTICE (the hub's notice + every item's NOTICE, in index order).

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
REPO = "EnricoFerrero64/second-brain-hub"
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
    _, body = parse_skill_md((d / "SKILL.md").read_text(encoding="utf-8"))
    meta["chars"] = len(body)
    meta["tokens"] = (len(body) + 3) // 4
    meta["sha256"] = sha256_text(body)
    if (d / "NOTICE").is_file():
        meta["notice"] = "NOTICE"
    else:
        meta.pop("notice", None)
    entry = {k: meta[k] for k in ("id", "name", "description", "languages", "multilingual", "mode", "version",
                                  "licence", "source", "authors", "tags", "chars", "tokens", "sha256") if k in meta}
    entry["path"] = f"skills/{d.name}/SKILL.md"
    langs = list(meta.get("languages") or [])
    variants: Dict[str, Any] = {}
    for lg in langs:
        f = d / skill_file(lg, langs[0])
        if not f.is_file():
            continue
        fm, vbody = parse_skill_md(f.read_text(encoding="utf-8"))
        variants[lg] = {"path": f"skills/{d.name}/{f.name}", "sha256": sha256_text(vbody),
                        "name": fm.get("name", ""), "description": fm.get("description", "")}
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
    out[ROOT / "index.json"] = dump({"format": "second-brain-hub/index", "version": 1, "repo": REPO,
                                     "skills": skills, "agents": agents})
    parts = [HEADER]
    for path, text in notices:
        parts.append(f"{'=' * 78}\n{path}\n{'=' * 78}\n\n{text}\n")
    out[ROOT / "NOTICE"] = "\n".join(parts)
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
