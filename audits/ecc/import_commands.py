#!/usr/bin/env python3
"""Import the audited ECC slash commands into the hub, verbatim, as `on_request` skills.

    python3 audits/ecc/import_commands.py <ECC clone> --commit <sha> [--dry-run]

An ECC command is one Markdown prompt (`commands/<name>.md`, front matter with a `description`). The hub has no
separate kind for it: each command becomes the skill `cmd-<name>` whose SKILL.md is the upstream file, byte for
byte (tools/import_verbatim.py, single-file mode), recommended mode `on_request`. Nothing is run or rewritten.

What the command needs from its environment is not declared by upstream, so it is a HINT computed from the text
and written as `needs:*` tags (the skill schema has no `needs` field and gets none):
  needs:ecc-runtime    uses the ECC plugin or CLI (CLAUDE_PLUGIN_ROOT, ecc-universal, ecc-agentshield)
  needs:ccg-workflow   needs the external ccg-workflow runtime (the command says so itself)
  needs:claude-code    names Claude Code only paths or tools (~/.claude, TodoWrite, AskUserQuestion, hooks)
  needs:git            runs git or the GitHub CLI
  needs:shell          runs other shell tools (package managers, builders, test runners)
  needs:mcp            talks to an MCP server (e.g. Jira)
A command with none of these is plain text and works anywhere.
Only items with verdict `pass` or `flagged` in verdicts.json are imported (`blocked` and `review` never are).
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from classify import classify  # noqa: E402

ECC_COPYRIGHT = "Copyright (c) 2026 Affaan Mustafa"
NOT_CODE = {"marketing", "design", "research", "logistics", "healthcare", "network", "games"}   # every other command is for software work

NEEDS = [
    ("needs:ecc-runtime", re.compile(r"CLAUDE_PLUGIN_ROOT|ECC_ROOT|ecc-universal|ecc-agentshield")),
    ("needs:ccg-workflow", re.compile(r"ccg-workflow")),
    ("needs:claude-code", re.compile(r"~/\.claude|\.claude/|claude -p|TodoWrite|AskUserQuestion|\bTask tool\b|subagent_type|"
                                    r"hooks\.json|SessionStart|PreToolUse|PostToolUse")),
    ("needs:git", re.compile(r"\bgh (pr|api|issue|run)\b|\bgit (diff|log|commit|push|checkout|status|rebase|worktree|branch)\b")),
    ("needs:shell", re.compile(r"```(bash|sh|shell|console)\b|\b(npm|npx|pnpm|yarn|cargo|gradle|pytest|flutter|go test|"
                               r"cmake|pm2|docker)\b")),
    ("needs:mcp", re.compile(r"\bMCP\b|mcp__|\bJira\b")),
]
# Name -> extra tag (what the command is for). First match wins; most commands get none.
KIND = [
    (r"-review$|^review-|^code-review$|^astra-review$|^issue-review$", "review"),
    (r"-build$|^build-fix$", "build"),
    (r"-test$|^test-coverage$|^tdd$", "testing"),
    (r"^(plan|prp-|epic-|orch-|multi-|feature-dev|project-init|projects)", "planning"),
    (r"session|^checkpoint$|^aside$", "sessions"),
    (r"^(learn|instinct-|evolve|promote|prune|skill-)", "learning"),
    (r"^hookify", "hooks"),
]


def tags_for(name: str, text: str) -> list:
    domain, langs, _ = classify(name)
    tags = ["collection:ecc-commands", "command"]
    if domain != "general":
        tags.append(domain)
    tags += [t for t in langs if t not in tags]
    if domain not in NOT_CODE:
        tags.append("code")
    for rx, tag in KIND:
        if re.search(rx, name):
            if tag not in tags:
                tags.append(tag)
            break
    for tag, rx in NEEDS:
        if rx.search(text):
            tags.append(tag)
    return tags


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clone")
    ap.add_argument("--commit", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    clone = Path(a.clone)
    verdicts = json.loads((HERE / "verdicts.json").read_text(encoding="utf-8"))
    n = 0
    for r in verdicts["results"]["commands"]:
        if r["verdict"] in ("blocked", "review"):
            continue
        name = r["item"]
        src = f"commands/{name}.md"
        text = (clone / src).read_text(encoding="utf-8")
        tags = tags_for(name, text)
        cmd = [sys.executable, str(ROOT / "tools" / "import_verbatim.py"), str(clone), src,
               "--repo", "affaan-m/ECC", "--commit", a.commit, "--licence", "MIT", "--copyright", ECC_COPYRIGHT,
               "--licence-file", str(clone / "LICENSE"), "--author", "ECC contributors (affaan-m/ECC)",
               "--id", f"cmd-{name}", "--name", f"{name} (ECC command)", "--mode", "on_request"]
        for t in tags:
            cmd += ["--tag", t]
        if a.dry_run:
            print(name, tags)
        else:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
        n += 1
    print(f"{n} commands {'planned' if a.dry_run else 'imported'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
