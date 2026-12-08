#!/usr/bin/env python3
"""Import the audited ECC skills into the hub, verbatim, by batch.

    python3 audits/ecc/import_ecc.py <ECC clone> --commit <sha> --batch dev|quality+agents|domains|all [--dry-run]

Reads audits/ecc/verdicts.json: only items that are not `blocked` and not `review` are imported. Each folder is
copied byte-identical by tools/import_verbatim.py; this script only chooses the licence, copyright line and tags.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from classify import tags_for  # noqa: E402

ECC_COPYRIGHT = "Copyright (c) 2026 Affaan Mustafa"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clone")
    ap.add_argument("--commit", required=True)
    ap.add_argument("--batch", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    clone = Path(a.clone)
    verdicts = json.loads((HERE / "verdicts.json").read_text(encoding="utf-8"))
    batches = {"dev": {"dev"}, "quality+agents": {"quality", "agents"}, "domains": {"domains"},
               "all": {"dev", "quality", "agents", "domains"}}[a.batch]
    ecc_lic = (clone / "LICENSE").read_text(encoding="utf-8").strip()
    n = 0
    for r in verdicts["results"]["skills"]:
        if r["verdict"] in ("blocked", "review"):
            continue
        name = r["item"]
        tags, batch = tags_for(name)
        if batch not in batches:
            continue
        src = f"skills/{name}"
        declared = r.get("licence_declared")
        origin = r.get("origin")
        lic, lic_file, copyr, extra = "MIT", clone / "LICENSE", ECC_COPYRIGHT, []
        own = clone / src / "LICENSE"
        if own.is_file() and "Matt Pocock" in own.read_text(encoding="utf-8"):
            lic_file, copyr = own, "Copyright (c) 2026 Matt Pocock (the LICENSE file inside the skill folder)"
            extra.append(f"The skill folder was distributed inside affaan-m/ECC, whose licence is:\n\n{ecc_lic}")
        elif declared == "Apache-2.0":
            lic, lic_file = "Apache-2.0", ROOT / "LICENSES" / "Apache-2.0.txt"
            copyr = ("Licensed by its author under Apache-2.0 (declared in the skill's front matter); "
                     "distributed inside affaan-m/ECC")
            extra.append(f"affaan-m/ECC, which distributed it, is licensed as follows:\n\n{ecc_lic}")
        if origin and origin.lower() not in ("ecc", "community", "ecc-community", "ecc direct-port adaptation"):
            extra.append(f"Provenance stated by the skill's front matter: {origin}. No separate licence is declared there, "
                         "so the licence of the collection it was contributed to applies.")
        cmd = [sys.executable, str(ROOT / "tools" / "import_verbatim.py"), str(clone), src,
               "--repo", "affaan-m/ECC", "--commit", a.commit, "--licence", lic, "--copyright", copyr,
               "--licence-file", str(lic_file), "--author", "ECC contributors (affaan-m/ECC)"]
        for t in tags:
            cmd += ["--tag", t]
        if extra:
            tmp = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
            tmp.write("\n\n".join(extra) + "\n")
            tmp.close()
            cmd += ["--notice-extra", tmp.name]
        if a.dry_run:
            print(name, lic, tags)
        else:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
        n += 1
    print(f"{n} skills {'planned' if a.dry_run else 'imported'} (batch {a.batch})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
