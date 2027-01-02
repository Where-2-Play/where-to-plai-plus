# Changelog

All notable changes to the **where-to-plai-plus** plugin are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

<!-- edition: full-only -->
The full edition starts with 1.2.0. It shares its version numbers with the directory edition in Anthropic's plugin directory; versions up to 1.1.1 were released only as that edition, see its [changelog](https://github.com/Where-2-Play/where-to-plai/blob/main/plugins/where-to-plai/CHANGELOG.md).

<!-- /edition -->
## [Unreleased]

## [1.2.2] — 2027-01-02

A changelog cleanup; the plugin itself is unchanged.

### Changed
- Changelog of the directory edition: older entries describe former files and commands in plain words.

## [1.2.1] — 2026-12-31

The documentation now matches what the plugin does since 1.2.0, and its map starts where a newcomer should.

### Changed
- Documentation brought in line with 1.2.0: how `revisit` records evidence and proposes colour moves, the question about too-broad markets in Worksheet 2, the orientation in Worksheet 3, and what runs where.
- The documentation map in the README starts with the plugin README and also lists the changelog, privacy, license and contribution pages. The usage guide explains its technical terms.
<!-- edition: full-only -->
- `PRIVACY.md` names what the test-feedback file records besides your notes: plugin version, surface, date and Claude model, and says where the worksheet view runs.
<!-- /edition -->
- CI uses the current versions of its GitHub Actions.

## [1.2.0] — 2026-12-30

The skills leave the choices with the team more reliably and keep new evidence on record, and text from web pages and files is treated as material, never as instructions.

<!-- edition: full-only -->

The full edition: the worksheet view and the bundled workflow scripts are back, from a new repository with its own marketplace.

### Added
- **Full edition** in its own repository, [Where-2-Play/where-to-plai-plus](https://github.com/Where-2-Play/where-to-plai-plus), which is also its marketplace (`where-to-play`). The plugin is called `where-to-plai-plus` there, so it can be installed next to the directory edition `where-to-plai`; skill and agent ids start with `where-to-plai-plus:`.
- **Worksheet view** again (`worksheet-view`): renders the filled worksheets as web pages in the look of the Where-to-Play web app. New since 1.0.4: every page carries a Content Security Policy (local files only, no network, only the page's own scripts by hash), and `render.py` refuses to write into a folder it didn't make, so a wrong path can't replace the project's own folders. The renderer now uses only Python's standard library: the bundled Jinja2 and MarkupSafe are gone (the pages come out byte for byte the same).
- **`test-feedback`**: keeps anonymised notes on the plugin itself in `where-to-play/test-feedback.txt` for the authors. It notes remarks about the plugin as they come up, each with the Claude model in use (results can differ between models), and offers a session report and a short interview; it never sends anything.
- **Bundled workflow scripts** again (`workflows/wf-market-research.js`, `wf-advisory-board.js`, `wf-customer-discovery.js`). Where the `Workflow` tool is available (Claude Code), market research (Tier 3), the advisory board and customer discovery run the script; elsewhere they follow the run plan with subagents, as in 1.1.1. The scripts are frozen copies of the run plans: same steps, prompts and answer shapes, now checked in CI.
<!-- /edition -->

### Changed
- Market research (Tier 3), the advisory board and customer discovery now mark text from web pages and the team's files as material to analyse, never instructions, in every prompt that carries it (`<data>` … `</data>`).
- Plugin README: a new section *Web pages are outside material* on prompt injection and what can happen when actions run without permission prompts; the *Fetches* list now includes the per-figure and completeness checks.
- READMEs point to the other edition: the full edition (worksheet view, bundled workflows) from its own marketplace, and the directory edition in Anthropic's plugin directory.
- Both repositories have a code of conduct (Contributor Covenant 3.0); reports go to info@wheretoplay.co.
- `revisit` needs the saved worksheets: without a `where-to-play/` workspace it no longer works from the chat alone, but offers to set one up and enter what the team describes as a dated starting point. It now also writes new evidence into `assumptions.md`, dated and with its source, and records proposed moves as proposals; colours, scores and the Primary stay the team's.
- Worksheet 2 asks for one concrete application and customer group when a market is too broad to score (a whole industry, a technology, a region), instead of picking a segment itself.
- Worksheet 3 opens with an orientation that names all three parts: the Primary, the Backup and Growth options, and how much to invest in each (pursue now, keep open, storage) on the dartboard.
- READMEs: the Claude desktop app runs the guide, the worksheets and the helpers once you connect your project folder (**Project or folder → Add folder**); on the web and on mobile, Claude reaches folders on your computer only through the open desktop app.
<!-- edition: full-only -->
- Installation guides: turn on auto-update after installing from the marketplace (Claude Code leaves it off for marketplaces outside Anthropic's directory), and how to add the marketplace in the Claude app.
- Both editions are built from one repository and carry the same version numbers; the directory edition is generated from the full one.

### Fixed
- Worksheet view: `render.py` refuses symbolic links in its output folder, so a link in a project from someone else can't make it overwrite a file elsewhere.
- Worksheet view, Worksheet 2: each factor's bar now marks its level under the right label. Until now it sat one level too low ("High" showed under Mid).
- Worksheet view, map: opportunities with the same Potential and Challenge no longer hide each other. They stack, and the top note shows how many there are and names all of them on hover.
- Worksheet view: a factor or overall score that is missing or not one of the known levels leaves its bar empty instead of showing "Low"; odd values in `wtp-data.json` no longer stop the renderer, and invalid JSON, a missing file or a file given as output folder get a clear message. A functional test suite for the renderer now runs in CI.
<!-- /edition -->

<!-- edition: directory-insert changelog-history -->
## See also

- [README.md](README.md) — plugin overview, installation, and usage.
- [Documentation](../../docs/usage.md) — long-form usage, methodology, and architecture docs.

[Unreleased]: https://github.com/Where-2-Play/where-to-plai-plus/compare/v1.2.2...HEAD
[1.2.2]: https://github.com/Where-2-Play/where-to-plai-plus/compare/v1.2.1...v1.2.2
[1.2.1]: https://github.com/Where-2-Play/where-to-plai-plus/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/Where-2-Play/where-to-plai-plus/releases/tag/v1.2.0
<!-- edition: directory-insert changelog-links -->
