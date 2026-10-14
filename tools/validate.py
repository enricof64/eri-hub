#!/usr/bin/env python3
"""Validate every hub item. Run by CI; run it before opening a pull request.

    pip install -r tools/requirements.txt
    python3 tools/validate.py

Checks:
1. schemas: meta.json, agent.json and index.json against schema/*.schema.json;
2. layout: each skills/<id>/ has SKILL.md + meta.json, each agents/<id>/ has
   agent.json + meta.json + README.md; `id` = folder name; no other files
   in an item folder (skills are text only: no scripts, no assets);
3. licence and source: the item's licence (and its upstream's) is in the
   allow-list below; adapted/verbatim items have a NOTICE;
4. consistency: SKILL.md front matter (name, description, license, version,
   mode) matches meta.json; an agent's tools match `requires`
   (built-in tools, tool servers by slug, device actions);
5. forbidden content: private hosts and addresses, e-mail addresses,
   tokens, hidden Unicode, pipe-to-shell (see FORBIDDEN);
6. sizes: within ERI's limits (SKILLS_MAX_CHARS 20000; an `always` skill
   at most 6000 characters; a preset at most 64000 bytes).

Hashes and token estimates are recomputed by `tools/build_index.py --check`.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import List

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_index import ROOT, parse_skill_md  # noqa: E402

# Licences an item (and its upstream) may have: permissive, attribution-only.
# Anything else (copyleft, non-commercial, no licence) is refused until the
# owner decides otherwise (see CONTRIBUTING.md).
ALLOWED_LICENCES = {
    "MIT", "MIT-0", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD",
    "CC0-1.0", "CC-BY-4.0", "Unlicense", "Zlib",
}

SKILL_FILES = {"SKILL.md", "meta.json", "NOTICE", "README.md"}
AGENT_FILES = {"agent.json", "meta.json", "README.md", "NOTICE"}
MAX_SKILL_CHARS = 20000
MAX_ALWAYS_CHARS = 6000
MAX_PRESET_BYTES = 64000

# (name, regex) — applied to every tracked text file except this one.
FORBIDDEN = [
    ("private domain", re.compile(r"\befcc\.io\b|\.ts\.net\b|\.home\.arpa\b|\.lan\b", re.I)),
    ("private IPv4", re.compile(r"\b(192\.168|10\.\d{1,3}|172\.(1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")),
    ("e-mail address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("homelab host name", re.compile(r"\bjarvis\b", re.I)),
    ("Second Brain token", re.compile(r"\bsbmcp_[A-Za-z0-9_-]{12,}")),
    ("API key", re.compile(r"\b(sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b")),
    ("hidden Unicode", re.compile("[​-‏‪-‮⁠-⁤⁦-⁩﻿]")),
    ("pipe to shell", re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z)?sh\b")),
]
# Files where a pattern is expected (documentation of the rules themselves).
FORBIDDEN_EXEMPT = {"tools/validate.py"}
TEXT_SUFFIXES = {".md", ".json", ".py", ".yml", ".yaml", ".toml", ".txt", ""}
SERVER_RX = re.compile(r"^(mcp|oapi)__([a-z0-9][a-z0-9-]{0,23})__")

errors: List[str] = []


def err(where: str, msg: str) -> None:
    errors.append(f"{where}: {msg}")


def load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        err(p.relative_to(ROOT).as_posix(), f"not readable JSON ({e})")
        return None


def validators():
    schemas = {p.name: load(p) for p in sorted((ROOT / "schema").glob("*.schema.json"))}
    reg = Registry()
    for name, s in schemas.items():
        r = Resource.from_contents(s)
        reg = reg.with_resource(s["$id"], r).with_resource(name, r)
    return {name.split(".")[0]: Draft202012Validator(s, registry=reg) for name, s in schemas.items()}


def check_schema(v, data, where: str) -> None:
    for e in sorted(v.iter_errors(data), key=lambda e: list(e.path)):
        loc = "/".join(str(x) for x in e.path) or "(root)"
        err(where, f"schema: {loc}: {e.message}")


def check_licence(meta, where: str, d: Path) -> None:
    lic = meta.get("licence")
    if lic not in ALLOWED_LICENCES:
        err(where, f"licence {lic!r} is not in the allow-list")
    src = meta.get("source") or {}
    if src.get("kind") in ("adapted", "verbatim"):
        if src.get("upstream_licence") not in ALLOWED_LICENCES:
            err(where, f"upstream licence {src.get('upstream_licence')!r} is not in the allow-list")
        if not (d / "NOTICE").is_file():
            err(where, "adapted/verbatim items need a NOTICE with the upstream copyright and licence")


def check_skill(d: Path, v) -> None:
    where = d.relative_to(ROOT).as_posix()
    files = {p.name for p in d.iterdir()}
    for f in ("SKILL.md", "meta.json"):
        if f not in files:
            err(where, f"missing {f}")
    for f in sorted(files - SKILL_FILES):
        err(where, f"unexpected file {f!r}: a skill is text only (SKILL.md, meta.json, NOTICE, README.md)")
    if "meta.json" not in files or "SKILL.md" not in files:
        return
    meta = load(d / "meta.json")
    if meta is None:
        return
    check_schema(v["skill-meta"], meta, f"{where}/meta.json")
    if meta.get("id") != d.name:
        err(where, f"meta.json id {meta.get('id')!r} differs from the folder name")
    fm, body = parse_skill_md((d / "SKILL.md").read_text(encoding="utf-8"))
    if not fm:
        err(where, "SKILL.md has no front matter")
    pairs = [("name", "name"), ("description", "description"), ("license", "licence"),
             ("version", "version"), ("mode", "mode")]
    for fk, mk in pairs:
        if fm.get(fk) != str(meta.get(mk)):
            err(where, f"SKILL.md front matter {fk}={fm.get(fk)!r} differs from meta.json {mk}={meta.get(mk)!r}")
    for k in ("allowed-tools",):
        if k in fm:
            err(where, f"front matter {k!r} is not allowed: skills grant no tools")
    if len(body) > MAX_SKILL_CHARS:
        err(where, f"body is {len(body)} characters (max {MAX_SKILL_CHARS})")
    if meta.get("mode") == "always" and len(body) > MAX_ALWAYS_CHARS:
        err(where, f"an always-on skill is at most {MAX_ALWAYS_CHARS} characters (body: {len(body)})")
    check_licence(meta, where, d)


def check_agent(d: Path, v) -> None:
    where = d.relative_to(ROOT).as_posix()
    files = {p.name for p in d.iterdir()}
    for f in ("agent.json", "meta.json", "README.md"):
        if f not in files:
            err(where, f"missing {f}")
    for f in sorted(files - AGENT_FILES):
        err(where, f"unexpected file {f!r}")
    if "agent.json" not in files or "meta.json" not in files:
        return
    if (d / "agent.json").stat().st_size > MAX_PRESET_BYTES:
        err(where, f"agent.json over {MAX_PRESET_BYTES} bytes")
    preset, meta = load(d / "agent.json"), load(d / "meta.json")
    if preset is None or meta is None:
        return
    check_schema(v["agent"], preset, f"{where}/agent.json")
    check_schema(v["agent-meta"], meta, f"{where}/meta.json")
    if meta.get("id") != d.name:
        err(where, f"meta.json id {meta.get('id')!r} differs from the folder name")
    for k in ("name", "description"):
        if preset.get(k) != meta.get(k):
            err(where, f"agent.json {k} differs from meta.json {k}")
    req = meta.get("requires") or {}
    tools = [str(t) for t in preset.get("tools") or []]
    builtin = sorted(t for t in tools if not SERVER_RX.match(t) and not t.startswith("device:"))
    if sorted(req.get("eri_tools") or []) != builtin:
        err(where, f"requires.eri_tools must list the preset's built-in tools: {builtin}")
    slugs = sorted({SERVER_RX.match(t).group(2) for t in tools if SERVER_RX.match(t)})
    declared = sorted({s.get("slug") for s in req.get("tool_servers") or []})
    if slugs != declared:
        err(where, f"requires.tool_servers slugs {declared} differ from the tools' servers {slugs}")
    if bool(req.get("device")) != any(t.startswith("device:") for t in tools):
        err(where, "requires.device must be true exactly when the preset uses device: tools")
    check_licence(meta, where, d)


def check_forbidden() -> None:
    import subprocess
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, check=True).stdout
        paths = [p for p in out.decode().split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        paths = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*")
                 if p.is_file() and ".git" not in p.parts]
    for rel in paths:
        p = ROOT / rel
        if rel in FORBIDDEN_EXEMPT or p.suffix not in TEXT_SUFFIXES or not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            err(rel, "not UTF-8 text")
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for name, rx in FORBIDDEN:
                if rx.search(line):
                    err(f"{rel}:{n}", f"forbidden content ({name})")


def main() -> int:
    v = validators()
    for d in sorted((ROOT / "skills").iterdir()) if (ROOT / "skills").is_dir() else []:
        if d.is_dir():
            check_skill(d, v)
    for d in sorted((ROOT / "agents").iterdir()) if (ROOT / "agents").is_dir() else []:
        if d.is_dir():
            check_agent(d, v)
    idx = load(ROOT / "index.json")
    if idx is not None:
        check_schema(v["index"], idx, "index.json")
    check_forbidden()
    if errors:
        print(f"{len(errors)} problem(s):", *errors, sep="\n  ")
        return 1
    print("all items valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
