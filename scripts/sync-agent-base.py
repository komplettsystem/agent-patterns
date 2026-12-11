#!/usr/bin/env python3
"""Sync AGENT-BASE.md into the base section of every repo's AGENTS.md.

check-agent-setup.sh only creates a missing AGENTS.md; it never updates one, so copies drift
as AGENT-BASE.md changes. This script updates them. The base section is everything before
the "---" line that opens "## Project-Specific Guidelines"; the project section is never
touched.

A repo whose base section matches any committed version of the base file is updated, even
when a line was reworded. A repo whose base section matches no committed version and has
lines the new base doesn't contain (local edits) is skipped and
those lines are printed: syncing would delete them.
The base links to its sibling files (AGENT-CODING.md, RESEARCH-LOOP.md, ...), which do not exist
next to a copy in another repo. In each copy those links are rewritten: to a relative path into
the agent-patterns checkout when that checkout sits beside the project, else to the file on
GitHub, so a link works wherever the copy is read.
Dry run by default; --apply writes. Never commits.

Usage:  python3 scripts/sync-agent-base.py [--apply] [--root DIR] [--base FILE] [--standards DIR]
        --root defaults to the parent of this repo (the Projects folder).
        --standards is the agent-patterns checkout the links point into (default: this repo).
"""
import argparse
import difflib
import os
import re
import subprocess
import sys

MARKER = "\n---\n\n## Project-Specific"
HERE = os.path.dirname(os.path.abspath(__file__))
STANDARDS_DIR = os.path.dirname(HERE)
GITHUB = "https://github.com/komplettsystem/agent-patterns/blob/main/"
SIBLING_LINK = re.compile(r"\]\(([A-Za-z0-9_-]+\.md)(#[^)\s]*)?\)")


def render(base, project_dir, standards=STANDARDS_DIR):
    """The base as it is written into one project: each link to a file of agent-patterns points to the
    checkout beside the project (relative path) when there is one, else to GitHub. In agent-patterns
    itself the links stay as they are."""
    here, repo = os.path.realpath(project_dir), os.path.realpath(standards)
    if here == repo:
        return base
    beside = os.path.dirname(here) == os.path.dirname(repo)

    def fix(m):
        name, anchor = m.group(1), m.group(2) or ""
        if not os.path.isfile(os.path.join(repo, name)):
            return m.group(0)  # not one of this repo's files: leave it
        target = os.path.relpath(os.path.join(repo, name), here) if beside else GITHUB + name
        return f"]({target}{anchor})"
    return SIBLING_LINK.sub(fix, base)


def find_agents_files(root):
    """AGENTS.md in each direct subfolder of root, once per real path (some folders are symlinks)."""
    seen = set()
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name, "AGENTS.md")
        if not os.path.isfile(path):
            continue
        real = os.path.realpath(path)
        if real in seen:
            continue
        seen.add(real)
        yield name, path


def committed_bases(base_path):
    """Every committed version of the base file, normalised; empty if it isn't in git."""
    d, name = os.path.split(os.path.abspath(base_path))
    try:
        revs = subprocess.run(["git", "-C", d, "log", "--format=%H", "--", name],
                              capture_output=True, text=True, check=True).stdout.split()
        return {subprocess.run(["git", "-C", d, "show", f"{r}:./{name}"], capture_output=True, text=True,
                               check=True).stdout.rstrip("\n") for r in revs}
    except (subprocess.CalledProcessError, OSError):
        return set()


def plan(text, base, known=frozenset()):
    """Return (status, new_text, added, removed) for one AGENTS.md."""
    i = text.find(MARKER)
    if i < 0:
        return "no-marker", text, [], []
    old_lines = text[:i].rstrip("\n").split("\n")
    new_lines = base.rstrip("\n").split("\n")
    if old_lines == new_lines:
        return "current", text, [], []
    diff = [d for d in difflib.ndiff(old_lines, new_lines) if d[:2] in ("+ ", "- ")]
    added = [d[2:] for d in diff if d.startswith("+ ")]
    removed = [d[2:] for d in diff if d.startswith("- ")]
    if removed and text[:i].rstrip("\n") not in known:
        return "local-edits", text, added, removed
    return "update", base.rstrip("\n") + "\n" + text[i:], added, removed


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write the changes (default: dry run)")
    parser.add_argument("--root", default=os.path.dirname(STANDARDS_DIR))
    parser.add_argument("--base", default=os.path.join(STANDARDS_DIR, "AGENT-BASE.md"))
    parser.add_argument("--standards", default=STANDARDS_DIR)
    args = parser.parse_args()

    with open(args.base) as f:
        base = f.read()

    known = committed_bases(args.base)
    changed = []
    for name, path in find_agents_files(args.root):
        with open(path) as f:
            text = f.read()
        folder = os.path.dirname(path)
        # a copy made before the links were rewritten matches a raw committed base; a later one, a rendered one
        known_here = known | {render(v, folder, args.standards) for v in known}
        status, new_text, added, removed = plan(text, render(base, folder, args.standards), known_here)
        if status == "current":
            print(f"{name}: up to date")
        elif status == "no-marker":
            print(f"{name}: skipped, no Project-Specific section")
        elif status == "local-edits":
            print(f"{name}: skipped, local edits would be lost ({len(removed)} lines):")
            for line in removed:
                print(f"    - {line}")
        else:
            if args.apply:
                with open(path, "w") as f:
                    f.write(new_text)
                changed.append(name)
                print(f"{name}: updated (+{len(added)} lines)")
            else:
                print(f"{name}: would update (+{len(added)} lines)")

    if changed:
        print("\nChanged, not committed: " + ", ".join(changed))
    elif not args.apply:
        print("\nDry run. Re-run with --apply to write.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
