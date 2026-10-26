# Second Brain Hub

> **IT —** Il «negozio» di Second Brain / ERI: skill e agenti pronti da installare, ognuno con la
> sua licenza, la sua fonte e il suo hash. Le skill sono solo testo (mai eseguite); gli agenti non
> contengono mai segreti né indirizzi: dichiarano di quali server di strumenti e collegamenti hanno
> bisogno e li chiedono a chi li installa.

Ready-to-install **skills** and **agent presets** for [Second Brain](https://github.com/EnricoFerrero64/second-brain)'s
assistant, ERI. Every item is reviewed, licensed, attributed and hashed; `index.json` lists them
all for the installer.

| | What it is | Installed as |
|---|---|---|
| **Skill** | `skills/<id>/SKILL.md` (+ `SKILL.<lang>.md`) — text-only guidance in the Agent Skills format (front matter + Markdown) that changes *how* ERI works | an ERI skill (Studio → Skill), mode `always` / `on_request` / `catalog` |
| **Agent** | `agents/<id>/agent.json` (+ `i18n/<lang>.json`) — a Second Brain agent preset (name, emoji, instructions, tool list, starters) | a private agent (Studio → Modelli e preset) |

## Contents

| Skill | Mode | Languages | Licence | Notes |
|---|---|---|---|---|
| [`adhd-focus`](skills/adhd-focus) — ADHD / focus mode | always | it, en | MIT | ERI's adaptation of [ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd); the Italian text is ERI's built-in skill |
| [`docker-unraid`](skills/docker-unraid) — Docker on Unraid | on_request | en, it | MIT | original: Compose Manager layout, backups, in-place edits of bind-mounted files, restart vs recreate, rollback |
| [`android-emulator`](skills/android-emulator) — Android emulator, headless | on_request | en, it | MIT | original: Gradle in an SDK container, headless emulator, adb, instrumentation tests, screenshots of screens and widgets, logcat, R8 crashes |

| Agent | Needs | Languages | Licence |
|---|---|---|---|
| [`research`](agents/research) 🔎 Researcher | built-in tools only | en, it | MIT |
| [`tutor`](agents/tutor) 🎓 Tutor | built-in tools only | en, it | MIT |
| [`docs-expert`](agents/docs-expert) 📚 Document expert | built-in tools only (+ your reference documents) | en, it | MIT |
| [`eri-tarot`](agents/eri-tarot) 🔮 ERI Tarot | **a self-hosted Tarot server** (bring your own; tool server template `eri-tarot`) | en, it | MIT |

### Third-party skills (verbatim, mode `catalog`)

Well-known skill collections, copied **verbatim**: each folder is byte-identical to upstream at a
pinned commit (SKILL.md plus its references, scripts and assets), with the upstream licence and
a hub `NOTICE`. They are recommended in `catalog` mode: installed but not listed in ERI's prompt,
loaded when the person asks.

| Collection | Licence | Commit | Skills |
|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | MIT | `bb92a77` | brainstorming, diagnosing-superpowers, dispatching-parallel-agents, executing-plans, finishing-a-development-branch, receiving-code-review, requesting-code-review, subagent-driven-development, systematic-debugging, test-driven-development, using-git-worktrees, using-superpowers, verification-before-completion, writing-plans, writing-skills |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | MIT | `2961b52` | ponytail, ponytail-audit, ponytail-debt, ponytail-gain, ponytail-help, ponytail-review |
| [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | Apache-2.0 | `d262ab3` | caveman, ultracave, megacave, caveman-commit, caveman-review, caveman-help, investigate-first, lean-build, migration, safe-refactor, surgical-patch, verify-and-stop |
| [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | MIT | `11b08ea` | diagram-design |

### Third-party skills for craft work (mode `on_request`)

Widely used skills for design, Android, iOS, web and Python work, so ERI lists them and loads one
when the task needs it. Verbatim folders follow the same rules as above; the two adapted ones are
text-only.

| Area | Skill | Source | Licence | Commit |
|---|---|---|---|---|
| UI design | frontend-design | [anthropics/skills](https://github.com/anthropics/skills) (verbatim) | Apache-2.0 | `dbd4588` |
| UI review | web-interface-guidelines | [vercel-labs/web-interface-guidelines](https://github.com/vercel-labs/web-interface-guidelines) (adapted) | MIT | `434b7f9` |
| Web frontend | frontend-ui-engineering | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) (verbatim) | MIT | `aeac41d` |
| Android | jetpack-compose-performance, glance-canonical-layouts, agp-9-upgrade, testing-setup, edge-to-edge | [android/skills](https://github.com/android/skills) (verbatim) | Apache-2.0 | `4ebabf2` |
| Android | r8-keep-rules | [android/skills](https://github.com/android/skills) r8-analyzer (adapted) | Apache-2.0 | `4ebabf2` |
| iOS | swiftui-pro, swiftdata-pro, swift-testing-pro | [twostraws](https://github.com/twostraws) SwiftUI / SwiftData / Swift-Testing Agent Skills (verbatim) | MIT | `f2920b6`, `8051f17`, `8a93db5` |
| Python APIs | fastapi-templates, python-testing-patterns | [wshobson/agents](https://github.com/wshobson/agents) (verbatim) | MIT | `0874a27` |
| Git / PR | git-workflow-and-versioning | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) (verbatim) | MIT | `aeac41d` |
| Security | security-and-hardening | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) (verbatim) | MIT | `aeac41d` |

Caveman skills that need its CLI, cloud, hooks or sub-agents (cavecrew, caveman-compress,
caveman-discover, caveman-evidence-review, caveman-explore, caveman-learn, caveman-manage,
caveman-optimize, caveman-setup, caveman-stats) are not included. Other collections under
evaluation: [CANDIDATES.md](CANDIDATES.md).

**ERI chat uses the text only** (the SKILL.md body); bundled `references/`, `scripts/` and
`assets/` are never fetched or run there. **ERI Code** (the sandboxed coding agent) may use the
bundled files, as the upstream authors designed them. Each skill's index entry says what is
bundled (`bundle`; the per-file list with sha256 is in the skill's `meta.json`), whether it has scripts (`has_scripts`) and anything the installer
should show (`flags`, e.g. `bundled_files`, `multiline_front_matter`, or `too_long_for_eri` when
a body is over ERI's 40000-character limit — none today; the longest, subagent-driven-development,
is 32215).

## Languages

Same philosophy as Second Brain: an item is written once and ships one text per language; the
person's language picks the variant.

- **Multilingual** (`"multilingual": true` in `meta.json`) — meant for everyone. It must ship
  **Italian and English complete**; anyone can add another language by adding one file.
  - Agents: `agent.json` is the English base; `i18n/<lang>.json` holds `name`, `description`,
    `instructions`, `starters` in another language. Keys left out fall back to English. Tools,
    emoji and colour are shared.
  - Skills: `SKILL.md` is the base (its language is the first of `languages`);
    `SKILL.<lang>.md` is a complete translation with its own `name` and `description` and the
    same `license`, `version`, `mode`.
- **Language-specific** (`"multilingual": false`) — e.g. a skill about Italian bureaucracy:
  shipped only in the languages listed, offered as-is.

`languages` lists every language the item ships; the **first** is the base file's language.
Installer rule: the person's language if listed, else English, else the base.

## How Second Brain installs from the hub

1. **Index.** The installer reads `index.json` at a pinned commit
   (`https://raw.githubusercontent.com/EnricoFerrero64/second-brain-hub/<commit>/index.json`).
2. **Review.** For the chosen item it downloads the file(s) of the person's language
   (`variants[<lang>]`, falling back as above; an agent variant is merged over the English base)
   at the same commit and shows the person the **whole text**, licence, source and sha256 before
   anything is stored.
3. **Verify.** It stores only what was reviewed: each downloaded file must hash to its
   `variants[<lang>].sha256` (skills: the body hash ERI already uses for imports; agents: the
   file bytes).
   An agent becomes one Second Brain preset: `agent.json` + `"lang": <first of languages>` +
   `"i18n": {<lang>: <i18n/<lang>.json>, …}` — the format brain-assist installs in the caller's
   language and can switch later.
4. **Requirements (agents).** It shows `requires`: built-in tools, tool servers by template id,
   connectors, phone actions. Missing ones are flagged; the person registers them with **their
   own** hosts and credentials. Literal tools the person does not have are dropped
   (`unmapped_tools`); patterns stay.
5. **No background updates.** Updates are manual: a new commit, a new review, a new hash.

Skills can also be imported without the index: the layout `skills/<id>/SKILL.md` is the one
ERI's collection import (Studio → Skill → import a GitHub repository) already discovers, and each
`SKILL.md` carries its own `license` and `version` in the front matter.

### Index format (`index.json`, version 1)

Generated by `tools/build_index.py` from the items' `meta.json`; schema in
[`schema/index.schema.json`](schema/index.schema.json). Deterministic (no timestamps): CI fails
if it is stale.

```jsonc
{
  "format": "second-brain-hub/index",
  "version": 1,
  "repo": "EnricoFerrero64/second-brain-hub",
  "skills": [{
    "id": "adhd-focus",                 // = folder name, [a-z0-9-], max 40
    "name": "…", "description": "…",
    "languages": ["it", "en"],          // first = language of SKILL.md
    "multilingual": true,               // false = language-specific
    "mode": "always",                   // recommended ERI mode: always | on_request | catalog
    "version": "1",
    "licence": "MIT",                   // SPDX, in the hub's allow-list
    "source": {                         // original | adapted | verbatim
      "kind": "adapted",
      "upstream": "https://github.com/…", "upstream_licence": "MIT",
      "changes": "what was changed"     // adapted: required; verbatim: "upstream_ref" (commit) instead
    },
    "authors": ["…"], "tags": ["focus"],
    "chars": 1234, "tokens": 309,       // body length; tokens = ceil(chars / 4), as ERI estimates
    "sha256": "…",                      // sha256 of the SKILL.md body (front matter removed, CRLF→LF, stripped)
    "bundle": { "files": 1, "bytes": 1650 },   // folder size without the hub files
    "meta": "skills/adhd-focus/meta.json",     // full file list there: [{path, bytes, sha256}]
    "has_scripts": false,               // bundled scripts/executables (ERI Code only, never run by ERI chat)
    "flags": [],                        // too_long_for_eri, too_long_for_always, bundled_files, declares_tools,
                                        // multiline_front_matter, shell_pipe, email, private_address, hidden_chars
    "path": "skills/adhd-focus/SKILL.md",  // base file (= variants[languages[0]])
    "variants": {
      "it": { "path": "skills/adhd-focus/SKILL.md",    "sha256": "…", "name": "…", "description": "…" },
      "en": { "path": "skills/adhd-focus/SKILL.en.md", "sha256": "…", "name": "…", "description": "…" }
    },
    "notice": "skills/adhd-focus/NOTICE" // when the item has one
  }],
  "agents": [{
    "id": "eri-tarot", "name": "…", "emoji": "🔮", "description": "…",
    "languages": ["en", "it"], "multilingual": true,   // agents: base agent.json is English
    "version": "1", "licence": "MIT", "source": { "kind": "original" },
    "authors": ["…"], "tags": ["…"],
    "sha256": "…",                      // sha256 of agent.json bytes
    "path": "agents/eri-tarot/agent.json",
    "variants": {
      "en": { "path": "agents/eri-tarot/agent.json",   "sha256": "…", "name": "…", "description": "…" },
      "it": { "path": "agents/eri-tarot/i18n/it.json", "sha256": "…", "name": "…", "description": "…" }
    },
    "requires": {
      "eri_tools": ["ask_user"],        // built-in tools the preset lists
      "tool_servers": [{ "template": "eri-tarot", "slug": "tarot", "protocol": "mcp",
                         "self_hosted": true, "note": "…" }],
      "connectors": [],                 // Second Brain connector ids (per-person credentials)
      "device": false                   // true = uses phone actions (device:…)
    }
  }]
}
```

Clients must ignore unknown keys; a breaking change bumps `version`.

## Safety model

- **Skills are text, never code — in ERI chat.** A skill written for the hub has only `SKILL.md`
  and its `SKILL.<lang>.md` translations (plus `meta.json`, `NOTICE`, `README.md`): no scripts,
  references or assets, and no `allowed-tools`. A **verbatim third-party** skill keeps its
  upstream folder as is; ERI chat still reads only the SKILL.md text, the bundled files are
  listed with their sha256 for ERI Code, and `has_scripts`/`flags` tell the installer what is
  there. ERI puts
  non-built-in skills inside its untrusted-content wrapper: a skill guides style and method, it
  grants no tool, permission or approval.
- **Agents ship no secrets and no hosts.** `agent.json` is exactly the Second Brain preset format
  (`visibility: private`, `model: null`, no knowledge files). Tool servers and connectors are
  *declared* in `meta.json` → `requires`; the installer supplies URLs and credentials when
  registering them. Write tools still go through ERI's approvals.
- **CI on every push and pull request:** JSON schemas, hashes and token estimates recomputed,
  `index.json` and `NOTICE` regenerated and compared, licence allow-list, source and NOTICE for
  derived items, no secrets (gitleaks over the whole history), and forbidden content — private
  domains and LAN addresses, e-mail addresses, tokens, hidden Unicode characters, piping a download into a shell.
  In verbatim upstream files these are not refused but reported in the item's `flags`
  (`shell_pipe`, `email`, `private_address`, `hidden_chars`) so the installer shows them; the
  hub's own files and gitleaks still apply everywhere.
- **Hash-pinned install.** What the person reviewed is what gets stored (see above).

## Publishing from your Second Brain

Skills and agents people write in Second Brain **stay local** (personal, or install-wide for an
administrator). The hub is **opt-in publishing**: nothing leaves an installation unless its author
decides to share it.

Today, by hand:

1. Export it — an agent: Studio → the agent → export (the preset JSON); a skill: Studio →
   Skill → open it and copy the text.
2. Turn it into the hub's folder format: `agents/<id>/agent.json` (strip anything personal;
   `visibility: "private"`, `model: null`, no knowledge) + `meta.json` + `README.md`, or
   `skills/<id>/SKILL.md` + `meta.json`. Add the Italian/English variant if it is multilingual.
3. Run `tools/build_index.py` and `tools/validate.py`, open a pull request (see
   [CONTRIBUTING.md](CONTRIBUTING.md)).

Follow-up (not built yet): a **«Pubblica nello shop»** button in Second Brain's Studio that
exports a local skill or agent straight into this format (`meta.json` + `SKILL.md` / `agent.json`,
languages, licence and source asked in the dialog, private data warned about) and opens the pull
request for review.

## Licensing

- The hub's own code and documentation: [MIT](LICENSE).
- **Each item keeps its own licence** (recorded in `meta.json`, the SKILL.md front matter and
  `index.json`) and its upstream attribution in a per-item `NOTICE`; the root [NOTICE](NOTICE)
  collects them (generated).
- Apache-2.0 items keep the upstream NOTICE in theirs; the licence text is in
  [LICENSES/Apache-2.0.txt](LICENSES/Apache-2.0.txt). Trademarks (e.g. «Caveman») are used only to
  name the upstream project.
- **No item without a compatible licence.** Allowed today: permissive and attribution-only
  licences (MIT, MIT-0, Apache-2.0, BSD-2/3-Clause, ISC, 0BSD, CC0-1.0, CC-BY-4.0, Unlicense,
  Zlib). No licence, non-commercial or copyleft → not accepted.
- **Adapted items say what changed** (`source.changes`); verbatim copies pin the upstream commit
  (`source.upstream_ref`).

## Working on the hub

```sh
pip install -r tools/requirements.txt
python3 tools/build_index.py      # recompute hashes, index.json, NOTICE
python3 tools/validate.py         # what CI checks
```

See [CONTRIBUTING.md](CONTRIBUTING.md) to add or adapt a skill or an agent.
