#!/usr/bin/env python3
"""Validate every hub item. Run by CI; run it before opening a pull request.

    pip install -r tools/requirements.txt
    python3 tools/validate.py

Checks:
1. schemas: meta.json, agent.json and index.json against schema/*.schema.json;
2. layout: each skills/<id>/ has SKILL.md + meta.json, each agents/<id>/ has
   agent.json + meta.json + README.md; `id` = folder name; no other files
   in an item folder (skills are text only: no scripts, no assets);
   language variants (SKILL.<lang>.md, i18n/<lang>.json) match meta.json
   `languages`; a multilingual item ships it and en complete;
3. licence and source: the item's licence (and its upstream's) is in the
   allow-list below; adapted/verbatim items have a NOTICE;
4. consistency: SKILL.md front matter (name, description, license, version,
   mode) matches meta.json; an agent's tools match `requires`
   (built-in tools, tool servers by slug, device actions);
5. forbidden content: private hosts and addresses, e-mail addresses,
   tokens, hidden Unicode, pipe-to-shell (see FORBIDDEN). The upstream files
   of a VERBATIM third-party skill are not refused for these: build_index
   reports them as `flags` (and `has_scripts`) for the installer to show;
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
MAX_INDEX_BYTES = 1_000_000          # per index FILE; ERI reads up to SKILLS_HUB_INDEX_MAX_BYTES (1.9 MB) and web.fetch stops at 2 MB
MAX_VERBATIM_BYTES = 10_000_000     # one verbatim skill folder, all files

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
# Upstream text kept unchanged in an adapted item where a rule fires on harmless content (path -> rule names):
# agent-evaluator tells the agent that `curl ... | sh` is NOT allowed; the other two are example addresses.
FORBIDDEN_ALLOW = {
    "agents/agent-evaluator/agent.json": {"pipe to shell"},
    "agents/gan-evaluator/agent.json": {"e-mail address"},
    "agents/opensource-forker/agent.json": {"e-mail address"},
}
# Files where a pattern is expected (documentation of the rules themselves).
FORBIDDEN_EXEMPT = {"tools/validate.py", "tools/build_index.py"}   # build_index carries the same patterns to keep them out of README descriptions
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


LANG_RX = re.compile(r"^[a-z]{2}(-[A-Z]{2})?$")
SKILL_VARIANT_RX = re.compile(r"^SKILL\.([a-z]{2}(?:-[A-Z]{2})?)\.md$")
REQUIRED_LANGS = ("it", "en")          # a multilingual item ships these complete
TEXT_KEYS = ("name", "description", "instructions", "starters")


def check_languages(meta, where: str, present: set) -> list:
    """`present`: languages that have a variant file (besides the base).
    Returns the declared languages."""
    langs = list(meta.get("languages") or [])
    if not langs:
        return langs
    for lg in langs[1:]:
        if lg not in present:
            err(where, f"language {lg!r} is declared but has no variant file")
    for lg in sorted(present - set(langs[1:])):
        err(where, f"variant for {lg!r} is not declared in meta.json languages"
                   + (" (it is the base language)" if lg == langs[0] else ""))
    if meta.get("multilingual"):
        for lg in REQUIRED_LANGS:
            if lg not in langs:
                err(where, f"a multilingual item must ship {lg!r} (languages: {langs})")
    return langs


def check_skill_text(where: str, fname: str, fm, body, meta, base: bool) -> None:
    if not fm:
        err(where, f"{fname} has no front matter")
    pairs = [("license", "licence"), ("version", "version"), ("mode", "mode")]
    if base:
        pairs = [("name", "name"), ("description", "description")] + pairs
    else:
        for k in ("name", "description"):
            if not fm.get(k):
                err(where, f"{fname} front matter needs its own {k}")
    for fk, mk in pairs:
        if fm.get(fk) != str(meta.get(mk)):
            err(where, f"{fname} front matter {fk}={fm.get(fk)!r} differs from meta.json {mk}={meta.get(mk)!r}")
    if "allowed-tools" in fm:
        err(where, f"{fname}: front matter 'allowed-tools' is not allowed: skills grant no tools")
    if not body:
        err(where, f"{fname} has an empty body")
    if len(body) > MAX_SKILL_CHARS:
        err(where, f"{fname} body is {len(body)} characters (max {MAX_SKILL_CHARS})")
    if meta.get("mode") == "always" and len(body) > MAX_ALWAYS_CHARS:
        err(where, f"{fname}: an always-on skill is at most {MAX_ALWAYS_CHARS} characters (body: {len(body)})")


def is_verbatim(d: Path) -> bool:
    try:
        return (json.loads((d / "meta.json").read_text(encoding="utf-8")).get("source") or {}).get("kind") == "verbatim"
    except (OSError, ValueError):
        return False


def check_verbatim_skill(d: Path, v) -> None:
    """A third-party skill folder copied byte-identical: its files are not
    judged here (build_index lists them with sha256, has_scripts and flags for
    the installer); only the hub's own meta.json and NOTICE are."""
    where = d.relative_to(ROOT).as_posix()
    for f in ("SKILL.md", "meta.json", "NOTICE"):
        if not (d / f).is_file():
            err(where, f"missing {f}")
    meta = load(d / "meta.json")
    if meta is None:
        return
    check_schema(v["skill-meta"], meta, f"{where}/meta.json")
    if meta.get("id") != d.name:
        err(where, f"meta.json id {meta.get('id')!r} differs from the folder name")
    if meta.get("languages", [None])[1:]:
        err(where, "a verbatim skill ships only its upstream language")
    total = sum(f.get("bytes", 0) for f in meta.get("files") or [])
    if total > MAX_VERBATIM_BYTES:
        err(where, f"{total} bytes of upstream files (max {MAX_VERBATIM_BYTES})")
    check_licence(meta, where, d)


def check_skill(d: Path, v) -> None:
    if is_verbatim(d):
        check_verbatim_skill(d, v)
        return
    where = d.relative_to(ROOT).as_posix()
    files = {p.name for p in d.iterdir()}
    for f in ("SKILL.md", "meta.json"):
        if f not in files:
            err(where, f"missing {f}")
    variants = {}
    for f in sorted(files - SKILL_FILES):
        m = SKILL_VARIANT_RX.match(f)
        if m and (d / f).is_file():
            variants[m.group(1)] = f
        else:
            err(where, f"unexpected file {f!r}: a skill is text only (SKILL.md, SKILL.<lang>.md, meta.json, "
                       "NOTICE, README.md)")
    if "meta.json" not in files or "SKILL.md" not in files:
        return
    meta = load(d / "meta.json")
    if meta is None:
        return
    check_schema(v["skill-meta"], meta, f"{where}/meta.json")
    if meta.get("id") != d.name:
        err(where, f"meta.json id {meta.get('id')!r} differs from the folder name")
    check_languages(meta, where, set(variants))
    fm, body = parse_skill_md((d / "SKILL.md").read_text(encoding="utf-8"))
    check_skill_text(where, "SKILL.md", fm, body, meta, True)
    for lg, f in sorted(variants.items()):
        vfm, vbody = parse_skill_md((d / f).read_text(encoding="utf-8"))
        check_skill_text(where, f, vfm, vbody, meta, False)
    check_licence(meta, where, d)


def check_agent(d: Path, v) -> None:
    where = d.relative_to(ROOT).as_posix()
    files = {p.name for p in d.iterdir()}
    for f in ("agent.json", "meta.json", "README.md"):
        if f not in files:
            err(where, f"missing {f}")
    for f in sorted(files - AGENT_FILES - {"i18n"}):
        err(where, f"unexpected file {f!r}")
    variants = {}
    if (d / "i18n").is_dir():
        for f in sorted((d / "i18n").iterdir()):
            lg = f.name[:-5] if f.name.endswith(".json") else ""
            if f.is_file() and LANG_RX.match(lg):
                variants[lg] = load(f)
            else:
                err(where, f"unexpected file i18n/{f.name!r} (expected i18n/<lang>.json)")
    if "agent.json" not in files or "meta.json" not in files:
        return
    if (d / "agent.json").stat().st_size > MAX_PRESET_BYTES:
        err(where, f"agent.json over {MAX_PRESET_BYTES} bytes")
    preset, meta = load(d / "agent.json"), load(d / "meta.json")
    if preset is None or meta is None:
        return
    check_schema(v["agent"], preset, f"{where}/agent.json")
    check_schema(v["agent-meta"], meta, f"{where}/meta.json")
    for lg, t in variants.items():
        if t is not None:
            check_schema(v["agent-i18n"], t, f"{where}/i18n/{lg}.json")
    if meta.get("id") != d.name:
        err(where, f"meta.json id {meta.get('id')!r} differs from the folder name")
    for k in ("name", "description"):
        if preset.get(k) != meta.get(k):
            err(where, f"agent.json {k} differs from meta.json {k}")
    langs = check_languages(meta, where, set(variants))
    if meta.get("multilingual") and langs:
        # it and en complete: the base file is complete by schema; a variant must have every text key
        for lg in REQUIRED_LANGS:
            if lg != langs[0] and lg in variants and variants[lg] is not None:
                missing = [k for k in TEXT_KEYS if k not in variants[lg]]
                if missing:
                    err(where, f"i18n/{lg}.json must be complete in a multilingual agent (missing: {missing})")
        if langs[0] != "en" and "en" not in variants:
            err(where, "a multilingual agent needs English: the base file or i18n/en.json")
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


def check_crew(d: Path, v) -> None:
    """crews/<id>/crew.json (SPEC §854 of the ERI repo): schema, id = folder, slot ids distinct, every `agent_hub`
    is an agents/<id> of this hub, flow steps name slots (the lead is never a step)."""
    where = d.relative_to(ROOT).as_posix()
    for f in sorted(p.name for p in d.iterdir()):
        if f not in ("crew.json", "README.md"):
            err(where, f"unexpected file {f!r}")
    crew = load(d / "crew.json") if (d / "crew.json").is_file() else None
    if crew is None:
        err(where, "missing crew.json")
        return
    check_schema(v["crew"], crew, f"{where}/crew.json")
    if crew.get("id") != d.name:
        err(where, "crew.json id must equal the folder name")
    slots = [s for s in crew.get("slots") or [] if isinstance(s, dict)]
    ids = [s.get("id") for s in slots]
    if len(set(ids)) != len(ids) or "lead" in ids:
        err(where, "slot ids must be distinct and never `lead`")
    if (crew.get("lead") or {}).get("id") != "lead":
        err(where, "the lead slot's id is `lead`")
    for s in [crew.get("lead") or {}, *slots]:
        if s.get("agent_hub") and not (ROOT / "agents" / str(s["agent_hub"])).is_dir():
            err(where, f"agent_hub {s['agent_hub']!r} is not an agent of this hub")
    flow = crew.get("flow") or {}
    if any(x not in ids for x in flow.get("steps") or []):
        err(where, "flow steps must name slots of this crew")
    if flow.get("type") == "review_loop" and len(flow.get("steps") or []) < 2:
        err(where, "a review loop needs at least two steps (writer, reviewer)")


def check_roster(d: Path, v) -> None:
    """rosters/<id>/roster.json: schema, id = folder, every agent_hub exists, modes distinct, `runs_on` agrees with the
    agent's own `runs_on` when it declares one (imported agents keep their upstream text: placement lives here)."""
    where = d.relative_to(ROOT).as_posix()
    r = load(d / "roster.json") if (d / "roster.json").is_file() else None
    if r is None:
        err(where, "missing roster.json")
        return
    check_schema(v["roster"], r, f"{where}/roster.json")
    if r.get("id") != d.name:
        err(where, "roster.json id must equal the folder name")
    modes = [m.get("mode") for m in r.get("members") or []]
    if len(set(modes)) != len(modes):
        err(where, "modes must be distinct")
    for m in r.get("members") or []:
        ad = ROOT / "agents" / str(m.get("agent_hub"))
        if not ad.is_dir():
            err(where, f"agent_hub {m.get('agent_hub')!r} is not an agent of this hub")
            continue
        own = (load(ad / "agent.json") or {}).get("runs_on")
        if own and own != m.get("runs_on"):
            err(where, f"{m.get('agent_hub')!r}: runs_on {m.get('runs_on')!r} contradicts the agent's own {own!r}")


def check_forbidden() -> None:
    import subprocess
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, check=True).stdout
        paths = [p for p in out.decode().split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        paths = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*")
                 if p.is_file() and ".git" not in p.parts]
    verbatim = {f"skills/{d.name}/" for d in (ROOT / "skills").iterdir()
                if d.is_dir() and is_verbatim(d)} if (ROOT / "skills").is_dir() else set()
    for rel in paths:
        p = ROOT / rel
        if rel in FORBIDDEN_EXEMPT or p.suffix not in TEXT_SUFFIXES or not p.is_file():
            continue
        if rel.startswith("audits/") or rel == "tools/audit_upstream.py":
            continue   # security reports quote the offending upstream lines on purpose; the audit tool holds the patterns
        # upstream files of a verbatim skill are reported as `flags`, not refused;
        # the hub's own meta.json and NOTICE there are still checked
        if any(rel.startswith(x) for x in verbatim) and rel.rsplit("/", 1)[-1] not in ("meta.json", "NOTICE"):
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            err(rel, "not UTF-8 text")
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for name, rx in FORBIDDEN:
                if name in FORBIDDEN_ALLOW.get(rel, ()):
                    continue
                if rx.search(line):
                    err(f"{rel}:{n}", f"forbidden content ({name})")


def check_readme_catalog() -> None:
    """The README catalog (counts, every skill and preset) is generated: it must exist and be current."""
    from build_index import CATALOG_BEGIN, CATALOG_END, build
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    if CATALOG_BEGIN not in text or CATALOG_END not in text:
        err("README.md", "catalog markers missing (see tools/build_index.py)")
        return
    if build().get(readme) != text:
        err("README.md", "catalog is stale: run python3 tools/build_index.py")


def check_index_file(v, name: str, idx) -> None:
    check_schema(v["index"], idx, name)
    size = (ROOT / name).stat().st_size
    if size > MAX_INDEX_BYTES:
        err(name, f"{size} bytes: over {MAX_INDEX_BYTES}. ERI reads an index up to SKILLS_HUB_INDEX_MAX_BYTES "
                  "(default 1.9 MB); the hub keeps every index file well under it: split a collection into its own "
                  "file (SPLIT_COLLECTIONS in tools/build_index.py) and keep per-file data in meta.json")


def main() -> int:
    v = validators()
    for d in sorted((ROOT / "skills").iterdir()) if (ROOT / "skills").is_dir() else []:
        if d.is_dir():
            check_skill(d, v)
    for d in sorted((ROOT / "agents").iterdir()) if (ROOT / "agents").is_dir() else []:
        if d.is_dir():
            check_agent(d, v)
    for d in sorted((ROOT / "crews").iterdir()) if (ROOT / "crews").is_dir() else []:
        if d.is_dir():
            check_crew(d, v)
    for d in sorted((ROOT / "rosters").iterdir()) if (ROOT / "rosters").is_dir() else []:
        if d.is_dir():
            check_roster(d, v)
    idx = load(ROOT / "index.json")
    if idx is not None:
        check_index_file(v, "index.json", idx)
        for m in idx.get("more") or []:
            part = load(ROOT / m.get("path", "")) if (ROOT / m.get("path", "")).is_file() else None
            if part is None:
                err("index.json", f"`more` lists {m.get('path')!r} but there is no such index file")
                continue
            check_index_file(v, m["path"], part)
            if (len(part.get("skills") or []), len(part.get("agents") or [])) != (m.get("skills"), m.get("agents")):
                err("index.json", f"`more` counts for {m['path']} differ from the file")
            if part.get("more"):
                err(m["path"], "a part index cannot list further parts")
    check_readme_catalog()
    check_forbidden()
    if errors:
        print(f"{len(errors)} problem(s):", *errors, sep="\n  ")
        return 1
    print("all items valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
