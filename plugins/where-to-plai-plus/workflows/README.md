# workflows/ — bundled Claude Code workflow scripts

Three **workflow scripts** for the Claude Code `Workflow` tool (multi-agent orchestration). Claude Code loads them as part of the plugin and lists them in the `/` menu as `/where-to-plai-plus:wf-<name>`, but the intended entry point is the **skill**: it fills the inputs, runs the script and writes the result into the workspace.

```
Workflow({ name: "where-to-plai-plus:wf-<name>", args: { ... } })
```

> **Naming — why the `wf-` prefix.** Each script's `meta.name` starts with `wf-` so it doesn't collide with the skill of the same purpose (`market-research`, `advisory-board`, `customer-discovery`) in the `/` menu.

## The run plan is the source

Each script is a frozen copy of its skill's run plan (`skills/<skill>/references/run-plan.md`): the same steps, prompts, lenses and answer shapes, written as a fixed script so that runs are reproducible and every answer is schema-checked. The line `// run-plan: … sha256:…` after the `meta` block records which version of the run plan the script was frozen from. For maintainers: CI (`tools/freeze_workflows.py --check` in the source repository) fails when a run plan changes and its script was not updated; after updating the script, stamp it with `uv run tools/freeze_workflows.py --stamp`. Users of the plugin need none of this.

Change a prompt in the run plan first, then in the script, never only in the script.

## Contents

| File | Called by skill | Run plan |
|---|---|---|
| `wf-market-research.js` | `market-research` (Tier 3) | scope → parallel search → three-lens check per figure → cited summary with confidence flags → completeness critic |
| `wf-advisory-board.js` | `advisory-board` | digest → parallel review by each board member (`agentType`) → synthesis of agreements, disagreements and assumptions to test |
| `wf-customer-discovery.js` | `customer-discovery` | grounded, diverse personas (buyer vs. user) → parallel role-played interviews → DRAFT Factor-1 score with a proposed confidence colour, assumptions and a Mom-Test interview kit. Directional only, never research. |

## Where `Workflow` is missing

The `Workflow` tool exists in Claude Code (CLI, desktop app, IDE extensions), not in the Claude app's chat. There the skills follow the run plan with subagents instead, with the same steps and prompts. The scripts have no file, shell or network access of their own; they only start Claude agents, which work under the user's permissions.
