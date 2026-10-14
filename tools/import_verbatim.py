#!/usr/bin/env python3
"""Add a third-party skill to the hub VERBATIM (byte-identical upstream folder).

    python3 tools/import_verbatim.py <local clone> <path of the skill folder in it> \
        --repo owner/name --commit <40-hex> --licence MIT \
        --copyright "Copyright (c) 2025 Someone" --licence-file <clone>/LICENSE \
        [--id <hub id>] [--tag collection:x --tag code] [--notice-extra <file>]

The clone must be checked out at --commit. This script only COPIES files: it
never runs, imports or sources anything from the clone. It writes
skills/<id>/ = the upstream folder as is, plus the hub's own meta.json and
NOTICE (refused if the upstream folder already has files with those names).
Then run tools/build_index.py (hashes, file list, flags) and tools/validate.py.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_index import ROOT, front_matter  # noqa: E402

HUB_FILES = {"meta.json", "NOTICE"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clone")
    ap.add_argument("path")
    ap.add_argument("--repo", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--licence", required=True)
    ap.add_argument("--copyright", required=True)
    ap.add_argument("--licence-file", required=True)
    ap.add_argument("--id")
    ap.add_argument("--tag", action="append", default=[])
    ap.add_argument("--author")
    ap.add_argument("--notice-extra", help="file whose text is appended to the NOTICE (e.g. upstream NOTICE)")
    a = ap.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", a.commit):
        ap.error("--commit: 40-hex commit")
    src = Path(a.clone) / a.path
    if not (src / "SKILL.md").is_file():
        ap.error(f"no SKILL.md in {src}")
    sid = a.id or src.name
    clash = [p.name for p in src.iterdir() if p.name in HUB_FILES]
    if clash:
        ap.error(f"upstream folder already has {clash}: cannot add the hub's files")
    dst = ROOT / "skills" / sid
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=False)   # contents and modes, never executed
    fm, _ = front_matter((dst / "SKILL.md").read_text(encoding="utf-8"))
    meta = {
        "id": sid, "name": fm.get("name") or sid, "description": fm.get("description") or "",
        "languages": ["en"], "multilingual": False, "mode": "catalog", "version": a.commit[:7],
        "licence": a.licence,
        "source": {"kind": "verbatim",
                   "upstream": f"https://github.com/{a.repo}/tree/{a.commit}/{a.path.strip('/')}",
                   "upstream_licence": a.licence, "upstream_ref": a.commit},
        "authors": [a.author or f"{a.repo.split('/')[0]} ({a.repo})"],
        "tags": a.tag, "chars": 1, "tokens": 1, "sha256": "0" * 64,
    }
    (dst / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    notice = (f'"{sid}" (skills/{sid}/) is a verbatim, unmodified copy of the "{meta["name"]}" skill\n'
              f"folder of {a.repo} (https://github.com/{a.repo}), path {a.path.strip('/')}, commit\n"
              f"{a.commit}. {a.copyright}.\n\n"
              "The original is distributed under this licence:\n\n"
              + Path(a.licence_file).read_text(encoding="utf-8").strip() + "\n")
    if a.notice_extra:
        notice += "\n" + Path(a.notice_extra).read_text(encoding="utf-8").strip() + "\n"
    (dst / "NOTICE").write_text(notice, encoding="utf-8")
    print(f"skills/{sid}: {sum(1 for _ in dst.rglob('*') if _.is_file())} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
