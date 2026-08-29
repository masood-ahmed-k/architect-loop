# Cap-parking runbook

Usage caps (5-hour window, weekly all-models cap, or an API budget ceiling)
will hit mid-build sooner or later. The goal is a clean stop that costs zero
rework: committed work and worktree WIP both survive a cap kill; the only
thing you lose is whatever wasn't written to disk yet.

This has been exercised for real (five separate cap kills across one loop)
and every single one resumed cleanly with the pattern below. None required
rebuilding from scratch.

## 1. Detect

A cap notification can arrive as:
- An explicit stop message from the harness ("usage limit reached")
- An agent going silent mid-task with no completion notification
- Your own lead session getting cut off before you finish a turn

Do not wait it out or retry the same call; treat it as a hard stop signal.

## 2. Stop remaining agents

Stop any agents still running (the harness's stop/cancel control for
in-flight background agents). If an agent reports "waiting for a background
run" rather than actually finishing, it is paused, not done: resuming it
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

Do this for every port a build/test agent might have bound: dev server,
test-database proxy, anything the project-facts file lists as
agent-startable. An orphaned listener silently serving stale code is exactly
the failure mode described in `verification-bar.md`'s "restart stateful
services" rule, and it is much easier to introduce during a cap kill than
during a clean merge.

## 4. Restore any stopped services

If the loop's verification recipe stops a shared service to get exclusive
use of a port or queue (e.g., pausing a shared worker process so an e2e run
doesn't race it), restart that service now. Don't leave the environment in
"mid-verification" state indefinitely; the next person (or your next
session) should find it back to normal.

## 5. Confirm the environment is pristine

One batched check: services up, no stray listeners, worktree `git status`
clean or showing only the WIP you expect. This is the same check from
SKILL.md section 0: running it here means the next resume starts from a known-good
baseline instead of inheriting cap-kill wreckage.

## 6. Park

Tell whoever is waiting (the user, or your own memory/state doc) that the
branch is parked: which worktree, which branch, what's committed, what's
uncommitted, and what step of the loop it died on. WIP in the worktree is
safe: it is not lost by parking. Write this down in
`references/session-state.md` (the same file the loop writes at every
merge), so a resumed session finds it in one file read.

## 7. Resume

Resuming is a **fresh dispatch**, not a retry of the old one. Use the
RESUME-after-cap-kill template in `dispatch-templates.md`. The key line is
always the same:

> "Inventory the existing commits and uncommitted WIP first. Absorb it.
> Do not redo it."

A fresh agent that skips this step will often "helpfully" restart the
feature from scratch, discarding correct work and burning the exact tokens
this whole discipline exists to save. The inventory step costs a `git log`
and a `git status`, cheap insurance against that.

## 8. The window-reset resume tax

Symptom: the window resets, you `--resume` the lead session, and the very
first message eats 10-20% of the fresh 5-hour window.

Cause: resuming reloads the **entire transcript**, plus the system prompt
and every connected MCP server's tool definitions, as input to the first
request. The prompt cache TTL (minutes to an hour) is always shorter than a
cap wait, so none of it is cached: the whole context is re-billed as fresh
input at the lead model's weighting. A long Opus session re-read cold is a
five- or six-figure token bill in one message. The transcript is the tax
base; the tax is unavoidable once you choose to resume it.

Counter-moves, in order of preference:

1. **Resume the work, not the transcript.** This runbook already forbids
   re-dispatching a builder's old prompt (section 7); apply the same rule to
   yourself. Park = section 6's state write-down. Resume = a **new** session:
   invoke the skill, read project-facts + the handoff note, continue at the
   recorded step. Cold start costs a few thousand tokens instead of the
   whole history.
2. **If you intend to resume the same session, `/compact` before you
   park**, while you still have budget. After the cap hits you cannot run
   anything, including the compaction that would have made the resume
   cheap.
3. **Already resumed a fat session?** Switch to a cheap model first:
   `/model sonnet` → `/compact` → `/model opus`. The full-context re-read
   happens once, at Sonnet weighting, and Opus takes over a small context.
4. **Shrink the fixed base.** Run `/context` to see how much of every
   message is system prompt + MCP tool definitions; disable MCP servers the
   project doesn't use. This base is re-billed on *every* cache-cold turn,
   not just resumes, which includes any mid-session pause longer than the
   cache TTL.
