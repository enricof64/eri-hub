# Coding crew

A lead (`crew-lead`, the Project lead) and three slots: **planner** (`planner`), **writer** (`code-architect`) and **reviewer** (`code-reviewer`),
run as a review loop (plan, write, review; at most two rounds, the reviewer says `APPROVED` or `CHANGES:`). The lead
frames the work and answers.

A crew template is data only. ERI installs the three agents from this hub (with the usual approval card), then builds the
crew pointing at them; the person can swap any slot for their own agent, add a model per slot, or add a coding slot
(an ERI Code worktree). Every member runs with the caller's own permissions and approvals: a crew never grants a tool.

Licence: MIT.
