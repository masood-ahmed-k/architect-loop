# session-state.md (template)

Purpose: this file is the architect's cross-session memory. The architect
WRITES it at every merge (loop step 5), before usage-cap parking, and at
session end. A new session READS it in section 0 step 1 and resumes from one
file read instead of re-deriving state.

Copy this into your own repo (suggested path: `docs/SESSION-STATE.md`) and
overwrite it in place at each write point below.

---

## Last updated

`{{DATE}}` at commit `{{COMMIT_HASH}}` (the architect's HEAD when this was
written, not the worktree tip).

## Branch and worktree map

Every branch and worktree currently in play and what each is for:

- `{{BRANCH_NAME}}` at `{{WORKTREE_PATH}}` - `{{WHAT_ITS_FOR}}`

## Last merged

- `{{COMMIT_HASH}}` - `{{ONE_LINE_SUMMARY}}`

## Baseline numbers

The exact numbers the verify bar quotes, copied from project-facts once
current (see `references/project-facts.md`):

- Test count: `{{N passed, M skipped}}`
- Lint: `{{CLEAN or KNOWN EXCEPTIONS}}`
- Build: `{{CLEAN or KNOWN EXCEPTIONS}}`
- Any other suite the verify bar quotes: `{{...}}`

## In-flight work

- Unit of work: `{{DESCRIPTION}}`
- Worktree: `{{PATH}}`
- Commits so far: `{{HASHES}}`
- Exactly what remains: `{{REMAINING_STEPS}}`

## Next planned dispatch

Two or three lines an architect could turn into a spec without re-deriving
context:

- `{{LINE}}`

## Open questions for the user

- `{{QUESTION}}`

## Session gotchas

Discovered this session; promote durable ones to your project-facts file
(suggested path `docs/PROJECT-FACTS.md`) so they survive past this file's
next overwrite:

1. `{{GOTCHA}}`

---

Stale state is worse than no state, so overwrite this file fully at each
write point rather than appending. Keep it under one screen. Durable facts
belong in your project-facts file; only volatile, in-flight state lives
here.
