# /// script
# requires-python = ">=3.9"
# dependencies = ["pyyaml"]
# ///
"""Build the directory edition of the plugin from this repo (the full edition).

This repo is the only source. The directory edition (repo Where-2-Play/where-to-plai,
plugin `where-to-plai`, submitted to Anthropic's plugin directory) is generated from it;
nobody edits that repo by hand. The rules live in editions/directory/edition.json:

  - exclude:  paths that exist only in the full edition (worksheet view, workflows, ...)
  - replace:  literal replacements, in order, applied to file paths and text files
  - overlay:  files copied verbatim on top, for files that differ as a whole

and in the files themselves:

    <!-- edition: full-only -->        (or "# edition: full-only", "// edition: full-only")
    ... lines only the full edition has; the export drops them, marker lines included
    <!-- /edition -->                  (or "# /edition", "// /edition")

    <!-- edition: directory-only
    ... lines only the directory edition has; hidden in a Markdown comment here,
    ... the export keeps them as they are (no replacements) and drops the two marker lines
    /edition -->

Write directory-only lines in the directory edition's own names. Only there may the full
edition's repo be named (Where-2-Play/where-to-plai-plus), e.g. to point to it.

Marker lines count wherever they stand, also inside a code fence; to show the syntax in
a document, write it inline (in backticks, within a sentence).

    <!-- edition: directory-insert NAME -->
    ... one line; the export replaces it with editions/directory/inserts/NAME.md, as is

Directory-only blocks are for Markdown outside the plugin folder (docs, READMEs). Inside
plugins/ they are refused: text hidden in a comment reads to scanners and to Claude like
hidden instructions. There, use a directory-insert line instead, which is an empty
comment in the full edition. Write skill and agent files so that the directory edition
only needs lines taken out.

Usage (from the repo root):
    uv run tools/export_directory_edition.py --check             # export to a temp dir and check it
    uv run tools/export_directory_edition.py --out DIR           # export into an empty or new DIR
    uv run tools/export_directory_edition.py --target ../where-to-plai-plugin
                         # rewrite the working copy of the directory repo; review with git diff there

--check (and --out/--target, after writing) fail when a full-only block is left open,
a source name is left over, or the plugin folder breaks the directory's file rules
(.github/scripts/check_directory_policy.py).
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "editions" / "directory" / "edition.json"
PLUGIN_OUT = Path("plugins") / "where-to-plai"
LEFTOVER = re.compile(r"(?<!Where-2-Play/)where-to-plai-plus")

START = re.compile(r"^\s*(<!--|#|//)\s*edition:\s*full-only\s*(-->)?\s*$")
END = re.compile(r"^\s*(<!--|#|//)\s*/edition\s*(-->)?\s*$")
DIR_START = re.compile(r"^\s*<!--\s*edition:\s*directory-only\s*$")
DIR_END = re.compile(r"^\s*/edition\s*-->\s*$")
INSERT = re.compile(r"^\s*<!--\s*edition:\s*directory-insert\s+([a-z0-9-]+)\s*-->\s*$")
INSERTS = ROOT / "editions" / "directory" / "inserts"
MARKER = re.compile(r"((<!--|#|//)\s*(edition:|/edition\b))|(^\s*/edition\s*-->)")


class ExportError(Exception):
    pass


def load_config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def source_files():
    """Tracked and untracked-but-not-ignored files, as repo-relative POSIX paths."""
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT, check=True, capture_output=True,
    ).stdout.decode("utf-8")
    return sorted({p for p in out.split("\0") if p and (ROOT / p).is_file()})


def excluded(rel, cfg):
    parts = rel.split("/")
    if any(name in cfg["ignore_names"] for name in parts):
        return True
    return any(rel == e.rstrip("/") or rel.startswith(e if e.endswith("/") else e + "/")
               for e in cfg["exclude"])


def apply_replacements(text, cfg):
    for old, new in cfg["replace"]:
        text = text.replace(old, new)
    return text


def split_blocks(text, rel):
    """Drop full-only blocks. Return [(chunk, verbatim)] where verbatim chunks come from
    directory-only blocks and get no replacements."""
    out, mode, start_line = [], None, 0
    for n, line in enumerate(text.splitlines(keepends=True), 1):
        opens = "full" if START.match(line) else "directory" if DIR_START.match(line) else None
        if opens:
            if mode:
                raise ExportError(f"{rel}:{n}: edition block opened inside another (from line {start_line})")
            mode, start_line = opens, n
            continue
        if (mode == "full" and END.match(line)) or (mode == "directory" and DIR_END.match(line)):
            mode = None
            continue
        if END.match(line) or DIR_END.match(line):
            raise ExportError(f"{rel}:{n}: closing edition marker without a matching open block")
        if mode == "directory" and rel.startswith("plugins/"):
            raise ExportError(f"{rel}:{start_line}: no directory-only blocks inside plugins/; use a directory-insert line")
        ins = INSERT.match(line)
        if ins:
            if mode:
                raise ExportError(f"{rel}:{n}: directory-insert inside an edition block")
            src = INSERTS / f"{ins.group(1)}.md"
            if not src.is_file():
                raise ExportError(f"{rel}:{n}: no insert file {src.relative_to(ROOT)}")
            out.append((src.read_text(encoding="utf-8"), True))
            continue
        if mode != "full":
            out.append((line, mode == "directory"))
    if mode:
        raise ExportError(f"{rel}:{start_line}: {mode}-only block is never closed")
    return out


def strip_blocks(text, rel):
    return "".join(line for line, _ in split_blocks(text, rel))


def export_text(text, rel, cfg):
    return "".join(line if verbatim else apply_replacements(line, cfg)
                   for line, verbatim in split_blocks(text, rel))


def as_text(data):
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def build(cfg):
    """Return {output path: bytes} for the directory edition."""
    files = {}
    for rel in source_files():
        if excluded(rel, cfg):
            continue
        data = (ROOT / rel).read_bytes()
        text = as_text(data)
        if text is not None:
            text = export_text(text, rel, cfg)
            for n, line in enumerate(text.splitlines(), 1):
                if MARKER.search(line):
                    raise ExportError(f"{rel}:{n}: edition marker left over: {line.strip()}")
            data = text.encode("utf-8")
        files[apply_replacements(rel, cfg)] = data
    overlay = ROOT / cfg["overlay"]
    for p in sorted(overlay.rglob("*")):
        if p.is_file() and p.name not in cfg["ignore_names"]:
            files[p.relative_to(overlay).as_posix()] = p.read_bytes()
    for rel, data in files.items():
        text = as_text(data) or ""
        if LEFTOVER.search(rel) or LEFTOVER.search(text):
            raise ExportError(f"{rel}: still mentions where-to-plai-plus")
    return files


def write(files, dest):
    for rel, data in files.items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)


def check_policy(dest):
    script = dest / ".github" / "scripts" / "check_directory_policy.py"
    plugin = dest / PLUGIN_OUT
    r = subprocess.run([sys.executable, str(script), str(plugin)])
    if r.returncode:
        raise ExportError("the exported plugin breaks the directory's file rules (see above)")


def clear_tracked(target):
    """Delete the target's tracked files, so files the source no longer has disappear.
    Untracked files in the target are left alone."""
    out = subprocess.run(["git", "ls-files", "-z"], cwd=target, check=True,
                         capture_output=True).stdout.decode("utf-8")
    for rel in filter(None, out.split("\0")):
        p = target / rel
        if p.is_file():
            p.unlink()
    for d in sorted((p for p in target.rglob("*") if p.is_dir() and ".git" not in p.parts),
                    key=lambda p: len(p.parts), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true", help="export to a temp dir and check it")
    g.add_argument("--out", type=Path, help="export into this (new or empty) directory")
    g.add_argument("--target", type=Path, help="rewrite this working copy of the directory repo")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="with --target: overwrite uncommitted changes there (e.g. from the last export)")
    a = ap.parse_args()

    try:
        files = build(load_config())
        if a.check:
            with tempfile.TemporaryDirectory() as tmp:
                write(files, Path(tmp))
                check_policy(Path(tmp))
            print(f"✓ directory edition builds: {len(files)} files")
        elif a.out:
            dest = a.out.resolve()
            if dest.exists() and any(dest.iterdir()):
                raise ExportError(f"{dest} is not empty")
            write(files, dest)
            check_policy(dest)
            print(f"✓ directory edition written to {dest}: {len(files)} files")
        else:
            dest = a.target.resolve()
            if not (dest / ".git").exists():
                raise ExportError(f"{dest} is not a git working copy")
            common = lambda d: subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                              cwd=d, check=True, capture_output=True, text=True).stdout.strip()
            if dest == ROOT or common(dest) == common(ROOT):
                raise ExportError("the target is this repo (or a worktree of it)")
            dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=dest,
                                   check=True, capture_output=True, text=True).stdout.strip()
            if dirty and not a.allow_dirty:
                raise ExportError(f"{dest} has uncommitted changes to tracked files; commit or stash them first "
                                  "(or pass --allow-dirty to overwrite a previous export)")
            clear_tracked(dest)
            write(files, dest)
            check_policy(dest)
            print(f"✓ directory edition written to {dest}: {len(files)} files. Review with: git -C {dest} status && git -C {dest} diff")
    except ExportError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
