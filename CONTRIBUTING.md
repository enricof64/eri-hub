# Contributing

Every item in the hub must be installable as-is by a stranger, safely, with a clear licence.
Open a pull request; CI must be green and a maintainer reviews it with the checklist below.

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

   - `mode` is the **recommended** ERI mode: `always` (whole text in every prompt — keep it under
     6000 characters, ideally far less), `on_request` (only name + description are listed; ERI
     loads the text when needed), `catalog` (installed but not listed; loaded only when the
     person asks for it). The person can change it.
   - Text only. No scripts, no links to bundled files, no `allowed-tools`, nothing that asks the
     model to run downloaded code.
3. `meta.json` — see [`schema/skill-meta.schema.json`](schema/skill-meta.schema.json). Copy an
   existing one; `name`, `description`, `licence` (= front matter `license`), `version`, `mode`
   must match the front matter. Leave `chars`, `tokens`, `sha256` to the build script.
4. `NOTICE` — required for `adapted` and `verbatim` items: what the item is derived from, then the
   upstream copyright line and full licence text.
5. Run `python3 tools/build_index.py` and `python3 tools/validate.py`, commit everything
   (including the regenerated `meta.json`, `index.json` and `NOTICE`).

## Adapt a third-party skill

- Check the upstream licence first: it must be in the allow-list (`tools/validate.py`,
  `ALLOWED_LICENCES`). No licence file = **not allowed**, however permissive the README sounds.
- `source.kind: "adapted"`, `upstream` (URL), `upstream_licence` (SPDX), and `changes`: one
  paragraph on what you changed (translated, shortened, ERI tools added, …).
- Unchanged copies: `source.kind: "verbatim"` and `upstream_ref` = the 40-hex upstream commit.
- Keep the upstream copyright and licence in the item's `NOTICE`; credit the upstream authors in
  `authors`.
- The item's own `licence` is normally the upstream one (MIT stays MIT).

## Add an agent

1. `agents/<id>/agent.json` — exactly the Second Brain preset format (export an agent from
   Studio and clean it up): `name, emoji, color, description, visibility, model, tools,
   starters, instructions`. Hub rules on top: `visibility: "private"`, `model: null`, no
   `knowledge`, no other keys.
2. Tools: built-in tool names, `device:<action>`, or **patterns** for tool servers
   (`mcp__<slug>__list_*`, `oapi__<slug>__*`) — literal server tool names are dropped by an
   install made before the server is registered.
3. `meta.json` ([`schema/agent-meta.schema.json`](schema/agent-meta.schema.json)) with
   `requires`:
   - `eri_tools`: the built-in tools of the preset (CI checks the list);
   - `tool_servers`: one entry per slug the tools use — `template` (an ERI tool-server
     template id, when one exists), `slug`, `protocol`, `self_hosted` and a `note` on what the
     installer must run;
   - `connectors`: Second Brain connector ids whose per-person credentials the agent needs;
   - `device`: whether it uses phone actions.
4. `README.md`: what it does, language, what it needs, what to do after installing, source.
5. **Never** a URL of a private service, an IP address, a token, an API key, an e-mail address,
   a person's name or data in instructions or starters.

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
- [ ] Language and tone consistent; description says when to use it.
- [ ] `build_index.py --check` and `validate.py` pass; gitleaks is green.
