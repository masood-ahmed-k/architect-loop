# Cap-parking runbook

Usage caps (5-hour window, weekly all-models cap, or an API budget ceiling)
will hit mid-build sooner or later. The goal is a clean stop that costs zero
rework — committed work and worktree WIP both survive a cap kill; the only
thing you lose is whatever wasn't written to disk yet.

This has been exercised for real (five separate cap kills across one loop)
and every single one resumed cleanly with the pattern below. None required
rebuilding from scratch.

## 1. Detect

A cap notification can arrive as:
- An explicit stop message from the harness ("usage limit reached")
- An agent going silent mid-task with no completion notification
- Your own lead session getting cut off before you finish a turn

Do not wait it out or retry the same call — treat it as a hard stop signal.

## 2. Stop remaining agents

Stop any agents still running (the harness's stop/cancel control for
in-flight background agents). If an agent reports "waiting for a background
run" rather than actually finishing, it is paused, not done — resuming it
later (send it a message to continue) is different from a cap kill and
doesn't need this runbook.

## 3. Kill orphaned processes by port

Agents that were mid-e2e-test or mid-dev-server almost always leave a
listener behind when they're killed rather than exiting cleanly. Before
doing anything else, check the ports your stack uses and kill anything
still listening:

```powershell
# Windows / PowerShell
Get-NetTCPConnection -LocalPort <PORT> -State Listen |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
```

```bash
# macOS / Linux
lsof -ti tcp:<PORT> | xargs -r kill -9
```

Do this for every port a build/test agent might have bound — dev server,
test-database proxy, anything the project-facts file lists as
agent-startable. An orphaned listener silently serving stale code is exactly
the failure mode described in `verification-bar.md`'s "restart stateful
services" rule, and it is much easier to introduce during a cap kill than
during a clean merge.

## 4. Restore any stopped services

If the loop's verification recipe stops a shared service to get exclusive
use of a port or queue (e.g., pausing a shared worker process so an e2e run
doesn't race it), restart that service now. Don't leave the environment in
"mid-verification" state indefinitely — the next person (or your next
session) should find it back to normal.

## 5. Confirm the environment is pristine

One batched check: services up, no stray listeners, worktree `git status`
clean or showing only the WIP you expect. This is the same check from
SKILL.md §0 — running it here means the next resume starts from a known-good
baseline instead of inheriting cap-kill wreckage.

## 6. Park

Tell whoever is waiting (the user, or your own memory/state doc) that the
branch is parked: which worktree, which branch, what's committed, what's
uncommitted, and what step of the loop it died on. WIP in the worktree is
safe — it is not lost by parking.

## 7. Resume

Resuming is a **fresh dispatch**, not a retry of the old one. Use the
RESUME-after-cap-kill template in `dispatch-templates.md`. The key line is
always the same:

> "Inventory the existing commits and uncommitted WIP first. Absorb it.
> Do not redo it."

A fresh agent that skips this step will often "helpfully" restart the
feature from scratch, discarding correct work and burning the exact tokens
this whole discipline exists to save. The inventory step costs a `git log`
and a `git status` — cheap insurance against that.
