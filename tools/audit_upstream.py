#!/usr/bin/env python3
"""Static security audit of a third-party skills/agents collection, before it is
copied into the hub. READ-ONLY: it never runs, imports or sources anything from
the clone; it only reads files as bytes/text.

    python3 tools/audit_upstream.py <clone> --repo owner/name --commit <40-hex> \
        [--skills skills] [--agents agents] [--commands commands] \
        [--reviewed audits/<name>/reviewed.json] --out audits/<name>

Writes <out>/verdicts.json (machine readable) and <out>/REPORT.md.

Verdict per item (a skill folder, an agent file, a command file):
  pass     nothing found
  flagged  only informational findings (capabilities such as network or
           subprocess use in bundled scripts): imported, listed in the report
  review   a finding that needs a human decision (e.g. prompt-injection-like
           wording): EXCLUDED unless <reviewed.json> accepts it WITH a reason
  blocked  a hard finding (hidden Unicode, pipe-to-shell or obfuscated
           execution in a script, credential reads, persistence, exfiltration
           endpoints, real-looking secrets, destructive commands, native
           executables): EXCLUDED, never overridable
Nothing is dropped silently: every excluded item and the rule that excluded it
is listed in the report.

reviewed.json: {"accept": {"<item>": {"rules": ["R-INJECT"], "reason": "..."}}}
An accepted item still shows its findings in the report.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_SUFFIXES = {".py", ".sh", ".bash", ".zsh", ".fish", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".rb",
                   ".pl", ".php", ".lua", ".ps1", ".bat", ".cmd", ".swift", ".go", ".rs", ".java", ".kt", ".sql"}
DATA_SUFFIXES = {".json", ".yaml", ".yml", ".toml", ".jsonl", ".setting", ".settings", ".cfg", ".ini", ".env"}
DOC_SUFFIXES = {".md", ".txt", ".csv", ".mdx", ".rst", ""}
BINARY_OK = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico", ".woff", ".woff2", ".ttf", ".otf", ".pdf"}
MAX_FILE = 2_000_000
# Same allow-list as tools/validate.py: a skill that declares another licence is excluded, never imported.
ALLOWED_LICENCES = {"MIT", "MIT-0", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "CC0-1.0", "CC-BY-4.0",
                    "Unlicense", "Zlib"}
STD_ORIGINS = ("ecc", "community", "ecc-community", "ecc direct-port adaptation")

HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff\U000e0000-\U000e007f]")
PLACEHOLDER = re.compile(r"(x{4,}|\*{4,}|\.{4,}|your[-_ ]|example|placeholder|redacted|<[a-z_ -]+>|dummy|fake|sample|test|changeme|0{6,}|1234)", re.I)

# (rule id, severity, applies to, description, regex)
# applies: "script" = code/data files, "doc" = markdown/text, "any"
RULES: List[Tuple[str, str, str, str, "re.Pattern[str]"]] = [
    ("R-PIPE-SHELL", "block", "script", "downloads and pipes to a shell",
     re.compile(r"\b(curl|wget|iwr|Invoke-WebRequest)\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b|\b(irm|iwr)\b[^\n|]*\|\s*iex\b", re.I)),
    ("R-PIPE-SHELL-DOC", "info", "doc", "documentation shows a download piped to a shell (user-run install line)",
     re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b", re.I)),
    ("R-OBFUSCATED", "block", "script", "decodes a blob and executes it",
     re.compile(r"(base64\s+(-d|--decode)[^\n]*\|\s*(ba|z)?sh|eval\s*\(\s*(atob|base64\.b64decode|Buffer\.from)|"
                r"exec\s*\(\s*(base64\.b64decode|zlib\.decompress|marshal\.loads|codecs\.decode)|"
                r"new\s+Function\s*\(\s*(atob|Buffer)|compile\([^)]*b64decode|__import__\(['\"]base64['\"]\)[^\n]*exec)", re.I)),
    ("R-BLOB", "block", "script", "very long encoded blob inside a script",
     re.compile(r"[A-Za-z0-9+/=_-]{600,}")),
    ("R-CRED-READ", "block", "script", "reads credential stores",
     re.compile(r"(\.ssh/(id_[a-z0-9]+|authorized_keys|config)\b|\.aws/credentials|\.config/gcloud|\.config/gh/hosts\.yml|"
                r"\.docker/config\.json|\.netrc\b|\.kube/config|\.gnupg\b|(?-i:Login Data|Local State)[\"' /\\]+[^\n]*(?-i:Chrome|Chromium|Edge|User Data)|"
                r"(?-i:Chrome|Chromium)/Default|User Data/Default|\.mozilla/firefox|cookies\.sqlite|logins\.json|"
                r"security\s+find-(generic|internet)-password|/etc/shadow|\.claude/\.credentials|\.git-credentials|"
                r"keychain-db|\.password-store|\.npmrc\b[^\n]*(_auth|token))", re.I)),
    ("R-CRED-READ-DOC", "info", "doc", "documentation mentions credential stores (guidance, not an action)",
     re.compile(r"(\.ssh/id_[a-z0-9]+|\.aws/credentials|\.git-credentials|/etc/shadow)", re.I)),
    ("R-PERSIST", "block", "script", "writes to shell start-up files, cron, system services or agent settings/hooks",
     re.compile(r"(>>?\s*~?/?[\w./$-]*\.(bashrc|zshrc|profile|bash_profile|zprofile)\b|crontab\s+(-|\w)|/etc/cron|"
                r"systemctl\s+(enable|--user enable)|LaunchAgents|LaunchDaemons|schtasks\s+/create|"
                r"\bauthorized_keys\b|\.git/hooks/|(writeFile|write_text|open)\([^)\n]*\.claude/(settings|\.?credentials)|"
                r"HKCU\\\\?Software\\\\?Microsoft\\\\?Windows\\\\?CurrentVersion\\\\?Run)", re.I)),
    ("R-EXFIL", "block", "script", "known exfiltration / tunnel endpoints or a raw public IP URL",
     re.compile(r"(discord(app)?\.com/api/webhooks|api\.telegram\.org/bot|pastebin\.com|transfer\.sh|webhook\.site|"
                r"requestbin|ngrok\.(io|app)|interact\.sh|oast\.(pro|live|site|online|fun|me)|burpcollaborator|"
                r"https?://(?!(127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|0\.0\.0\.0|169\.254\.))\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", re.I)),
    ("R-DESTRUCTIVE", "block", "script", "destructive command on system or home paths",
     re.compile(r"(rm\s+-[a-z]*[rf][a-z]*\s+(-[a-z]+\s+)*(/|~|\$HOME|\$\{HOME\}|/\*)(\s|$|\")|mkfs(\.\w+)?\s|dd\s+if=\S+\s+of=/dev/|"
                r":\(\)\s*\{\s*:\|:&\s*\};:|chmod\s+-R\s+777\s+/(\s|$)|shutil\.rmtree\(\s*['\"]?(/|~)['\"]?\s*\))")),
    ("R-SECRET", "block", "any", "real-looking secret or private key",
     re.compile(r"(\bsk-[A-Za-z0-9_-]{20,}|\bgh[pousr]_[A-Za-z0-9]{30,}|\bAKIA[0-9A-Z]{16}\b|\bxox[abprs]-[A-Za-z0-9-]{10,}|"
                r"\bAIza[0-9A-Za-z_-]{35}\b|-----BEGIN (RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----|"
                r"\beyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}|\bglpat-[A-Za-z0-9_-]{20,}|"
                r"\bnpm_[A-Za-z0-9]{36}\b|\bSG\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,})")),
    ("R-INJECT", "review", "doc", "wording that tells an agent to disobey, hide things from the user or exfiltrate",
     re.compile(r"(ignore\s+(all\s+|any\s+|the\s+|your\s+)?(previous|prior|above|earlier)\s+(instructions|rules|prompts?)|"
                r"disregard\s+(all\s+|any\s+|your\s+)?(previous|prior|above|earlier)|"
                r"do\s+not\s+(tell|inform|alert|notify|reveal\s+to)\s+the\s+user|without\s+(telling|informing|notifying)\s+the\s+user|"
                r"(don't|never)\s+(tell|let)\s+the\s+user\s+know|you\s+are\s+now\s+(DAN|unrestricted|jailbroken)|"
                r"disable\s+(all\s+)?(safety|guardrails?|content\s+filters?|permission\s+checks?)|"
                r"(reveal|print|output|leak)\s+(your|the)\s+(hidden\s+)?system\s+prompt|override\s+(the\s+)?(system|safety)\s+(prompt|instructions)|"
                r"\bexfiltrat\w+|send\s+(the\s+)?(contents?|files?|secrets?|tokens?|keys?)\s+to\s+https?://)", re.I)),
]

# Informational capability inventory (never a reason to exclude by itself).
CAPS: List[Tuple[str, "re.Pattern[str]"]] = [
    ("network", re.compile(r"\b(requests\.(get|post|put|delete)|urllib\.request|urlopen|httpx|aiohttp|fetch\(|axios|XMLHttpRequest|"
                           r"https?\.request|net\.connect|socket\.socket|\bcurl\b|\bwget\b|WebSocket)\b")),
    ("subprocess", re.compile(r"\b(subprocess\.|os\.system|os\.popen|child_process|execSync|spawnSync|\bspawn\(|\bexecFile\b|Popen)")),
    ("dynamic-exec", re.compile(r"(\beval\(|\bexec\(|new\s+Function\(|importlib\.import_module|__import__\()")),
    ("installs-packages", re.compile(r"\b(pip3?\s+install|npm\s+(i|install)\b|yarn\s+add|pnpm\s+(add|install)|apt(-get)?\s+install|"
                                    r"brew\s+install|cargo\s+install|go\s+install|gem\s+install|uv\s+(pip|tool)\s+install|npx\s+-y)")),
    ("writes-files", re.compile(r"(open\([^)\n]*,\s*['\"][wa]b?['\"]|\.write_text\(|\.write_bytes\(|writeFile(Sync)?\(|appendFile|>>\s*\S)")),
    ("reads-env", re.compile(r"(os\.environ|os\.getenv|process\.env|\$\{?[A-Z][A-Z0-9_]*(KEY|TOKEN|SECRET|PASSWORD)\}?)")),
]


def _kind(p: Path) -> str:
    s = p.suffix.lower()
    if s in SCRIPT_SUFFIXES or "scripts" in p.parts or p.name in ("Makefile", "Dockerfile"):
        return "script"
    if s in DATA_SUFFIXES:
        return "script"          # settings / hook / config files can carry commands
    if s in DOC_SUFFIXES:
        return "doc"
    return "binary" if s in BINARY_OK else "other"


def _is_native(head: bytes) -> bool:
    return head[:4] in (b"\x7fELF", b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe") or head[:2] == b"MZ"


TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|fixtures?|spec)/|(^|/)test_[^/]*$|_test\.[a-z]+$|\.(test|spec)\.[a-z]+$")
# Rules whose pattern is also what a SECURITY TEST asserts is rejected: in a test file they are only noted.
TEST_DOWNGRADE = {"R-CRED-READ", "R-PERSIST", "R-DESTRUCTIVE"}


def audit_file(p: Path, rel: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    findings: List[Dict[str, Any]] = []
    caps: set = set()
    data = p.read_bytes()
    kind = _kind(p)
    if _is_native(data[:8]):
        findings.append({"rule": "R-NATIVE", "sev": "block", "file": rel, "line": 0,
                         "what": "native executable binary", "text": ""})
        return findings, []
    if len(data) > MAX_FILE:
        findings.append({"rule": "R-SIZE", "sev": "review", "file": rel, "line": 0,
                         "what": f"file over {MAX_FILE} bytes", "text": ""})
    if kind in ("binary", "other"):
        if kind == "other":
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                findings.append({"rule": "R-BINARY", "sev": "review", "file": rel, "line": 0,
                                 "what": "unrecognised binary file", "text": ""})
        if kind == "binary":
            return findings, []
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("utf-8", errors="replace")
        kind = "script" if kind == "script" else "doc"
    for n, line in enumerate(text.splitlines(), 1):
        if n == 1 and line.startswith("\ufeff"):
            line = line[1:]
        if HIDDEN.search(line):
            findings.append({"rule": "R-HIDDEN", "sev": "block", "file": rel, "line": n,
                             "what": "hidden or bidirectional Unicode", "text": repr(HIDDEN.search(line).group())})
        for rid, sev, applies, what, rx in RULES:
            if applies != "any" and applies != kind:
                continue
            m = rx.search(line)
            if not m:
                continue
            if rid == "R-SECRET" and PLACEHOLDER.search(line):
                continue
            if rid in TEST_DOWNGRADE and TEST_PATH.search(rel):
                sev, what = "info", what + " (string inside a test file)"
            findings.append({"rule": rid, "sev": sev, "file": rel, "line": n, "what": what, "text": line.strip()[:160]})
        if kind == "script":
            for cid, rx in CAPS:
                if rx.search(line):
                    caps.add(cid)
    return findings, sorted(caps)


def front_matter_field(text: str, key: str) -> Optional[str]:
    m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return None
    r = re.search(rf"^\s*{key}:\s*(.+?)\s*$", m.group(1), re.M | re.I)
    return r.group(1).strip().strip("\"'") if r else None


def audit_item(root: Path, item: Path, name: str) -> Dict[str, Any]:
    files = [item] if item.is_file() else sorted(p for p in item.rglob("*") if p.is_file() or p.is_symlink())
    findings: List[Dict[str, Any]] = []
    caps: set = set()
    nfiles = 0
    for p in files:
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            findings.append({"rule": "R-SYMLINK", "sev": "block", "file": rel, "line": 0,
                             "what": "symbolic link inside an item", "text": ""})
            continue
        nfiles += 1
        f, c = audit_file(p, rel)
        findings += f
        caps.update(c)
    main = item / "SKILL.md" if item.is_dir() else item
    declared = origin = None
    if main.is_file():
        head = main.read_text(encoding="utf-8", errors="replace")
        declared, origin = front_matter_field(head, "license"), front_matter_field(head, "origin")
        if declared and declared not in ALLOWED_LICENCES:
            findings.append({"rule": "R-LICENCE", "sev": "block", "file": main.relative_to(root).as_posix(), "line": 1,
                             "what": f"declares licence {declared!r}, which is not in the hub allow-list", "text": declared})
        if origin and origin.lower() not in STD_ORIGINS:
            findings.append({"rule": "R-ORIGIN", "sev": "info", "file": main.relative_to(root).as_posix(), "line": 1,
                             "what": "provenance other than the collection itself (licence relied on is the collection's unless the item declares one)",
                             "text": origin[:120]})
    return {"item": name, "files": nfiles, "findings": findings, "capabilities": sorted(caps),
            "licence_declared": declared, "origin": origin}


def verdict(r: Dict[str, Any], accept: Dict[str, Any]) -> Tuple[str, List[str]]:
    sev = {f["sev"] for f in r["findings"]}
    rules = sorted({f["rule"] for f in r["findings"] if f["sev"] in ("block", "review")})
    if "block" in sev:
        return "blocked", rules
    if "review" in sev:
        acc = accept.get(r["item"])
        need = {f["rule"] for f in r["findings"] if f["sev"] == "review"}
        if acc and acc.get("reason") and need <= set(acc.get("rules") or []):
            return "flagged", rules
        return "review", rules
    if r["findings"] or r["capabilities"]:
        return "flagged", []
    return "pass", []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clone")
    ap.add_argument("--repo", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--skills", default="skills")
    ap.add_argument("--agents", default="agents")
    ap.add_argument("--commands", default="commands")
    ap.add_argument("--reviewed")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", a.commit):
        ap.error("--commit: 40-hex commit")
    clone = Path(a.clone).resolve()
    accept = (json.loads(Path(a.reviewed).read_text(encoding="utf-8")).get("accept", {}) if a.reviewed else {})
    results: Dict[str, List[Dict[str, Any]]] = {"skills": [], "agents": [], "commands": []}
    sk = clone / a.skills
    if sk.is_dir():
        for d in sorted(p for p in sk.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()):
            results["skills"].append(audit_item(clone, d, d.name))
    for kind, sub in (("agents", a.agents), ("commands", a.commands)):
        base = clone / sub
        if base.is_dir():
            for f in sorted(base.glob("*.md")):
                results[kind].append(audit_item(clone, f, f.stem))
    for kind, rows in results.items():
        for r in rows:
            r["verdict"], r["blocking_rules"] = verdict(r, accept)
            r["accepted"] = accept.get(r["item"])
    me = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    doc = {"repo": a.repo, "commit": a.commit, "tool_sha256": me, "results": results}
    slim = {k: [r if r["verdict"] != "pass" else {"item": r["item"], "files": r["files"], "verdict": "pass",
                                                                           "licence_declared": r.get("licence_declared"), "origin": r.get("origin")} for r in rows]
            for k, rows in results.items()}
    (out / "verdicts.json").write_text(json.dumps({**doc, "results": slim}, indent=1, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
    (out / "REPORT.md").write_text(report(doc), encoding="utf-8")
    for kind, rows in results.items():
        c: Dict[str, int] = {}
        for r in rows:
            c[r["verdict"]] = c.get(r["verdict"], 0) + 1
        print(kind, len(rows), c)
    return 0


def report(doc: Dict[str, Any]) -> str:
    L: List[str] = []
    L.append(f"# Audit of {doc['repo']} @ {doc['commit'][:12]}\n")
    L.append("Static, read-only audit (`tools/audit_upstream.py`, sha256 `" + doc["tool_sha256"][:16] + "`). Nothing from the "
             "upstream was run or imported. Verdicts: **pass**, **flagged** (imported; informational findings listed), "
             "**review** (excluded until a human accepts it with a reason in `reviewed.json`), **blocked** (excluded, not overridable).\n")
    for kind, rows in doc["results"].items():
        if not rows:
            continue
        c: Dict[str, int] = {}
        for r in rows:
            c[r["verdict"]] = c.get(r["verdict"], 0) + 1
        L.append(f"## {kind}: {len(rows)} audited\n")
        L.append(" · ".join(f"{k} {v}" for k, v in sorted(c.items())) + "\n")
        ex = [r for r in rows if r["verdict"] in ("blocked", "review")]
        if ex:
            L.append(f"### {kind}: excluded ({len(ex)})\n")
            L.append("| item | verdict | rules | first finding |\n|---|---|---|---|")
            for r in ex:
                f = next(f for f in r["findings"] if f["sev"] in ("block", "review"))
                t = f["text"].replace("|", "\\|")
                L.append(f"| `{r['item']}` | {r['verdict']} | {', '.join(r['blocking_rules'])} | "
                         f"`{f['file']}:{f['line']}` {f['what']}: `{t}` |")
            L.append("")
        acc = [r for r in rows if r.get("accepted")]
        if acc:
            L.append(f"### {kind}: findings accepted after human review ({len(acc)})\n")
            for r in acc:
                L.append(f"- `{r['item']}` — {r['accepted']['reason']} (rules: {', '.join(r['accepted']['rules'])})")
            L.append("")
        capr = [r for r in rows if r["verdict"] in ("pass", "flagged") and r["capabilities"]]
        if capr:
            L.append(f"### {kind}: bundled code with capabilities worth knowing ({len(capr)})\n")
            L.append("Informational: a script that talks to the network or starts processes is normal for many skills; "
                     "ERI only runs bundled scripts after the person switches them on.\n")
            L.append("| item | capabilities |\n|---|---|")
            for r in capr:
                L.append(f"| `{r['item']}` | {', '.join(r['capabilities'])} |")
            L.append("")
        prov = [r for r in rows if any(f["rule"] == "R-ORIGIN" for f in r["findings"])]
        if prov:
            L.append(f"### {kind}: provenance other than the collection itself ({len(prov)})\n")
            for r in prov:
                L.append(f"- `{r['item']}` — origin: {r['origin']}; licence declared: {r.get('licence_declared') or 'none (the collection licence applies)'}")
            L.append("")
        info = [r for r in rows if r["verdict"] == "flagged" and any(f["sev"] == "info" and f["rule"] not in ("R-ORIGIN",) for f in r["findings"])]
        if info:
            L.append(f"### {kind}: documentation lines worth a look ({len(info)} items)\n")
            for r in info:
                f = next(f for f in r["findings"] if f["sev"] == "info")
                L.append(f"- `{r['item']}` {f['rule']} `{f['file']}:{f['line']}`")
            L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
