# Candidates

Third-party skill collections being evaluated for the hub. **Nothing here is in the hub yet.**
Before an item moves in: licence checked (repository licence and any per-skill `license`),
text read in full, safety review (CONTRIBUTING.md checklist), source pinned to a commit, mode
recommended (most collections fit `catalog` or `on_request`), adaptation noted if any.

| Collection | Status | Licence | Notes |
|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | accepted (verbatim) | MIT | all 15 skills, commit bb92a77 |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | accepted (verbatim) | MIT | all 6 skills, commit 2961b52 |
| [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | to evaluate | — | |
| [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | accepted in part (verbatim) | Apache-2.0 | 12 text-only skills, commit d262ab3; CLI/cloud/hook/sub-agent skills left out |
| [Egonex-AI/Understand-Anything](https://github.com/Egonex-AI/Understand-Anything) | to evaluate | — | |
| [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill) | to evaluate | — | |
| [sickn33/agentic-awesome-skills](https://github.com/sickn33/agentic-awesome-skills) | to evaluate | — | |
| [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) | to evaluate | — | |
| [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | accepted (verbatim) | MIT | diagram-design with references, scripts, assets, commit 11b08ea |
| [anthropics/skills](https://github.com/anthropics/skills) (184k★) | accepted in part (verbatim) | Apache-2.0 (per skill) | frontend-design, commit dbd4588; canvas-design, algorithmic-art, theme-factory left out (produce images/art with code and bundled fonts, not UI work); webapp-testing left out (needs its bundled Python Playwright helper); docx/pdf/pptx/xlsx refused (proprietary licence) |
| [vercel-labs/web-interface-guidelines](https://github.com/vercel-labs/web-interface-guidelines) (1k★) | adapted | MIT | command.md → `web-interface-guidelines`, commit 434b7f9; ships the rules instead of fetching them |
| [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) (33k★) | rejected | none (no LICENSE file; README says MIT) | no licence file = not allowed; its web-design-guidelines also downloads its rules at run time (taken from the MIT repo above instead) |
| [android/skills](https://github.com/android/skills) (10k★, Google) | accepted in part (verbatim) + 1 adapted | Apache-2.0 | verbatim: jetpack-compose-performance, glance-canonical-layouts, agp-9-upgrade, testing-setup, edge-to-edge, commit 4ebabf2; r8-analyzer adapted as `r8-keep-rules` (its scripted paths call Python scripts not shipped upstream); the rest (XR, TV, Wear, cars, Play, identity, media, android-cli) out of scope for now |
| [Kotlin/kotlin-agent-skills](https://github.com/Kotlin/kotlin-agent-skills) (1k★, JetBrains) | evaluated, not taken now | Apache-2.0 | good quality; KMP/backend/toolchain migrations; its AGP 9 migration overlaps android/skills agp-9-upgrade. Candidate for a later round |
| [new-silvermoon/awesome-android-agent-skills](https://github.com/new-silvermoon/awesome-android-agent-skills) (1k★) | rejected | Apache-2.0 | community collection overlapping Google's official android/skills |
| [skydoves/compose-performance-skills](https://github.com/skydoves/compose-performance-skills) (0.5k★) | rejected | Apache-2.0 | overlaps the official jetpack-compose-performance; last push June 2026 |
| [maxrave-dev/kotlin-footguns](https://github.com/maxrave-dev/kotlin-footguns) (1.7k★) | rejected | GPL-3.0 | copyleft |
| [aldefy/compose-skill](https://github.com/aldefy/compose-skill) | rejected | no recognised licence | not in the allow-list |
| [twostraws/SwiftUI-Agent-Skill](https://github.com/twostraws/SwiftUI-Agent-Skill) (6.4k★) | accepted (verbatim) | MIT | swiftui-pro, commit f2920b6 |
| [twostraws/SwiftData-Agent-Skill](https://github.com/twostraws/SwiftData-Agent-Skill) | accepted (verbatim) | MIT | swiftdata-pro, commit 8051f17 |
| [twostraws/Swift-Testing-Agent-Skill](https://github.com/twostraws/Swift-Testing-Agent-Skill) | accepted (verbatim) | MIT | swift-testing-pro, commit 8a93db5 (the last commit before a Claude-plugin wrapper that duplicates SKILL.md in a nested folder; skill text and references identical) |
| [AvdLee/SwiftUI-Agent-Skill](https://github.com/AvdLee/SwiftUI-Agent-Skill) (3.8k★) | rejected for now | MIT | overlaps swiftui-pro; AvdLee's Swift-Concurrency skill is a candidate for a later round |
| [dpearson2699/swift-ios-skills](https://github.com/dpearson2699/swift-ios-skills) | rejected | no recognised licence | not in the allow-list |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) (111k★) | accepted in part (verbatim) | MIT | frontend-ui-engineering, git-workflow-and-versioning, security-and-hardening, commit aeac41d. Their bodies mention `../../references/*.md` checklists that live outside the skill folders and are not shipped; the rest overlaps superpowers/ponytail |
| [addyosmani/web-quality-skills](https://github.com/addyosmani/web-quality-skills) (3k★) | evaluated, not taken now | MIT | overlaps web-interface-guidelines and frontend-ui-engineering |
| [wshobson/agents](https://github.com/wshobson/agents) (42k★) | accepted in part (verbatim) | MIT | fastapi-templates, python-testing-patterns, commit 0874a27 |
| [getsentry/skills](https://github.com/getsentry/skills) (1k★) | rejected for now | Apache-2.0 | security-review's references say they are based on the OWASP Cheat Sheets (CC BY-SA 4.0, share-alike) and it declares allowed-tools; security covered by security-and-hardening |
| [trailofbits/skills](https://github.com/trailofbits/skills) (8k★) | rejected | CC-BY-SA-4.0 | share-alike, not in the allow-list |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) (141k★) | rejected | MIT | the skill is a front end for Python search scripts over a bundled CSV database and a CLI installer; nothing useful as text only |
| [mattpocock/skills](https://github.com/mattpocock/skills) (304k★) | evaluated, not taken now | MIT | engineering workflow skills overlapping superpowers; candidate for a later round |

Statuses: `to evaluate` → `accepted` (list the skills taken) / `adapted` / `rejected` (why).
