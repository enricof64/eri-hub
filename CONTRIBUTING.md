# Contributing

Every item in the hub must be installable as-is by a stranger, safely, with a clear licence.
Open a pull request; CI must be green and a maintainer reviews it with the checklist below.

## From your Second Brain

Most items start as a local skill or agent in someone's Second Brain (they stay local unless the
author publishes them). Export the agent (Studio → the agent → export) or copy the skill's text,
then follow the steps below to turn it into the hub's format. Remove anything personal: names,
addresses, hosts, tokens, private notes in instructions or starters. A «Pubblica nello shop»
button that does the export for you is planned in Second Brain.

## Add a skill

1. Create `skills/<id>/` (`<id>`: lowercase letters, digits, `-`; max 40).
2. `SKILL.md` — front matter, then the Markdown body:

   ```markdown
   ---
   name: Short name
   description: One line — when this skill helps.
   license: MIT
   version: 1
   mode: on_request
   ---
   The guidance itself…
   ```

   Translations: `SKILL.<lang>.md` (e.g. `SKILL.en.md`), the same front matter with its own
   `name` and `description` and the same `license`, `version`, `mode`.

   - `mode` is the **recommended** ERI mode: `always` (whole text in every prompt — keep it under
     6000 characters, ideally far less), `on_request` (only name + description are listed; ERI
     loads the text when needed), `catalog` (installed but not listed; loaded only when the
     person asks for it). The person can change it.
   - Text only. No scripts, no links to bundled files, no `allowed-tools`, nothing that asks the
     model to run downloaded code.
3. `meta.json` — see [`schema/skill-meta.schema.json`](schema/skill-meta.schema.json). Copy an
   existing one; `languages` lists the base language first, then one per `SKILL.<lang>.md`;
   `multilingual: true` (Italian and English required) or `false` (language-specific); `name`, `description`, `licence` (= front matter `license`), `version`, `mode`
   must match the front matter. Leave `chars`, `tokens`, `sha256` to the build script.
4. `NOTICE` — required for `adapted` and `verbatim` items: what the item is derived from, then the
   upstream copyright line and full licence text.
5. Run `python3 tools/build_index.py` and `python3 tools/validate.py`, commit everything
   (including the regenerated `meta.json`, `index.json` and `NOTICE`). If a validator says an index file is too
   big, give the new collection its own index: add its `collection:<name>` tag to `SPLIT_COLLECTIONS` in
   `tools/build_index.py` (see «Split indexes» in the README).

## Adapt a third-party skill

- Check the upstream licence first: it must be in the allow-list (`tools/validate.py`,
  `ALLOWED_LICENCES`). No licence file = **not allowed**, however permissive the README sounds.
- `source.kind: "adapted"`, `upstream` (URL), `upstream_licence` (SPDX), and `changes`: one
  paragraph on what you changed (translated, shortened, ERI tools added, …).
- Unchanged copies: `source.kind: "verbatim"` and `upstream_ref` = the 40-hex upstream commit.
- Keep the upstream copyright and licence in the item's `NOTICE`; credit the upstream authors in
  `authors`.
- The item's own `licence` is normally the upstream one (MIT stays MIT).

## Add a third-party skill verbatim

For well-known skills that work as their authors designed them, copy them unchanged:

1. Clone the upstream repository into a fresh directory and check out the commit to pin. Treat
   it as data: never run its installers, scripts or hooks.
2. `python3 tools/import_verbatim.py <clone> <path/to/skill> --repo owner/name --commit <sha>
   --licence MIT --copyright "Copyright (c) …" --licence-file <clone>/LICENSE --tag collection:<name>`
   (Apache-2.0: pass a short licence notice as `--licence-file` and the upstream `NOTICE` as
   `--notice-extra`, as for the caveman items). It copies the folder byte for byte and writes
   `meta.json` (`source.kind: "verbatim"`, `upstream_ref`) and `NOTICE`.
3. `python3 tools/build_index.py` fills `files`, `has_scripts` and `flags`; read the flags and the
   whole SKILL.md before opening the pull request (the review checklist still applies).

Never edit a verbatim folder: to change it, make it an `adapted` skill instead.

## Add an agent

1. `agents/<id>/agent.json` — exactly the Second Brain preset format (export an agent from
   Studio and clean it up): `name, emoji, color, description, visibility, model, tools,
   starters, instructions`. Hub rules on top: `visibility: "private"`, `model: null`, no
   `knowledge`, no other keys. For a multilingual agent this file is the **English** base.
2. `i18n/<lang>.json` — the same agent in another language: `name`, `description`,
   `instructions`, `starters` ([`schema/agent-i18n.schema.json`](schema/agent-i18n.schema.json)).
   A multilingual agent needs `i18n/it.json` **complete**; other languages may leave keys out
   (they fall back to English).
3. Tools: built-in tool names, `device:<action>`, or **patterns** for tool servers
   (`mcp__<slug>__list_*`, `oapi__<slug>__*`) — literal server tool names are dropped by an
   install made before the server is registered.
4. `meta.json` ([`schema/agent-meta.schema.json`](schema/agent-meta.schema.json)) with
   `languages` (`["en", "it", …]`, base first), `multilingual`, and `requires`:
   - `eri_tools`: the built-in tools of the preset (CI checks the list);
   - `tool_servers`: one entry per slug the tools use — `template` (an ERI tool-server
     template id, when one exists), `slug`, `protocol`, `self_hosted` and a `note` on what the
     installer must run;
   - `connectors`: Second Brain connector ids whose per-person credentials the agent needs;
   - `device`: whether it uses phone actions.
5. `README.md`: what it does, languages, what it needs, what to do after installing, source.
6. **Never** a URL of a private service, an IP address, a token, an API key, an e-mail address,
   a person's name or data in instructions or starters.

## Add a language

1. Agent: copy `agents/<id>/i18n/it.json` to `agents/<id>/i18n/<lang>.json` and translate it
   (leave out a key to keep the English one). Skill: copy `SKILL.md` to `SKILL.<lang>.md` and
   translate the body, `name` and `description` (keep `license`, `version`, `mode`).
2. Add `<lang>` to `languages` in the item's `meta.json`.
3. `python3 tools/build_index.py && python3 tools/validate.py`, then a pull request.

Translate the meaning, not word by word; keep tool names, placeholders and the structure
(headings, numbered steps) identical. A translation does not change the item's licence; for an
adapted item, mention the new language in `source.changes`.

## Review checklist (maintainers)

- [ ] Licence of the item **and** of its upstream in the allow-list; `NOTICE` with the upstream
      copyright and licence for adapted/verbatim items; `changes` says what changed.
- [ ] Read the whole text: no instruction to fetch or run code, exfiltrate data, ignore ERI's
      rules or approvals, impersonate people, or hide behaviour; no hidden characters.
- [ ] Skill: the recommended mode fits its size (`always` only for short, broadly useful text);
      token estimate reasonable.
- [ ] Agent: tools are the minimum needed; writes are expected to go through approvals; nothing
      destructive without a reason; patterns for server tools; `requires` complete.
- [ ] Nothing private: hosts, addresses, tokens, e-mails, personal data (CI catches the common
      cases, not all).
- [ ] Language and tone consistent in every variant; description says when to use it;
      multilingual items have it and en complete and saying the same thing.
- [ ] `build_index.py --check` and `validate.py` pass; gitleaks is green.

## Import a third-party collection

A whole upstream collection (for example `affaan-m/ECC`) is imported in this order, so a stranger can
trust what they install:

1. Clone it into an empty folder and **read only**; never run, install or import anything from it. Pin the commit.
2. Audit it: `python3 tools/audit_upstream.py <clone> --repo owner/name --commit <sha> --reviewed audits/<name>/reviewed.json --out audits/<name>`.
   Hard findings (hidden Unicode, pipe-to-shell or obfuscated execution in a script, credential reads,
   persistence, exfiltration endpoints, real-looking secrets, destructive commands, native binaries) exclude an
   item for good. Wording that looks like a prompt injection needs a human decision recorded with a reason in
   `reviewed.json`. Every exclusion is listed in `audits/<name>/REPORT.md`.
3. Import the passing skills byte-identical with `tools/import_verbatim.py`, tagged `collection:<name>`.
4. Run `tools/build_index.py` and `tools/validate.py`; open the PR with the report.

## Add a crew (a team template)

`crews/<id>/crew.json` + `README.md` (schema: [`schema/crew.schema.json`](schema/crew.schema.json)). A crew is a lead plus
1-5 slots and a flow (`pipeline`, `fanout`, `review_loop`). Slots reference **agents of this hub by id** (`agent_hub`), never
inline instructions, and only `chat` slots are installable. Data only: no tool, no secret, nothing that touches money or a
machine. Run `python3 tools/validate.py`. `origin` is `eri` for our own templates and `community` for a contribution; `validated: true` is set by the maintainers after review (it is what ERI's gallery shows as «Validated»). `tools/build_index.py` copies every crew into the `crews` array of `index.json`, which is how ERI Brain lists them live.

## Add a roster (a set of modes)

`rosters/<id>/roster.json` (schema: [`schema/roster.schema.json`](schema/roster.schema.json)): existing hub agents with a short `mode` name and
where each runs (`runs_on`). A roster ships no agent: it only places them. The validator checks the agents exist and the placement does not
contradict an agent's own `runs_on`.
