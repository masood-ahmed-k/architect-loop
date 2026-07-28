#!/usr/bin/env python3
"""Set the effort level of the architect-loop agent definitions.

Effort can only be set in agent frontmatter -- the Agent tool has no effort
parameter -- so changing how hard a dispatched model thinks means editing the
agent files. This script does that in one command instead of three hand edits.

    python scripts/set-effort.py --show
    python scripts/set-effort.py --builder medium --verifier low
    python scripts/set-effort.py --all high

Levels: low, medium, high, xhigh, max. Availability depends on the model --
if a level is rejected at dispatch time, step down one and note it in your
project-facts file.

By default this edits the INSTALLED agents in ~/.claude/agents, because those
are the ones a session actually loads. Pass --agents-dir to point elsewhere
(e.g. a repo checkout you are editing before install).
"""

import argparse
import os
import re
import sys

LEVELS = ["low", "medium", "high", "xhigh", "max"]

ROLES = {
    "builder": "architect-loop-builder.md",
    "verifier": "architect-loop-verifier.md",
    "auditor": "architect-loop-auditor.md",
}

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.S)
EFFORT_RE = re.compile(r"^(effort:[ \t]*)(\S+)[ \t]*$", re.M)


def default_agents_dir():
    return os.path.join(os.path.expanduser("~"), ".claude", "agents")


def read_effort(path):
    """Return the effort value in a file's frontmatter, or None."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return None

    match = FRONTMATTER_RE.match(text)
    if not match:
        return None

    found = EFFORT_RE.search(match.group(1))
    return found.group(2) if found else None


def write_effort(path, level):
    """Set effort in a file's frontmatter. Returns (ok, message)."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()

    match = FRONTMATTER_RE.match(text)
    if not match:
        return False, "no YAML frontmatter found"

    head, body = text[: match.end()], text[match.end() :]

    if not EFFORT_RE.search(head):
        # No effort line yet -- add one just before the closing delimiter
        # rather than guessing a position inside the block.
        head = re.sub(
            r"(\r?\n)---(\r?\n)\Z",
            lambda m: "%seffort: %s%s---%s" % (m.group(1), level, m.group(1), m.group(2)),
            head,
        )
        new_text = head + body
    else:
        new_head = EFFORT_RE.sub(lambda m: m.group(1) + level, head, count=1)
        new_text = new_head + body

    if new_text == text:
        return True, "already %s" % level

    # newline="" preserves whatever line endings the file already uses, so
    # this does not churn CRLF/LF on Windows checkouts.
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(new_text)

    return True, "set to %s" % level


def main():
    parser = argparse.ArgumentParser(
        description="Set effort levels for the architect-loop agents.",
        epilog="Levels: " + ", ".join(LEVELS),
    )
    for role in ROLES:
        parser.add_argument("--" + role, choices=LEVELS, help="effort for the %s agent" % role)
    parser.add_argument("--all", choices=LEVELS, help="set every role to this level")
    parser.add_argument("--agents-dir", default=None, help="directory holding the agent .md files")
    parser.add_argument("--show", action="store_true", help="print current levels and exit")
    args = parser.parse_args()

    agents_dir = args.agents_dir or default_agents_dir()

    if not os.path.isdir(agents_dir):
        print("error: agents directory not found: %s" % agents_dir, file=sys.stderr)
        print("Install the agents first, or pass --agents-dir.", file=sys.stderr)
        return 1

    if args.show or not (args.all or any(getattr(args, r) for r in ROLES)):
        print("agents dir: %s" % agents_dir)
        missing = False
        for role, filename in ROLES.items():
            path = os.path.join(agents_dir, filename)
            if not os.path.exists(path):
                print("  %-9s NOT INSTALLED" % role)
                missing = True
                continue
            print("  %-9s %s" % (role, read_effort(path) or "(unset -- inherits session)"))
        if missing:
            print("")
            print("Missing agents inherit the architect session's effort level.")
        if not args.show:
            print("")
            print("Nothing to do. Pass --builder/--verifier/--auditor/--all to change a level.")
        return 0

    wanted = {}
    for role in ROLES:
        level = getattr(args, role) or args.all
        if level:
            wanted[role] = level

    failures = 0
    for role, level in wanted.items():
        path = os.path.join(agents_dir, ROLES[role])
        if not os.path.exists(path):
            print("  %-9s SKIPPED -- not installed at %s" % (role, path), file=sys.stderr)
            failures += 1
            continue
        ok, message = write_effort(path, level)
        print("  %-9s %s" % (role, message))
        if not ok:
            failures += 1

    if failures:
        print("")
        print("%d role(s) could not be updated." % failures, file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
