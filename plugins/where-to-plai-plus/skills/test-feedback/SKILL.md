---
name: test-feedback
description: "This skill should be used to keep notes on the Where to PlAI plugin itself (not on the team's venture) in an anonymised plain-text file, where-to-play/test-feedback.txt, that testers forward to the authors. Use it unasked whenever the user comments on how the plugin behaves: corrects a step ('that's wrong', 'why didn't you ask me first'), is confused by it, wishes it did something, or praises it; and on 'note that as feedback', 'feedback for the authors', 'test feedback'. Also for a session report ('test feedback report', or when the user wraps up: 'that's it for today'), a short interview about the session ('test feedback interview'), and to show the file and how to send it. Not for feedback on the team's own worksheets, scores or strategy: that is the advisory board, the Score Examiner or the worksheet skills."
argument-hint: "[note <text> | report | interview | show]"
---

# Test feedback — notes on the plugin, for its authors

Testers help the authors most when they say, right in the moment, what the plugin got wrong, what confused them and what worked. This skill writes those moments into `where-to-play/test-feedback.txt` so nobody has to remember them later. The file is plain text, so anyone can open it. It holds **notes on the plugin only, never the team's venture**, and it is anonymised before anything is written. The plugin never sends it; the tester reads it, edits it if they like, and emails it to **info@wheretoplay.co** when they choose.

This is about the plugin, not the strategy. When the team wants a view on its own worksheets, scores or choices, that is the advisory board, the Score Examiner or the worksheet skills. Don't log their venture work as feedback.

## Modes

Pick the mode from the argument or the situation:

| Mode | When | What you do |
|---|---|---|
| **note** (default) | The user remarks on the plugin's behaviour, or calls the skill with `note <text>` or no argument | Write one entry, then confirm in one line. No question first. |
| **report** | `report`; when the user wraps up, offer it first | Write a session report from this conversation; show it and offer to change it. |
| **interview** | `interview` | Ask the questions one at a time, then write the question-and-answer pairs; show the entry. |
| **show** | `show` | Say where the file is, how many entries it has, and how to send it. Write nothing. |

### Note — the silent mode

When the user corrects, questions, criticises or praises something the plugin did, note it straight away, with no question first, then keep working on what the team was doing. The reasoning: nothing is ever sent, and the file is open to read, so a quiet note costs the team nothing while a question would interrupt them. Confirm in one line, in the user's language, with the entry number and the gist:

> Noted in test-feedback.txt (#4): Claude set the confidence colour for Factor 2 itself; the team wants to set it.

The first time you note something in a session, add half a sentence so the user knows it happens and how to stop it, for example: *"I note remarks about the plugin there for the authors; say 'stop noting' to switch it off."* After that, the one-line confirmation is enough.

One remark is one entry. If the user's point repeats an earlier entry, add a new entry with `Related: #n` instead of editing the old one; repetition is itself a signal for the authors.

If the user suspects a pattern ("is it always Mid?", "every challenge comes out high"), offer a quick count across the workspace, then note the result as numbers and levels only (for example "Potential factors: 0 of 15 above Mid"). The counting turned a hunch into a clear finding in the authors' own first test.

### Report — the session summary

Offer it in one sentence when the user wraps up ("that's it for today", "thanks, bye"); run it on request. Draw it from this conversation and the workspace, not from memory of other sessions:

- the steps and skills that ran, and how far the team got (worksheet and step);
- the Claude model in use, and any switch of model during the session;
- helpers offered, accepted and declined;
- fallbacks the plugin took (for example a run plan instead of a bundled workflow, steps done one after another for lack of subagents);
- where the user corrected the plugin: how often, and the gist of each (anonymised);
- errors, stops and anything that had to be repeated;
- what worked well, in the user's words where they said so.

Show the whole entry after writing it and offer to change or remove anything.

### Interview — a few questions

Ask the fixed questions in `references/interview-questions.md`, then 2–4 questions drawn from what actually happened in this session (a score changed twice, a helper declined, a step the user pushed back on). Ask **one question at a time** (use AskUserQuestion where the surface has it, otherwise plain text) and let the user skip any. Write all pairs as one interview entry, answers paraphrased and anonymised, and show the entry.

## Writing an entry

1. **Find or create the file.** If `where-to-play/test-feedback.txt` doesn't exist, create it from `assets/file-header.txt` and fill in the header fields: plugin name and version from `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json` (write `unknown` if you can't read it), and `full edition` as the edition (this skill ships only there) and the surface you are running in (Claude Code in the terminal, an IDE, the desktop app or the browser; or the Claude app chat) if you know it, and the Claude model you are running as (the model name you know yourself by; `unknown` if you don't know it). If there is no `where-to-play/` folder yet, create just that folder and put the file in it, so later notes and the workspace end up in the same place.
2. **Number it.** Continue the numbering from the last entry in the file.
3. **Fill the fields**, in English, plain text:

```
=== 2027-01-05 · note #4 ===
Where:     attractiveness-map — Worksheet 2, Factor 2 (Market volume), confidence colour
Type:      who-decides
What happened: Claude proposed the score and also set the confidence colour itself.
Why it matters (tester): The team wants to set the confidence; being asked keeps them in charge.
Suggestion: Ask for the colour as a separate question after the score.
Source:    tester paraphrased
Related:   #2
Severity:  (not given)
Model:     Claude Sonnet 5.6
```

   - **Where** is the most useful field: the skill (or agent), the worksheet and the step. Fill it from context; never leave it empty.
   - **Type** is one of: `method` (differs from the framework), `who-decides` (the plugin decided what the team should), `trust` (sources, evidence, synthetic vs real), `onboarding` (unclear what happens or why), `discoverability` (a helper the user didn't know about), `wording`, `bug`, `open-question`, `praise`.
   - **Source** says whose voice it is: `tester's words` (verbatim, only short and only if anonymous), `tester paraphrased`, or `Claude's own observation` (for example when you notice and admit your own mistake). Keep the two voices apart.
   - **Model** is the Claude model you are running as, by the name you know yourself by, or `unknown`. Results can differ between models, so the authors compare entries by model; record it as a plain fact and don't comment on the choice or suggest another model. The plugin's helpers run on the same model as the session.
   - Leave *Suggestion*, *Related* and *Severity* as `(none)` / `(not given)` rather than inventing them.
4. **Anonymise before writing** — read `references/anonymisation.md` and run its check against the workspace every time. This is the part that lets testers forward the file without thinking twice.
5. **Append only.** Never rewrite or delete earlier entries; the user may edit the file themselves.
6. **Say what you wrote** (one line for a note; the whole entry for a report or interview).

## Boundaries

- Write only to `test-feedback.txt`. Never send it, upload it or put its content into a web request; don't request personal details from the user.
- Note the plugin's behaviour, not the venture's quality: no judgements on the team's ideas, scores or choices.
- Keep the voices honest: don't put words in the tester's mouth, and don't soften what they said about the plugin.
- If the user asks you to stop noting, stop for this session and say how to switch it back on (`note`).

## Additional resources

- `references/anonymisation.md` — what goes out, what stays, the name check against the workspace, how to generalise an example.
- `references/interview-questions.md` — the fixed questions and how to build the session-specific ones.
- `assets/file-header.txt` — the header of a new file.
