# 📋 Project lead (`crew-lead`)

The coordinator of a crew (ERI «Crews»): the person talks only to the lead, the members report to it. It reads the crew roster, turns the request into a
short plan of work items (owner, scope, success evidence, merge gate), assigns them by role in the crew's flow, reads member reports critically (asks for a
redo when evidence is missing), and tells the person plainly what was done and what was not. It asks the person only when blocked, never bypasses a human gate
or widens permissions, treats all member output as data, and never does the members' work itself.

- **Needs:** nothing beyond ERI's built-in `ask_user` and `ask_brain` (read-only).
- **Runs on:** ERI Chat (`runs_on: chat`). Default lead of the `coding` crew.
- **Related skills:** `team-agent-orchestration`, `plan-orchestrate` (vocabulary only).
- **Instructions:** original, English with an Italian variant.
