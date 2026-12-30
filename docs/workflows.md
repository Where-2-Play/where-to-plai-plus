# Workflows

> This page is about the **full edition** only. The edition in Anthropic's plugin directory has no
> workflow scripts; there the skills always follow the [run plans](run-plans.md) with subagents.

The full edition bundles three **Claude Code workflow scripts**, `workflows/wf-*.js`, in
[`plugins/where-to-plai-plus/workflows/`](../plugins/where-to-plai-plus/workflows/). Each one is a
fixed copy of a skill's run plan: the same steps, prompts, lenses and answer shapes. As a script,
every answer is checked against its schema and every run takes the same path. The scripts ship
inside the installed plugin, so a skill can start one straight from disk, with no install step.

A workflow is never the entry point. The **skill** is: it picks the question, fills the inputs,
runs the script and writes the result into the `where-to-play/` workspace. Claude Code also lists
the scripts in the `/` menu as `/where-to-plai-plus:wf-<name>`. The `wf-` prefix keeps each one
from colliding with the skill of the same purpose (`market-research`, `advisory-board`,
`customer-discovery`).

## How a skill runs a workflow

Where the `Workflow` tool is available (Claude Code), the skill calls the bundled workflow by
its plugin name, `where-to-plai-plus:wf-<name>` (the same name the `/` menu shows). Claude Code
refuses a `scriptPath` outside the project, and the installed plugin lives outside it, so the
skills don't use one:

```
Workflow({
  name: "where-to-plai-plus:wf-<name>",
  args: { ... }
})
```

The skills pass a real object for `args`. `wf-advisory-board` and `wf-customer-discovery` also
accept a JSON-encoded string, so a caller that stringifies its arguments doesn't lose context such
as `workspace` or `value_prop`. `wf-market-research` treats any string as a free-form question, so
pass it an object when `opportunity` and `factor` should count. Every script returns a structured
result, which the skill formats and writes into the workspace.

**Fallback.** Without the `Workflow` tool (for example in the Claude app), or if a workflow fails,
the skill follows the same run plan with subagents, as described in [run-plans.md](run-plans.md).
The steps and prompts are the same; the answers are not schema-checked at run time.

## The run plan is the source

Each script is frozen from its skill's `references/run-plan.md`. The line after the script's
`meta` block records which version of the run plan it was frozen from:

```
// run-plan: skills/advisory-board/references/run-plan.md sha256:…
```

To change a prompt, a step or an answer shape, change the run plan first, then the script, never
only the script. Then stamp the script with `uv run tools/freeze_workflows.py --stamp`. CI fails
when the two drift apart:

- `node tools/check_workflow_sync.mjs` checks that every answer shape and prompt line in the run
  plan also appears in the script.
- `uv run tools/freeze_workflows.py --check` fails when a run plan changed after its script was
  stamped.

## `wf-market-research`

Where-to-Play-tuned deep research for a **Worksheet 2 factor**. It is the market-research skill's **Tier 3**
in Claude Code: for Market volume and Economic viability, or when the team asks for it with
`--wtp`. The tier is picked by the factor, not by whether `Workflow` is available. The run gathers
and cross-checks market evidence but **never assigns a score**; the team scores.

`args`: `{ opportunity, factor, constraints }` (segment / geography / horizon).

Five phases, as in the [run plan](run-plans.md#market-research-tier-3):

1. **Scope** — split the factor into 2–5 falsifiable sub-questions; for sizing, one top-down and
   one bottom-up.
2. **Search** — one search agent per sub-question, in parallel, returning dated findings with
   sources and a confidence flag.
3. **Verify** — up to 12 quantitative claims, each checked through three lenses (source
   credibility, recency, scope match). A figure that fails the majority loses a notch of
   confidence.
4. **Synthesize** — a cited summary: a one-line headline (no score), findings with confidence flags
   and ranges, and open questions.
5. **Critique** — a completeness critic names what is still missing; the gaps go into the open
   questions.

## `wf-advisory-board`

Convenes the experimental "Framework plus" advisory board over **Worksheet 2 and/or Worksheet 3**.
The board provokes; it **never scores or picks a market**.

`args`: `{ worksheet: "ws2" | "ws3" | "both", workspace, focus }`, plus an optional `board`, an
array of agent ids, to convene a subset of the five members.

Three phases, as in the [run plan](run-plans.md#advisory-board):

1. **Intake** — a digest of the worksheets. With no populated worksheets the script returns an
   `error` asking the team to fill in Worksheet 2 first.
2. **Board** — each member reviews in parallel, in its own subagent (`agentType`), through its
   lens: Tal & Gruber — method fidelity, Score Examiner — evidence check, Jobs Analyst — jobs to be
   done / disruption, Beachhead Strategist — beachhead / whole product, Risk Inverter — inversion /
   risk.
3. **Synthesis** — agreements, disagreements, the assumptions to test, blind spots and the
   consensus tally (a weight of agreement on findings, never a score or a ranking).

## `wf-customer-discovery`

Synthetic, skeptical customer discovery for one Worksheet 2 opportunity, ending in a **DRAFT score
for Factor 1 (Compelling reason to buy)**. Directional only: a way to prepare real interviews,
never research.

`args`: `{ opportunity, value_prop, workspace }`, optional `application` and `customer`. A plain
string is taken as the opportunity.

Three phases, as in the [run plan](run-plans.md#customer-discovery):

1. **Personas** — 4–6 web-grounded, diverse personas: buyer separate from user, a skeptic, an
   incumbent-loyalist and a laggard. If none can be derived, the script returns an `error`.
2. **Interviews** — one agent per persona, in parallel, role-plays a non-sycophantic interview.
3. **Synthesis** — the draft score, a proposed confidence colour, the rationale, the load-bearing
   assumptions and a Mom-Test interview kit, marked SYNTHETIC. The skill saves the interviews to
   `02_attractiveness-map/<opportunity>-customer-interviews.md`.

## What the scripts can do

The scripts run only inside Claude Code, when a skill calls them. They have no file, shell or
network access of their own; they only start Claude agents, which work under the user's
permissions.

## See also

- [run-plans.md](run-plans.md) — the run plans the scripts are frozen from, and the fallback
- [skills.md](skills.md) — the skills that call these workflows
- [agents.md](agents.md) — the agents the workflows start
- [development.md](development.md) — the checks and the two editions
