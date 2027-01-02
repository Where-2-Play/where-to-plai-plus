# Where to PlAI

[![CI](https://github.com/Where-2-Play/where-to-plai-plus/actions/workflows/validate-plugin.yml/badge.svg)](https://github.com/Where-2-Play/where-to-plai-plus/actions/workflows/validate-plugin.yml)
[![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-lightgrey)](plugins/where-to-plai-plus/NOTICE.md)
[![Release](https://img.shields.io/github/v/release/Where-2-Play/where-to-plai-plus)](https://github.com/Where-2-Play/where-to-plai-plus/releases)
[![CodeQL](https://github.com/Where-2-Play/where-to-plai-plus/actions/workflows/codeql.yml/badge.svg)](https://github.com/Where-2-Play/where-to-plai-plus/actions/workflows/codeql.yml)
[![SkillSpector](https://github.com/Where-2-Play/where-to-plai-plus/actions/workflows/skillspector.yml/badge.svg)](https://github.com/Where-2-Play/where-to-plai-plus/actions/workflows/skillspector.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/Where-2-Play/where-to-plai-plus/badge)](https://scorecard.dev/viewer/?uri=github.com/Where-2-Play/where-to-plai-plus)
[![Built for Claude Code](https://img.shields.io/badge/Built%20for-Claude%20Code-blueviolet)](https://docs.claude.com/en/docs/claude-code)

A Claude Code plugin that guides startup and innovation teams through the Market Opportunity Navigator (Where-to-Play) as living project files. This is the **full edition**, with the worksheet view and the bundled multi-agent workflows.

## Table of Contents

- [Background](#background)
- [Install](#install)
- [Two editions](#two-editions)
- [Usage](#usage)
- [Documentation map](#documentation-map)
- [Repository layout](#repository-layout)
- [Security and trust](#security-and-trust)
- [Status](#status)
- [Feedback](#feedback)
- [License](#license)

## Background

**Where to PlAI** carries the **Market Opportunity Navigator (MON) / Where-to-Play** methodology by **Sharon Tal & Marc Gruber** out of single chatbot prompts and into file- and project-based agentic work: your context stays as files in the project, reports land in your folder, and the three worksheets **breathe** — they are re-evaluated as you learn, not filled once. It is **not a strategy machine**: the plugin asks the cornerstone questions and gathers evidence, but your team makes every real decision — it never auto-aggregates scores or picks your market for you. The name is a play on words: *Where to Play* → *Where to **PlAI***.

## Install

**Claude Code** (terminal, IDE extension, or the **Code** tab of the Claude desktop app; plugins installed in one are available in the others on the same computer)

```
/plugin marketplace add Where-2-Play/where-to-plai-plus
/plugin install where-to-plai-plus@where-to-play
```

**Then turn on automatic updates.** Claude Code leaves auto-update off for marketplaces outside Anthropic's directory, so without this step you keep the version you installed. Run `/plugin`, open **Marketplaces**, select `where-to-play` and turn on auto-update. To update by hand instead: `claude plugin marketplace update where-to-play`, then `claude plugin update where-to-plai-plus@where-to-play`, and restart Claude Code (or run `/reload-plugins`).

For a team project, the marketplace and the plugin can be set in the project's `.claude/settings.json`, so everyone who opens the project is offered them, with auto-update on:

```json
{
  "extraKnownMarketplaces": {
    "where-to-play": {
      "source": { "source": "github", "repo": "Where-2-Play/where-to-plai-plus" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": { "where-to-plai-plus@where-to-play": true }
}
```

**Claude app (desktop, web, mobile)**

Open **Customize → Plugins**, choose **Add → Add marketplace**, enter `Where-2-Play/where-to-plai-plus` and install **where-to-plai-plus**. The plugin is saved to your Claude account, so it is also available in Claude Code sessions signed in to that account. To get a new version, open the marketplace's menu and choose **Check for updates**. In the desktop app, connect your project folder with **Project or folder → Add folder** under the message box: the workspace then lives in that folder, and the guide, the worksheets and the helpers work there. The worksheet view and the bundled workflows need Claude Code, whether in the terminal, an IDE, the **Code** tab of the desktop app or the browser (there, the workflows run only where the session offers them; otherwise Claude takes the same steps without the script). Details: [where what runs](plugins/where-to-plai-plus/README.md#where-what-runs).

Or test locally without installing:

```
claude --plugin-dir /path/to/where-to-plai-plus/plugins/where-to-plai-plus
```

## Two editions

**Why two?** Anthropic's official plugin directory makes installing easy (one click, automatic updates), but its rules for community plugins are stricter than what Claude Code itself allows: plugins there may contain only Markdown, JSON and images, no scripts. Two features that make the work more convenient need scripts, so they can't be part of the directory edition: the **worksheet view**, which turns your filled worksheets into web pages in the look of the Where-to-Play web app, and the **bundled workflow scripts**, which run market research, the advisory board and the synthetic interviews as fixed, reproducible multi-agent workflows. A third part is only for people testing the plugin: **test feedback**, which keeps anonymised notes on the plugin for its authors. This repository is the edition with everything; the directory edition is the same plugin without these three parts.

| | Full edition (this repo) | Directory edition |
|---|---|---|
| Where | marketplace `where-to-play`, [Where-2-Play/where-to-plai-plus](https://github.com/Where-2-Play/where-to-plai-plus) | Anthropic's official plugin directory (submitted); source [Where-2-Play/where-to-plai](https://github.com/Where-2-Play/where-to-plai) |
| Plugin name | `where-to-plai-plus` | `where-to-plai` |
| Install and updates | add the marketplace once; turn on auto-update | one click from the directory; updates automatically |
| Worksheet view (web pages) | yes | no |
| Market research, advisory board, customer interviews | bundled workflow scripts in Claude Code; run plans with subagents elsewhere | run plans with subagents |
| Test feedback for the authors (`test-feedback`) | yes | no |

Both editions are built from this repository and carry the same version numbers; the directory edition is generated from it (see [docs/development.md](docs/development.md)). They have different plugin names, so they can be installed side by side, though one is enough.

## Usage

Start the guide, which sets up a `where-to-play/` workspace (plus a short workspace `CLAUDE.md` with the ground rules) in your project:

```
/where-to-plai-plus:where-to-play
```

From there you work the three worksheets — Market Opportunity Set, Attractiveness Map, and Agile Focus Strategy — plus the supporting market-research, revisit, advisory-board, customer-discovery and worksheet-view commands. Testing the plugin? Whatever you say about the plugin itself is noted, anonymised, in `where-to-play/test-feedback.txt`, ready to email to info@wheretoplay.co (`/where-to-plai-plus:test-feedback`, or just say "test feedback report" or "test feedback interview"). The skills are also **auto-activating**: describe your intent in plain language and Claude Code selects the matching step. See [docs/usage.md](docs/usage.md) for the walkthrough and the [plugin README](plugins/where-to-plai-plus/README.md) for the full command list.

## Documentation map

| Document | Purpose |
|---|---|
| [plugin README](plugins/where-to-plai-plus/README.md) | Start here: what the plugin does, installation, requirements, what runs where and troubleshooting. |
| [docs/usage.md](docs/usage.md) | Getting started and the day-to-day workflow through the worksheets. |
| [docs/methodology.md](docs/methodology.md) | The Market Opportunity Navigator / Where-to-Play methodology behind the plugin. |
| [docs/examples.md](docs/examples.md) | The bundled worked examples — Augury, Inergio, Ceal. |
| [docs/skills.md](docs/skills.md) | The 10 skills — the guide plus one per worksheet and the supporting steps, including the worksheet view and test feedback. |
| [docs/templates.md](docs/templates.md) | The worksheet templates scaffolded into your project workspace. |
| [docs/agents.md](docs/agents.md) | The agent roster: 5 working agents (2 of them experimental personas) and the 4 experimental advisory-board advisors. |
| [docs/run-plans.md](docs/run-plans.md) | The three run plans (market research, advisory board, customer discovery) that Claude carries out with subagents, and the market-research tiers. |
| [docs/workflows.md](docs/workflows.md) | The three bundled workflow scripts, frozen from the run plans, that run them in Claude Code (technical notes: [workflows/README.md](plugins/where-to-plai-plus/workflows/README.md)). |
| [docs/architecture.md](docs/architecture.md) | How skills, agents, run plans, workflows and templates fit together. |
| [docs/development.md](docs/development.md) | How the plugin is built, checked and released. |
| [CHANGELOG](plugins/where-to-plai-plus/CHANGELOG.md) | What changed in each version. |
| [PRIVACY](plugins/where-to-plai-plus/PRIVACY.md) · [NOTICE](plugins/where-to-plai-plus/NOTICE.md) | What happens to your data · what the license allows. |
| [CONTRIBUTING](CONTRIBUTING.md) · [SECURITY](SECURITY.md) · [CODE_OF_CONDUCT](CODE_OF_CONDUCT.md) | Feedback and pull requests · reporting a vulnerability · how we treat each other. |

## Repository layout

```
where-to-plai-plus/
├── plugins/
│   └── where-to-plai-plus/ # the installable plugin (skills with run plans, agents, workflows, templates, examples)
├── docs/                   # repository documentation (this map)
├── tools/                  # directory-edition export and workflow checks
├── tests/                  # tests of the worksheet-view renderer
├── editions/directory/     # what differs in the directory edition
├── .github/                # CI, security checks and issue templates
├── .claude-plugin/         # marketplace manifest
├── CODE_OF_CONDUCT.md      # Contributor Covenant 3.0
├── CONTRIBUTING.md         # feedback and contributions
├── SECURITY.md
└── LICENSE                 # CC BY-NC-SA 4.0
```

## Security and trust

The plugin says exactly what it runs, reads and writes; see the [plugin README](plugins/where-to-plai-plus/README.md#what-the-plugin-runs-reads-and-writes) and [PRIVACY.md](plugins/where-to-plai-plus/PRIVACY.md). In short:

- **No hooks, no MCP servers, no background processes, no install steps.** The plugin sends nothing on its own and stores no credentials.
- **Workflow scripts** only start Claude agents, which work under your Claude permissions; they have no file, shell or network access of their own.
- **One local Python script** (`render.py`) turns your worksheet data into HTML pages, only when you ask for the worksheet view. It makes no network calls and writes only into the folder it is given (the skill gives it `where-to-play/navigator/`); it refuses a non-empty folder it didn't make. Worksheet text is HTML-escaped, and every page carries a Content Security Policy that allows no network access and only the page's own two small scripts.

Every push to `main` and `next` and every pull request to `main` is checked in CI: Claude Code's own plugin validation (`claude plugin validate --strict`), the directory edition against the directory's rules (`--profile directory --strict`), a render test of the worksheet view under Python 3.9 and 3.13, and a check that the workflow scripts still match their run plans. Three security workflows, each with its badge above, run GitHub's CodeQL on the Python and JavaScript code, NVIDIA's [SkillSpector](https://github.com/NVIDIA/SkillSpector) (static analysis of skills and plugins; it fails on any finding of medium or worse) on both editions, and the [OpenSSF Scorecard](https://scorecard.dev) on the repository; results are in the repository's Security tab. Before every release we also run Claude Code's `/security-review`. Scanners like these catch known patterns, not every risk, so the list of what the plugin runs, reads and writes above is the part to rely on.

**Web pages are outside material.** The research helpers read web pages that nobody controls, and a page can hide text meant to steer an AI agent. The plugin marks such text as material, never instructions, but that is no guarantee. Claude's permission prompts are the last check before an action runs; with prompts switched off, a manipulated page could get an action through that you would otherwise have refused. Details in the [plugin README](plugins/where-to-plai-plus/README.md#what-the-plugin-runs-reads-and-writes). To report a vulnerability, see [SECURITY.md](SECURITY.md).

## Status

This is **version 1.2.2**. The `persona-*` agents (an optimist and a skeptic who debate an opportunity) and the `advisor-*` agents (four of the five advisory-board members; the fifth is the Score Examiner) are explicitly experimental "Framework plus": provocations, not verdicts. The thinker advisors are anonymous experts named by their function; none is presented as a real person.

## Feedback

Feedback and bug reports are welcome as [issues](https://github.com/Where-2-Play/where-to-plai-plus/issues). Pull requests are possible after agreeing on them in an issue; see [CONTRIBUTING.md](CONTRIBUTING.md). For anything security-related, see the [security policy](SECURITY.md).

## License

© Sharon Tal & Marc Gruber. Licensed under **[CC BY-NC-SA 4.0](LICENSE)** (SPDX: `CC-BY-NC-SA-4.0`), the same license as the framework on [wheretoplay.co](https://wheretoplay.co/copyrights/). Free to use — also inside companies and in paid teaching or consulting — but not open source: selling the plugin or offering it as a paid product or service needs the authors' permission. Details, including the terms for the Where to Play logo: [NOTICE.md](plugins/where-to-plai-plus/NOTICE.md). Plugin engineering by **Jörg Müller** ([co-intelligence.ai](https://www.co-intelligence.ai), GitHub [@codeeater](https://github.com/codeeater)), ghostwriter on behalf of the authors.
