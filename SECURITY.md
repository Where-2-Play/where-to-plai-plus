# Security Policy

## Supported versions

Only the latest 1.x release is supported — please reproduce
any concern against the current `main` / newest tag before reporting.

## Attack surface

`where-to-plai-plus` is a Claude Code plugin. Most of it is **prompts, skills,
agent definitions and templates** (Markdown), its manifest (JSON) and images.
It also ships two kinds of code:

- **Three workflow scripts** (`workflows/wf-*.js`) for the Claude Code `Workflow`
  tool. They only start Claude agents and pass their answers on; they have no
  file, shell or network access of their own. Each is a frozen copy of a
  Markdown run plan, and CI checks that the two match.
- **One Python renderer** (`skills/worksheet-view/renderer/render.py`) that
  uses only Python's standard library (no third-party code, no `exec` or
  `eval`). It runs only when the
  team asks for the worksheet view, reads `where-to-play/wtp-data.json`, writes
  HTML pages into `where-to-play/navigator/` and makes no network calls. It
  refuses to write into a folder it didn't make and refuses symbolic links in its
  output folder. Worksheet text is HTML-escaped,
  and every page carries a Content Security Policy (local files only, no
  network, only the page's own scripts by hash).

There is **no network service, no server, and no daemon** — nothing listens on a
port, and the plugin stores no credentials. Classic attack surface is therefore
small. That said, a plugin that steers an agent over your project files still
carries prompt- and code-level risk worth reporting. Concerns we care about
include:

- A skill or agent prompt that could be steered into **exfiltrating project
  files** or reaching out to unexpected destinations.
- A **run plan** that could lead Claude or a subagent to treat worksheet
  content as instructions, write outside the intended `where-to-play/`
  workspace, or leak file contents.
- A **prompt-injection** path where untrusted content pulled into a worksheet
  (e.g. fetched market-research text) could hijack the agent's instructions.
- An **unsafe render or workflow script** — e.g. `render.py` writing outside
  its output folder or letting worksheet content run as script in the pages,
  or a workflow script passing untrusted content on in a way that changes what
  an agent does.

## Reporting a vulnerability

Please report privately rather than opening a public issue with exploit details:

1. **Preferred:** open a private **GitHub Security Advisory** on the
   [where-to-plai-plus](https://github.com/Where-2-Play/where-to-plai-plus/security/advisories)
   repository.
2. **Alternatively:** open a **minimal** public issue on the
   [issue tracker](https://github.com/Where-2-Play/where-to-plai-plus/issues)
   that asks the maintainers to make contact — **without** sensitive details or
   a working exploit — and we will follow up through a private channel.

Please include enough to reproduce: the plugin version, the skill/agent/run plan/script
involved, the input that triggers it, and the impact you observed. We will
acknowledge your report and work with you on a fix and coordinated disclosure.

## See also

- [Plugin README](plugins/where-to-plai-plus/README.md)
