# ECC in the hub: what came in, what did not, and what could become a default

Source: [affaan-m/ECC](https://github.com/affaan-m/ECC) (MIT) at commit `4adeee6`. The hub is public and for everyone, so the
import is broad: every language, every domain. Nothing from ECC was run; everything was read as text.

## What is in the hub

| | Audited | Imported | Excluded |
|---|---|---|---|
| Skills | 328 | 327, byte-identical folders (`collection:ecc`) | 1: `osint-investigation` declares CC-BY-SA-4.0 (share-alike is not in the hub allow-list) |
| Agents | 72 | 72, converted to presets | 0 |
| Commands | 99 | 0 (see below) | not imported yet |

- **How it was checked:** `tools/audit_upstream.py` (reproducible, read-only). Hard rules exclude an item for good: hidden Unicode,
  pipe-to-shell or obfuscated execution in a script, credential-store reads, persistence (shell start-up files, cron, agent settings,
  git hooks), exfiltration endpoints, real-looking secrets, destructive commands, native binaries, a licence outside the allow-list.
  Result on ECC: no hard finding except the licence above. 14 wordings that look like prompt injection (`ignore previous instructions`,
  `exfiltrate`) were read one by one: all are defensive rules or tables of what a scan looks for; each is accepted with a written reason
  in `audits/ecc/reviewed.json`. Test files that assert a dangerous command is rejected (`skill-comply`) are noted, not blocked.
- **What the audit cannot do:** it is a static pattern check plus a human read of the matches; it does not prove a script is safe. 17
  skills ship code with capabilities worth knowing (network, subprocess, writes, package installs); they are listed in
  `audits/ecc/REPORT.md`, and ERI runs bundled scripts only after the person switches them on.
- **Licences:** MIT for the collection; 8 logistics skills declare Apache-2.0 themselves and keep it (their NOTICE carries both
  texts); one skill folder carries its own MIT file (another author) and keeps it. Ten skills state a provenance other than ECC
  (listed in the report); none of them declares a licence of its own, so the collection licence is the one relied on.
- **Agents:** the Claude Code subagent file becomes a Second Brain preset. Instructions = the original body unchanged (checked: 72 of 72
  identical). Claude Code's file and shell tools (Read, Grep, Glob, Bash, Write, Edit) have no counterpart in a preset and are not carried
  over: these agents work on text you paste or attach (in ERI Code, a project agent with file tools would be the better home).
  `WebSearch`/`WebFetch` map to `web_search`/`read_url`; MCP tools stay and declare their server. Emoji, colour and starters are hub
  additions. Three descriptions are over 300 characters and are cut in the preset (the full text is in each README).

## Things to know about scale

- `index.json` is now about 900 KB (it was 109 KB). ERI fetches it with `web.fetch` (2 MB cap), so it works, but the validator's cap went
  from 128 KiB to 1 MB (that figure was the single-`SKILL.md` limit) and only about 100 KB of headroom is left: the next collection needs
  one index per collection (ERI already reads an index from any folder that has an `index.json` at its top).
- ERI's collection preview lists at most `SKILLS_COLLECTION_MAX` (default 200) skills and asks the person to filter by words or tags
  beyond that. With 381 skills the hub is browsed through the tags (`collection:ecc`, `python`, `healthcare`, `network`…). A follow-up on the
  ERI side (paging, or a per-collection index) would make this nicer. Not done here.

## Slash commands (99): assessment, nothing invented

An ECC command is a Markdown prompt with a one-line `description` and sometimes `argument-hint`; two use `allowed-tools`. Many repeat what a
skill already says (`/tdd`, `/code-review`), many are tied to Claude Code paths (`~/.claude/session-data/`). Options, cheapest first:
1. Do not import them; the matching skills are already in the hub. (Recommended now.)
2. Import the useful ones as `on_request` skills whose description says when to use them; no new kind, no schema change.
3. A new item kind `command` (installed as an ERI slash command): needs an ERI feature first.

## Ideas worth taking: built-in ERI defaults vs hub-only

Proposal only; no ERI code was changed. Evidence level is stated: «read» means I read the skill text, nothing was run or measured by us.

| Idea (ECC source) | Proposal | Why |
|---|---|---|
| Compact at logical boundaries, with a context-size signal (`strategic-compact`, read) | **Default** (a suggestion, never automatic) | Feeds the context-compression work (SPEC §34): offer to condense after exploration or a finished milestone, and re-offer every N tokens |
| Instincts with confidence 0.3–0.9, project scope, promotion to global when seen in 2+ projects (`continuous-learning-v2`, read) | **Default**, inside `learn.py` | We already have lessons (SPEC §159); confidence and promotion rules are the missing part |
| Save and resume a session as a portable file (`/save-session`, `/resume-session`, read) | **Default** in ERI Code | It is the «Riprendi in…» idea of `docs/design/2026-12-08-lessons-and-session-handoff.md` |
| Open-source pipeline: forker → sanitizer → packager (3 agents + `opensource-pipeline`, read) | **Hub-only** now; a **default** ERI Code release check later | Needs file tools; the sanitizer's 20+ patterns are a good checklist for any go-public |
| Silent-failure hunter, rag-pipeline reviewer, agent evaluator (agents, read) | **Hub-only** | Useful, narrow |
| Fact-forcing gate that blocks the first edit until facts are shown (`gateguard`, read; its +2.25 points are the author's own A/B) | **Hub-only, opt-in** | Hostile to normal use; worth an optional «strict» mode for ERI Code only after we measure it |
| `hookify` / `conversation-analyzer`: turn repeated corrections into rules (read) | **Hub-only**; for ERI the equivalent is learning from feedback in `learn.py` | It writes Claude Code hook files |
| Chief-of-staff mail triage in 4 tiers (agent, read) | **Hub-only** | ERI already has its own mail agent; useful as a reference prompt |
| Language, framework and domain skills (the 327) | **Hub-only** | The point of the hub |
