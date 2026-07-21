#!/usr/bin/env python3
"""quiet.py - run a command, surface only what matters.

Verbose tool output (a pytest run over hundreds of tests, mypy, vitest, a
production build) floods an agent's context window when run locally. This
wrapper captures the output and prints only the summary on success, or a
bounded head+tail slice on failure. The child's exit code is passed through
unchanged, so `&&` chaining and pass/fail detection still work.

Pure stdlib, cross-platform (Windows/macOS/Linux). This is a *local* dev aid
only - CI should keep running the raw commands so its logs stay complete.

Usage:
    python scripts/quiet.py [-l LABEL] [--ok N] [--head N] [--tail N] -- CMD...

Examples:
    python scripts/quiet.py -l pytest -- pytest -q --tb=line
    python scripts/quiet.py -l mypy   -- mypy app tests
    python scripts/quiet.py -l vitest -- npm run test
    python scripts/quiet.py -l build  -- npm run build

On exit 0:  prints the last --ok lines (default 6) - the summary.
On failure: prints the first --head (default 12) + last --tail (default 40)
            lines, eliding the middle. Re-run the bare command (no wrapper)
            when you need the full traceback to debug - don't fight the
            elision, it is intentionally lossy.

Flags:
    -l, --label   name shown in the [quiet] line (defaults to the command)
    --ok N        lines to show on success (default 6)
    --head N      lines to show from the start of a failure (default 12)
    --tail N      lines to show from the end of a failure (default 40)
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import time

DEFAULTS = {"ok": 6, "head": 12, "tail": 40}


def parse(argv: list[str]) -> tuple[str | None, int, int, int, list[str]]:
    if "--" not in argv:
        sys.exit(
            "quiet.py: missing '--' before the command.\n"
            "  e.g. python scripts/quiet.py -l pytest -- pytest -q --tb=line"
        )
    sep = argv.index("--")
    opts, cmd = argv[:sep], argv[sep + 1 :]
    label: str | None = None
    n = dict(DEFAULTS)
    i = 0
    while i < len(opts):
        a = opts[i]
        if a in ("-l", "--label"):
            label = opts[i + 1]
            i += 2
        elif a in ("--ok", "--head", "--tail"):
            n[a.lstrip("-")] = int(opts[i + 1])
            i += 2
        else:
            sys.exit(f"quiet.py: unknown option {a!r}")
    if not cmd:
        sys.exit("quiet.py: empty command after '--'")
    return label, n["ok"], n["head"], n["tail"], cmd


def main() -> int:
    # Captured tool output is UTF-8; make sure we can print it on any console
    # (Windows terminals default to a narrower codepage).
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except (AttributeError, ValueError):
        pass

    label, ok, head, tail, cmd = parse(sys.argv[1:])
    label = label or cmd[0]

    # Resolve the executable ourselves (respects PATHEXT, so npm.cmd / ruff.exe
    # both work) and run with shell=False. Routing through cmd.exe/sh is
    # unreliable across platforms - its PATH need not match the launching
    # shell's, and on Windows it can't run npm.ps1.
    exe = shutil.which(cmd[0]) or cmd[0]
    argv = [exe, *cmd[1:]]

    started = time.perf_counter()
    try:
        proc = subprocess.run(
            argv,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:  # not found / not executable
        print(f"[quiet] FAIL {label} - cannot run {cmd[0]!r}: {exc}")
        return 127
    secs = time.perf_counter() - started

    lines = (proc.stdout or "").splitlines()
    while lines and not lines[-1].strip():  # trim trailing blank lines
        lines.pop()
    total = len(lines)

    out: list[str] = []
    if proc.returncode == 0:
        shown = lines[-ok:] if ok > 0 else []
        if shown:
            out.append(f"[quiet] PASS {label} ({secs:.1f}s) - last {len(shown)} of {total} line(s):")
            out.extend(shown)
        else:
            out.append(f"[quiet] PASS {label} ({secs:.1f}s) - ok, no output")
    else:
        if total <= head + tail:
            out.append(f"[quiet] FAIL {label} exit {proc.returncode} ({secs:.1f}s) - full output ({total} line(s)):")
            out.extend(lines)
        else:
            elided = total - head - tail
            out.append(
                f"[quiet] FAIL {label} exit {proc.returncode} ({secs:.1f}s) - "
                f"head {head} + tail {tail} of {total} line(s):"
            )
            out.extend(lines[:head])
            out.append(f"   ... {elided} line(s) elided - re-run the bare command for full output ...")
            out.extend(lines[-tail:])

    print("\n".join(out))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
