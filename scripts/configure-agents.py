#!/usr/bin/env python3
"""Configure the model and effort of the architect-loop agent definitions.

Model and effort are independent dials. Model can also be passed per dispatch,
but effort cannot -- the Agent tool has no effort parameter -- so effort has to
live in agent frontmatter, and this script is how you change it without hand
editing three files.

    python scripts/configure-agents.py --show
    python scripts/configure-agents.py --builder max --verifier high
    python scripts/configure-agents.py --auditor xhigh --auditor-model opus
    python scripts/configure-agents.py --all high

Effort levels: low, medium, high, xhigh, max.
Models: sonnet, opus, haiku, fable, inherit, or a full model id.

Availability of an effort level depends on the model. This script cannot check
that -- it is only enforced when a dispatch actually runs. If a level is
rejected, step down one and record it in your project-facts file so nobody
retries it.

By default this edits the INSTALLED agents in ~/.claude/agents, because those
are the ones a session actually loads. Pass --agents-dir to point elsewhere
(e.g. a repo checkout you are editing before install).
"""

import argparse
import os
import re
import sys

LEVELS = ["low", "medium", "high", "xhigh", "max"]
MODEL_ALIASES = ["sonnet", "opus", "haiku", "fable", "inherit"]

ROLES = {
    "builder": "architect-loop-builder.md",
    "verifier": "architect-loop-verifier.md",
    "auditor": "architect-loop-auditor.md",
}

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.S)


def field_re(key):
    return re.compile(r"^(%s:[ \t]*)(\S+)[ \t]*$" % re.escape(key), re.M)


def default_agents_dir():
    return os.path.join(os.path.expanduser("~"), ".claude", "agents")


def read_field(path, key):
    """Return a frontmatter field's value, or None."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return None

    match = FRONTMATTER_RE.match(text)
    if not match:
        return None

    found = field_re(key).search(match.group(1))
    return found.group(2) if found else None


def write_field(path, key, value):
    """Set a frontmatter field. Returns (ok, message)."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()

    match = FRONTMATTER_RE.match(text)
    if not match:
        return False, "no YAML frontmatter found"

    head, body = text[: match.end()], text[match.end() :]
    pattern = field_re(key)

    if not pattern.search(head):
        # Field absent -- insert just before the closing delimiter rather than
        # guessing a position inside the block.
        head = re.sub(
            r"(\r?\n)---(\r?\n)\Z",
            lambda m: "%s%s: %s%s---%s" % (m.group(1), key, value, m.group(1), m.group(2)),
            head,
        )
        new_text = head + body
    else:
        new_text = pattern.sub(lambda m: m.group(1) + value, head, count=1) + body

    if new_text == text:
        return True, None  # already correct

    # newline="" preserves the file's existing line endings, so this does not
    # churn CRLF/LF on Windows checkouts.
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(new_text)

    return True, "%s -> %s" % (key, value)


def main():
    parser = argparse.ArgumentParser(
        description="Configure model and effort for the architect-loop agents.",
        epilog="effort: %s | models: %s (or a full model id)"
        % (", ".join(LEVELS), ", ".join(MODEL_ALIASES)),
    )
    for role in ROLES:
        parser.add_argument("--" + role, choices=LEVELS, help="effort for the %s agent" % role)
        parser.add_argument(
            "--%s-model" % role, metavar="MODEL", help="model for the %s agent" % role
        )
    parser.add_argument("--all", choices=LEVELS, help="set every role's effort to this level")
    parser.add_argument("--agents-dir", default=None, help="directory holding the agent .md files")
    parser.add_argument("--show", action="store_true", help="print current config and exit")
    args = parser.parse_args()

    agents_dir = args.agents_dir or default_agents_dir()

    if not os.path.isdir(agents_dir):
        print("error: agents directory not found: %s" % agents_dir, file=sys.stderr)
        print("Install the agents first, or pass --agents-dir.", file=sys.stderr)
        return 1

    changes = {}
    for role in ROLES:
        effort = getattr(args, role) or args.all
        model = getattr(args, "%s_model" % role)
        if effort:
            changes.setdefault(role, {})["effort"] = effort
        if model:
            changes.setdefault(role, {})["model"] = model

    if args.show or not changes:
        print("agents dir: %s" % agents_dir)
        print("  %-9s %-10s %s" % ("ROLE", "MODEL", "EFFORT"))
        missing = False
        for role, filename in ROLES.items():
            path = os.path.join(agents_dir, filename)
            if not os.path.exists(path):
                print("  %-9s NOT INSTALLED" % role)
                missing = True
                continue
            print(
                "  %-9s %-10s %s"
                % (
                    role,
                    read_field(path, "model") or "(inherit)",
                    read_field(path, "effort") or "(inherits session)",
                )
            )
        if missing:
            print("")
            print("Missing agents inherit the architect session's model and effort.")
        if not args.show:
            print("")
            print("Nothing to do. Pass --builder/--verifier/--auditor (effort),")
            print("--<role>-model (model), or --all.")
        return 0

    failures = 0
    for role, fields in changes.items():
        path = os.path.join(agents_dir, ROLES[role])
        if not os.path.exists(path):
            print("  %-9s SKIPPED -- not installed at %s" % (role, path), file=sys.stderr)
            failures += 1
            continue

        applied = []
        for key in ("model", "effort"):
            if key not in fields:
                continue
            ok, message = write_field(path, key, fields[key])
            if not ok:
                print("  %-9s ERROR: %s" % (role, message), file=sys.stderr)
                failures += 1
            elif message:
                applied.append(message)

        print("  %-9s %s" % (role, ", ".join(applied) if applied else "already correct"))

    if failures:
        print("")
        print("%d role(s) could not be updated." % failures, file=sys.stderr)
        return 1

    print("")
    print("Effort availability depends on the model and is only enforced at")
    print("dispatch time. If a level is rejected, step down one.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
