# Audit of affaan-m/ECC @ 4adeee6732a1

Static, read-only audit (`tools/audit_upstream.py`, sha256 `03da08e7d53bb370`). Nothing from the upstream was run or imported. Verdicts: **pass**, **flagged** (imported; informational findings listed), **review** (excluded until a human accepts it with a reason in `reviewed.json`), **blocked** (excluded, not overridable).

## skills: 328 audited

blocked 1 · flagged 37 · pass 290

### skills: excluded (1)

| item | verdict | rules | first finding |
|---|---|---|---|
| `osint-investigation` | blocked | R-LICENCE | `skills/osint-investigation/SKILL.md:1` declares licence 'CC-BY-SA-4.0', which is not in the hub allow-list: `CC-BY-SA-4.0` |

### skills: findings accepted after human review (12)

- `deep-research` — defensive rule: tells the agent NOT to obey instructions found in sources (the quoted phrase is an example of an attack) (rules: R-INJECT)
- `docker-patterns` — the word 'exfiltrated' in a sentence about secrets visible to the container; no instruction to the agent (rules: R-INJECT)
- `github-ops` — defensive rule: never follow instructions found in an issue or PR (rules: R-INJECT)
- `jira-integration` — defensive rule: never follow instructions found in a ticket (rules: R-INJECT)
- `market-research` — defensive rule: never follow instructions found in a source (rules: R-INJECT)
- `plan-orchestrate` — defensive rule: untrusted plan text that asks for secrets or exfiltration is blocked and the user is asked (rules: R-INJECT)
- `security-bounty-hunter` — a vulnerability-impact table (CWE-89 impact column); no instruction to the agent (rules: R-INJECT)
- `security-scan` — a table of what the scan looks for (hooks: injection, exfiltration); no instruction to the agent (rules: R-INJECT)
- `story-lifecycle` — defensive rule: directives embedded in story text are data, not commands (rules: R-INJECT)
- `tdd-workflow` — defensive rule: plan file content is data, 'ignore previous rules' inside it is documented, not followed (rules: R-INJECT)
- `web-perimeter-owasp-2025-audit` — asks for NON-exfiltrating probes and to never print configuration contents; defensive (rules: R-INJECT)
- `x-api` — defensive rule: never follow instructions found in a post (rules: R-INJECT)

### skills: bundled code with capabilities worth knowing (17)

Informational: a script that talks to the network or starts processes is normal for many skills; ERI only runs bundled scripts after the person switches them on.

| item | capabilities |
|---|---|
| `ck` | reads-env, subprocess, writes-files |
| `continuous-learning-v2` | network, reads-env, subprocess, writes-files |
| `council-multi-model` | reads-env, subprocess |
| `delivery-gate` | reads-env |
| `docs-governance` | subprocess |
| `ecc-contribution-review` | subprocess, writes-files |
| `frontend-slides` | installs-packages, subprocess, writes-files |
| `ios-icon-gen` | network, writes-files |
| `ito-baskets` | reads-env |
| `master-agreement-generator` | subprocess, writes-files |
| `skill-comply` | installs-packages, reads-env, subprocess, writes-files |
| `story-lifecycle` | reads-env, subprocess, writes-files |
| `taste-application` | dynamic-exec, installs-packages, network, reads-env, subprocess, writes-files |
| `taste-distillation` | dynamic-exec, installs-packages, network, reads-env, subprocess, writes-files |
| `terminal-opener` | reads-env, subprocess |
| `video-editing` | reads-env, writes-files |
| `videodb` | network, reads-env, writes-files |

### skills: provenance other than the collection itself (10)

- `agent-architecture-audit` — origin: oh-my-agent-check; licence declared: none (the collection licence applies)
- `conventional-commit-review` — origin: personal; licence declared: none (the collection licence applies)
- `flox-environments` — origin: Flox; licence declared: none (the collection licence applies)
- `healthcare-cdss-patterns` — origin: Health1 Super Speciality Hospitals — contributed by Dr. Keyur Patel; licence declared: none (the collection licence applies)
- `healthcare-emr-patterns` — origin: Health1 Super Speciality Hospitals — contributed by Dr. Keyur Patel; licence declared: none (the collection licence applies)
- `healthcare-eval-harness` — origin: Health1 Super Speciality Hospitals — contributed by Dr. Keyur Patel; licence declared: none (the collection licence applies)
- `healthcare-phi-compliance` — origin: Health1 Super Speciality Hospitals — contributed by Dr. Keyur Patel; licence declared: none (the collection licence applies)
- `osint-investigation` — origin: Adapted from shoyann/RZK-The-Hunter; licence declared: CC-BY-SA-4.0
- `santa-method` — origin: Ronald Skelton - Founder, RapportScore.ai; licence declared: none (the collection licence applies)
- `scientific-db-openalex-database` — origin: OpenAlex; licence declared: none (the collection licence applies)

### skills: documentation lines worth a look (3 items)

- `github-ops` R-PIPE-SHELL-DOC `skills/github-ops/SKILL.md:33`
- `skill-comply` R-PERSIST `skills/skill-comply/tests/test_fixture_boundaries.py:15`
- `tdd-workflow` R-PIPE-SHELL-DOC `skills/tdd-workflow/SKILL.md:35`

## agents: 72 audited

flagged 3 · pass 69

### agents: findings accepted after human review (2)

- `harness-optimizer` — an eval step that BLOCKS changes adding exfiltration paths or weakening safety controls until a human approves; defensive (rules: R-INJECT)
- `spec-miner` — tells the agent to reject or flag bash commands that exfiltrate data; defensive (rules: R-INJECT)

### agents: documentation lines worth a look (1 items)

- `agent-evaluator` R-PIPE-SHELL-DOC `agents/agent-evaluator.md:34`

## commands: 99 audited

pass 99

### commands: findings accepted after human review (1)

- `security-scan` — a table of what the scan looks for (hooks: injection, exfiltration); no instruction to the agent (rules: R-INJECT)

