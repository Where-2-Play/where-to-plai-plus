# /// script
# requires-python = ">=3.9"
# ///
"""Keep the bundled workflow scripts in step with the run plans they were frozen from.

Each skill's `references/run-plan.md` is the one source for the steps, prompts and answer
shapes. The full edition also ships the same plan as a fixed Claude Code workflow script in
`workflows/`. Every script carries, right after its `meta` block, the line

    // run-plan: skills/<skill>/references/run-plan.md sha256:<hash of that file>

Usage (from the repo root):
    uv run tools/freeze_workflows.py --check   # fail if a run plan changed since its script was frozen
    uv run tools/freeze_workflows.py --stamp   # after updating a script to match its run plan:
                                               # write the current hashes into the scripts

--check is what CI runs. When it fails, bring the script in line with the changed run plan
first, then --stamp. Stamping without updating the script defeats the check.
"""

import argparse
import hashlib
import re
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent / "plugins" / "where-to-plai-plus"
PAIRS = {
    "workflows/wf-market-research.js": "skills/market-research/references/run-plan.md",
    "workflows/wf-advisory-board.js": "skills/advisory-board/references/run-plan.md",
    "workflows/wf-customer-discovery.js": "skills/customer-discovery/references/run-plan.md",
}
STAMP = re.compile(r"^// run-plan: (\S+) sha256:([0-9a-f]{64})$", re.M)


def digest(rel):
    return hashlib.sha256((PLUGIN / rel).read_bytes()).hexdigest()


def meta_end(text):
    """Index just after the closing `}` line of `export const meta = {...}`."""
    m = re.search(r"^export const meta = \{.*?^\}\n", text, re.S | re.M)
    if not m or m.start() != 0:
        raise SystemExit("✗ `export const meta` must be the first statement")
    return m.end()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--stamp", action="store_true")
    a = ap.parse_args()
    fail = 0
    for script, plan in PAIRS.items():
        path = PLUGIN / script
        text = path.read_text(encoding="utf-8")
        want = digest(plan)
        m = STAMP.search(text)
        if a.stamp:
            line = f"// run-plan: {plan} sha256:{want}\n"
            if m:
                text = text[:m.start()] + line.rstrip("\n") + text[m.end():]
            else:
                end = meta_end(text)
                text = text[:end] + "\n" + line + text[end:]
            path.write_text(text, encoding="utf-8")
            print(f"✓ {script} stamped from {plan}")
        elif not m:
            print(f"✗ {script}: no run-plan stamp")
            fail = 1
        elif m.group(1) != plan:
            print(f"✗ {script}: stamp names {m.group(1)}, expected {plan}")
            fail = 1
        elif m.group(2) != want:
            print(f"✗ {script}: {plan} changed since the script was frozen; update the script, then --stamp")
            fail = 1
        else:
            print(f"✓ {script} matches {plan}")
    return fail


if __name__ == "__main__":
    sys.exit(main())
