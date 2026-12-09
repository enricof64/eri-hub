# ECC in the hub: what came in, what did not, and what could become a default

Source: [affaan-m/ECC](https://github.com/affaan-m/ECC) (MIT) at commit `4adeee6`. The hub is public and for everyone, so the
import is broad: every language, every domain. Nothing from ECC was run; everything was read as text.

## What is in the hub

| | Audited | Imported | Excluded |
|---|---|---|---|
| Skills | 328 | 327, byte-identical folders (`collection:ecc`) | 1: `osint-investigation` declares CC-BY-SA-4.0 (share-alike is not in the hub allow-list) |
| Agents | 72 | 72, converted to presets | 0 |
| Commands | 99 | 99, byte-identical files stored as `on_request` skills `cmd-<name>` (`collection:ecc-commands`) | 0 |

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

- `index.json` is about 900 KB (it was 109 KB). ERI fetches it with `web.fetch` (2 MB cap; `SKILLS_HUB_INDEX_MAX_BYTES`, default 1.9 MB), and
  the validator's cap is 1 MB **per index file**. The commands were the first collection to get its own index file; any further big
  collection does the same (`SPLIT_COLLECTIONS` in `tools/build_index.py`).
- ERI's collection preview lists at most `SKILLS_COLLECTION_MAX` (default 200) skills and asks the person to filter by words or tags
  beyond that. With 381 skills the hub is browsed through the tags (`collection:ecc`, `python`, `healthcare`, `network`…). A follow-up on the
  ERI side (paging, or a per-collection index) would make this nicer. Not done here.

## Slash commands (99): imported as `on_request` skills

An ECC command is a Markdown prompt with a one-line `description` and sometimes `argument-hint`; two use `allowed-tools`. Many repeat what
a skill already says (`/tdd`, `/code-review`), many are tied to Claude Code paths (`~/.claude/session-data/`). ERI has no slash-command
feature of its own, and the hub has no `command` kind, so the cheapest honest representation was used (option 2 of the earlier assessment):

- Each command is the skill `cmd-<name>` (the prefix avoids clashes such as the existing `plan-canvas` skill). `skills/cmd-<name>/SKILL.md`
  is the upstream `commands/<name>.md`, **byte for byte** (checked: 99 of 99), pinned to commit `4adeee6`; the hub adds only `meta.json`
  and `NOTICE`. Recommended mode `on_request`; ERI offers it like any skill. No schema change, no new kind.
- **Audit:** the same `tools/audit_upstream.py` run (it already read the 99 command files): 99 pass, 0 flagged, 0 excluded. The text
  also contains instructions to run shell tools and, in a few, `node -e` snippets for the ECC plugin; the hub never runs any of it, and
  in ERI such steps happen only where an agent has those tools and its approvals apply.
- **What a command needs is a hint, not a promise:** upstream declares nothing, so `audits/ecc/import_commands.py` scans the text and writes
  `needs:*` tags (`needs:ecc-runtime`, `needs:ccg-workflow`, `needs:claude-code`, `needs:git`, `needs:shell`, `needs:mcp`); the README lists
  them in a *Needs* column. 13 want the ECC plugin or CLI, 6 want the external `ccg-workflow` runtime (they say so themselves), 47 name
  Claude Code only paths or tools. Nothing was dropped for that: they are text, and the hint tells the person before installing.
- **Index:** the 99 entries pushed `index.json` to 1.07 MB, so the commands got their own index file (`index-ecc-commands.json`, 169 KB)
  and `index.json` (903 KB, unchanged apart from a `more` list) points at it. Old ERI servers ignore `more` and see exactly what they saw
  before; ERI servers that follow `more` see the commands too (small ERI change, separate PR).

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
