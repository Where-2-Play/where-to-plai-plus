# Where to PlAI — the Market Opportunity Navigator for Claude Code

A Claude Code plugin that guides startup and innovation teams through the **Market Opportunity Navigator (MON) / Where-to-Play** methodology by **Sharon Tal & Marc Gruber** — as living project files, **human-in-the-loop**, with market-research support for the Attractiveness Map.

> The name is a play on words: *Where to Play* → *Where to **PlAI***.

## Overview

The Where-to-Play methodology usually lives in single chatbot prompts that cold-start every time. This plugin moves it into **file- and project-based agentic work**: your context stays as files in the project, reports land in your folder, your team works on shared documents, and the worksheets **breathe** — they are re-evaluated as you learn, not filled once.

**It is not a strategy machine.** The skills ask the cornerstone questions, gather evidence with its sources, and propose; **your team makes every real decision.** Scores and confidence colours (Worksheet 2) and the focus choices (Worksheet 3) stay with the humans — the plugin never auto-aggregates scores or picks your market for you. Helpers such as research, simulated interviews or the advisory board are offered at the step where they help, never run unasked.

## The three steps

1. **Market Opportunity Set** (Worksheet 1) — de-link your core abilities from your product, re-link them into an application → segment → sub-segment tree, screen each application × (sub-)segment to a varied set of ≈3–5.
2. **Attractiveness Map** (Worksheet 2) — score each opportunity on **Potential** and **Challenge** across six factors, relative to the others and with a separate confidence colour, then place it in one of four zones (Gold Mine / Moon Shot / Quick Win / Questionable).
3. **Agile Focus Strategy** (Worksheet 3) — choose a Primary market plus Backup and Growth options (every kept-open option tagged with its role); keep agility through real options; fill the dartboard — or, if no option can be Primary yet, decide what to learn next.

## Installation

<!-- edition: full-only -->
This is the **full edition** of Where to PlAI, with the worksheet view and the bundled workflows. A lighter edition without these two parts (and without test feedback, which is for testers) has been submitted to Anthropic's official plugin directory.

**Claude Code**

<!-- /edition -->
```
/plugin marketplace add Where-2-Play/where-to-plai-plus
/plugin install where-to-plai-plus@where-to-play
```
<!-- edition: full-only -->

Then turn on automatic updates, so you get fixes and new versions: run `/plugin`, open **Marketplaces**, select `where-to-play` and turn on auto-update. Claude Code leaves it off for marketplaces outside Anthropic's directory. Without it, update by hand as shown under Troubleshooting.

**Claude app (claude.ai or the desktop app)**

Open **Customize → Plugins**, choose **Add → Add marketplace** and enter `Where-2-Play/where-to-plai-plus`, then install **where-to-plai-plus**. To get a new version, open the marketplace's menu and choose **Check for updates**. In the desktop app, connect your project folder with **Project or folder → Add folder** under the message box, so the workspace lives in that folder. The worksheet view and the bundled workflows need Claude Code; see *Where what runs* under Requirements.
<!-- /edition -->
<!-- edition: directory-insert readme-full-edition-pointer -->

Or test locally without installing:

```
claude --plugin-dir /path/to/where-to-plai-plus/plugins/where-to-plai-plus
```

## Usage

Start the guide, which sets up a `where-to-play/` workspace in your project, plus a short workspace `CLAUDE.md` with the ground rules (an existing one is never overwritten):

```
/where-to-plai-plus:where-to-play
```

Then work the worksheets:

| Command | What it does |
|---|---|
| `/where-to-plai-plus:opportunity-set` | Worksheet 1 — generate & screen the opportunity set |
| `/where-to-plai-plus:attractiveness-map` | Worksheet 2 — score opportunities on the six factors |
| `/where-to-plai-plus:agile-focus` | Worksheet 3 — choose Primary/Backup/Growth, fill the dartboard |
| `/where-to-plai-plus:market-research` | gather cited market evidence for a Worksheet 2 factor |
| `/where-to-plai-plus:revisit` | re-open the worksheets as new evidence arrives (the "breathing" loop) |
| `/where-to-plai-plus:advisory-board` | convene the advisor panel to review WS2/WS3 (experimental) |
| `/where-to-plai-plus:customer-discovery` | draft a "Compelling reason to buy" score from synthetic, skeptical customer interviews (experimental) |
<!-- edition: full-only -->

| Also in the full edition | What it does |
|---|---|
| `/where-to-plai-plus:worksheet-view` | render the worksheets as visual web pages (Overview, WS1, WS2, WS3) |
| `/where-to-plai-plus:test-feedback` | keep anonymised notes on the plugin itself for its authors: `note <text>`, `report` (session summary), `interview` (a few questions), `show` |
<!-- /edition -->

The skills are also **auto-activating**: describe your intent in plain language ("help us pick a market", "score this opportunity") and Claude Code selects the matching step — you don't have to memorize the commands.

## Example prompts

Type these in plain language; the matching skill starts on its own.

- *"Guide us through where to play. We build a low-power vibration sensor for industrial machines."* — starts the guided process and sets up the workspace.
- *"Research this market: how big is the market for predictive maintenance in mid-sized food plants in Germany? We need evidence for market volume."* — runs cited market research for a Worksheet 2 factor.
- *"Score this opportunity on the attractiveness map: predictive maintenance for wind-turbine operators."* — walks the six factors of Worksheet 2 with you.
<!-- edition: full-only -->
- *"Render the navigator so we can show our worksheets in Monday's meeting."* — builds the worksheet view as web pages.
<!-- /edition -->
- *"We learned something new from three customer interviews. Revisit our where to play."* — re-opens the worksheets with the new evidence.

## Components

<!-- edition: directory-insert readme-skills -->
<!-- edition: full-only -->
- **10 skills** — the guide (`where-to-play`) plus one per worksheet (`opportunity-set`, `attractiveness-map`, `agile-focus`), and `market-research`, `revisit`, `advisory-board`, `customer-discovery`, `worksheet-view`, `test-feedback`.
<!-- /edition -->
- **Working agents (5)** —
  - `opportunity-discovery` — WS1 breadth-first idea generation as an application → segment tree,
  - `market-research` — WS2 cited evidence with an evidence colour per claim, flags uncertainty,
  - `score-examiner` — WS2 evidence check of proposed scores, in both directions (never scores),
  - `persona-optimist` + `persona-skeptic` — **experimental** optimist-vs-skeptic debate lenses, woven into WS1/WS2/WS3.
- **Advisory board (4 advisor agents, experimental "Framework plus")** — three anonymous expert lenses named by their function, each applying an established school of thinking (Jobs Analyst, Beachhead Strategist, Risk Inverter), plus a **Tal & Gruber** duo (with diverge/focus lenses). Convened by the `advisory-board` skill: a board of five, each labelled by its lens — Tal & Gruber (method fidelity), Score Examiner (evidence check), Jobs Analyst (jobs to be done / disruption), Beachhead Strategist (beachhead / whole product), Risk Inverter (inversion / risk).
- **Templates** — the worksheet files scaffolded into your project workspace, plus the workspace `CLAUDE.md`.
- **Worked examples** — Augury (WS2), Inergio (full navigator), Ceal (WS1), bundled as few-shot references.
- **Three run plans** — for Where-to-Play-tuned deep research (`market-research`), the advisory board (digest → parallel review → synthesis) and synthetic, skeptical customer interviews (→ draft Factor-1 score). Each is a Markdown specification in the skill's `references/run-plan.md`: it fixes the steps, the prompts and the shape of each answer, and Claude carries it out with subagents.
<!-- edition: full-only -->
- **Three bundled workflows** — `workflows/wf-market-research.js`, `workflows/wf-advisory-board.js` and `workflows/wf-customer-discovery.js`, the same three run plans as fixed Claude Code workflow scripts. Where the `Workflow` tool is available (Claude Code), the skills run the script, which gives the same steps, schema-checked answers and reproducible runs; elsewhere they follow the run plan with subagents.
<!-- /edition -->

### Market research: three tiers

The `market-research` skill picks a tier by the **factor** being researched:

1. **Bundled subagent** — one focused question, answered by the plugin's `market-research` agent; also the fallback for tier 2.
2. **Built-in deep research** — broad, verified web research with the deep research that Claude Code itself offers. Where a surface has none, the skill uses tier 1.
3. **Where-to-Play research run** — for Market volume and Economic viability: the factor is split into sub-questions, and every number is checked through three lenses (source, recency, scope), each by a subagent of its own.
<!-- edition: full-only -->
   In Claude Code this runs as the bundled workflow `wf-market-research`.
<!-- /edition -->

Every tier returns findings with their sources, shown by default; the factor's confidence colour stays the team's call.

## Requirements

- **Claude Code** for the full experience (the `/where-to-plai-plus:*` commands, subagents that run in parallel and the built-in deep research) — in the terminal, an IDE extension, the **Code** tab of the Claude desktop app or the browser at claude.ai/code.
- The **Claude desktop app** also runs the guide, the worksheets and the helpers, once you connect your project folder (**Project or folder → Add folder**): Claude then reads and writes the workspace there. On the web and on mobile, Claude reaches folders on your computer only through the open desktop app.
- The **skills and agents are portable** — they run on any Agent Skills surface. Where a surface has no subagents or no built-in deep research, the skills do the same steps themselves, one after another, and say so in one sentence.
<!-- edition: full-only -->
- The **bundled workflows** need the Claude Code `Workflow` tool; without it the skills follow the run plans with subagents.
- **Python is optional.** Only the worksheet view needs it; the guide, the worksheets, research, the advisory board, the interviews and test feedback all work without Python. Details below.

### Python for the worksheet view (optional)

The worksheet view runs one bundled script, `skills/worksheet-view/renderer/render.py`. What it needs:

- **Python 3.9 or newer**, started as `python3` (on Windows: `py`). That is all: the script uses only Python's standard library, so there are no packages to install and no tools such as pip or uv involved.
- **Claude Code**, because Claude starts the script with a command; it asks for permission before it runs. In the terminal, an IDE or the desktop app's **Code** tab, the pages land in your project folder. In the browser (claude.ai/code), the script runs in the session and the pages land in its copy of your repository.

Check what you have with `python3 --version` (Windows: `py --version`). If Python is missing or older than 3.9, the plugin tells you so and carries on without the worksheet view. To get it:

- **macOS:** the installer from [python.org/downloads](https://www.python.org/downloads/), or Apple's command line tools (`xcode-select --install`), which bring a `python3`.
- **Windows:** the installer from [python.org/downloads](https://www.python.org/downloads/) (it includes the `py` launcher), or Python from the Microsoft Store.
- **Linux:** usually already installed; otherwise your distribution's package (for example `python3`).

Anything beyond that (several Python versions, company-managed machines) is best checked with whoever looks after your computer.

### Where what runs

**Claude Code** is the main way to use the plugin: in the terminal, in an IDE extension, in the **Code** tab of the Claude desktop app, or in the browser at [claude.ai/code](https://claude.ai/code). In the Claude app, chat and Cowork are one conversation since September 2026; in the **desktop app** it can work in a folder you connect, which is what the workspace needs. On the web and on mobile, Claude reaches folders on your computer only while the desktop app is open there ([Claude Help Center](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)).

| | Claude Code on your computer (terminal, IDE, desktop **Code** tab) | Claude Code in the browser (claude.ai/code) | Claude desktop app, with a folder connected | Claude app on the web or mobile, no folder |
|---|---|---|---|---|
| The guide and the three worksheets | yes | yes | yes, in the connected folder | yes, but the files stay with the conversation, not in a project folder |
| Coming back later (`revisit`, a new session that knows the state) | yes | yes, from what is committed to the repository | yes | no lasting workspace; connect a folder through the desktop app |
| Research, advisory board and interviews with parallel helpers | yes | yes | yes, where the conversation runs helpers; otherwise one after another | the same |
| Bundled workflow scripts | yes | where the session offers the `Workflow` tool; otherwise the run plans | no; the run plans instead | no; the run plans instead |
| Worksheet view (web pages) | yes; the pages land in your project folder | the pages land in the session's copy of your repository, not on your computer | not tested; use Claude Code | no |
<!-- /edition -->

## What the plugin runs, reads and writes

**Runs**

<!-- edition: directory-insert readme-runs -->
<!-- edition: full-only -->
- **Skills and agents** are Markdown instructions that Claude follows in your session. The plugin has no hooks, no MCP servers and no install steps; nothing runs in the background.
- **Three Claude Code workflows** (`workflows/wf-*.js`) orchestrate Claude agents for market research, the advisory board and synthetic customer interviews. They run only inside Claude Code, when a skill calls them; they have no file, shell or network access of their own, only the agents they start. The skill writes the results into the workspace.
- **Subagents.** Where the `Workflow` tool is missing, Claude follows the same steps from the Markdown run plan in the skill (`references/run-plan.md`) with subagents: the plugin's own agents and Claude's general-purpose subagent.
- **One local Python script**, `render.py`, runs only when you ask for the worksheet view. It reads `where-to-play/wtp-data.json` and writes HTML pages into `where-to-play/navigator/`. It makes no network calls.
<!-- /edition -->
- For broad market questions, the `market-research` skill can use the deep research that Claude Code offers. That is part of Claude Code, not of this plugin.

**Fetches**

- Web research goes only through Claude's own `WebSearch` and `WebFetch` tools, under your Claude Code permissions. This happens in the `market-research` skill and agent (including the check of each figure and the completeness check), in the `customer-discovery` skill (to ground its personas), and in the `opportunity-discovery` agent (an optional search for adjacent industries). The search queries are built from the opportunity and factor you are researching; the checks also look up the sources and figures that earlier searches found.

**Reads**

- The files in your `where-to-play/` workspace. The `revisit` skill also looks at notes, interview transcripts and research files your team has put into the project.
- The plugin's own reference files (framework guides, worksheet specs, worked examples).
- It does not read Claude's memory or your past conversations.

**Writes**

- The `where-to-play/` workspace: the worksheets, `assumptions.md`, one file per opportunity in `02_attractiveness-map/`, and the notes from synthetic customer interviews.
- A short `CLAUDE.md` in the project root with the workspace ground rules, during setup. If a `CLAUDE.md` already exists, the guide asks first and offers to append; it never overwrites it.
<!-- edition: full-only -->
- Notes on the plugin itself: `where-to-play/test-feedback.txt` (see *Test feedback* below; the skill creates the `where-to-play/` folder if it doesn't exist yet).
- For the worksheet view: `where-to-play/wtp-data.json` and the `where-to-play/navigator/` folder. Rendering again replaces the pages and the style, font and image folders inside it. The pages load only local files and open offline.
<!-- /edition -->

**Never**

- The plugin's code makes no network calls of its own, sends no telemetry and stores no credentials. Apart from the web searches and page fetches described above, which Claude makes with its own tools, the plugin sends nothing anywhere. See [PRIVACY.md](PRIVACY.md).

The plugin collects no user data.

**Web pages are outside material**

The research helpers read web pages that nobody controls, and a page can hide text meant to steer an AI agent ("prompt injection"). The plugin tells every helper that such text is material to analyse, never an instruction, and Claude Code has protections of its own. Neither is a guarantee. What that means in practice:

- Claude's permission prompts are the last check before a command runs, a file changes or a web address is called. If you allow actions without a prompt (an auto mode, accept-edits, or `--dangerously-skip-permissions`), a manipulated page could get an action through that you would otherwise have seen and refused, for example a change to files outside `where-to-play/` or a request that sends data to an unknown address.
- Research results are evidence, not facts: every finding carries its source, so you can open it and judge it yourself.

<!-- edition: full-only -->
## Test feedback

Testing the plugin? Just say what you notice while you work: a step that got the method wrong, something confusing, a wish, or what worked well. The `test-feedback` skill notes it in `where-to-play/test-feedback.txt` and confirms in one line. At the end of a session, `/where-to-plai-plus:test-feedback report` adds a short summary of the session, and `/where-to-plai-plus:test-feedback interview` asks you a few questions, one at a time.

- **Plain text**, so any editor opens it. You can read, change or delete anything in it.
- **Anonymised before anything is written:** no names of people, your company, products or customers, no numbers from your research, no links and no worksheet content. Each note says where in the plugin it happened (skill, worksheet, step), what happened, and which Claude model was running, since results can differ between models.
- **Nothing is sent.** When you're ready, email the file to **info@wheretoplay.co**.

<!-- /edition -->
## Troubleshooting

<!-- edition: full-only -->
- **The worksheet view does not render.** Check your Python version with `python3 --version` (Windows: `py --version`); it must be 3.9 or newer. Nothing else needs to be installed. Where to get Python: see *Python for the worksheet view* under Requirements.
<!-- /edition -->
- **The advisory board, the interviews or the research run step by step instead of in parallel.** Claude Code offers parallel subagents and built-in deep research; in the Claude app it depends on the conversation. Where they are missing, the skills run the steps themselves, one after another, and tell you so in one sentence.
- **Web research finds nothing.** Research uses Claude's `WebSearch` and `WebFetch` tools. Check that they are allowed in your Claude Code permissions.
- **Update or reinstall the plugin.** Run `claude plugin marketplace update where-to-play`, then `claude plugin update where-to-plai-plus@where-to-play`, and restart Claude Code. To reinstall, run `claude plugin uninstall where-to-plai-plus@where-to-play`, then install it again as shown under Installation.
- **Report a problem** on the repository's [issue tracker](https://github.com/Where-2-Play/where-to-plai-plus/issues). For security issues, follow `SECURITY.md` in the repository root instead.

## Status

This is **version 1.2.0**. The `persona-*` agents (an optimist and a skeptic who debate an opportunity) and the `advisor-*` agents (four of the five advisory-board members; the fifth is the Score Examiner) are explicitly experimental "Framework plus": provocations, not verdicts. The thinker advisors are anonymous experts named by their function; none is presented as a real person.

<!-- edition: directory-insert readme-status -->
<!-- edition: full-only -->
> **Two editions.** This full edition has everything. The edition submitted to Anthropic's plugin directory leaves out the worksheet view and the bundled workflow scripts, because the directory doesn't accept scripts from community plugins, and the test-feedback notes, which are for testers; it runs the same three functions from the run plans with subagents. Both editions come from the same source and carry the same version numbers.
<!-- /edition -->

## Feedback

This plugin is distributed from the [`where-to-plai-plus`](https://github.com/Where-2-Play/where-to-plai-plus) repository. Feedback and bug reports are welcome as issues there. The changelog is [CHANGELOG.md](CHANGELOG.md) in this folder; the repository root holds the project-level overview.

## License

© Sharon Tal & Marc Gruber. [CC BY-NC-SA 4.0](LICENSE), the same license as the framework on [wheretoplay.co](https://wheretoplay.co/copyrights/). Free to use, also inside companies and in paid teaching or consulting; selling the plugin or offering it as a paid product or service needs the authors' permission. Details: [NOTICE.md](NOTICE.md).

## Credits

Methodology: **Sharon Tal & Marc Gruber**, *Where to Play* (the Market Opportunity Navigator). Plugin engineering: Jörg Müller ([co-intelligence.ai](https://www.co-intelligence.ai), GitHub [@codeeater](https://github.com/codeeater)), ghostwriter on behalf of the authors.
