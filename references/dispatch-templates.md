# Dispatch templates

Five templates: **build**, **independent-verify**, **targeted-fix**,
**RESUME-after-cap-kill**, and **audit**. Each has fill-in slots and a filled
example. Copy the template, fill every `{{SLOT}}`, delete anything that
doesn't apply, and paste the result as the Agent prompt.

Placeholder legend used throughout:

- `{{WORKTREE}}` — absolute path to the pre-created worktree the agent works in
- `{{BRANCH}}` — the branch name inside that worktree
- `{{BASELINES}}` — exact current numbers for every gate (test counts, lint
  status) so the agent can tell "held" from "regressed" without guessing
- `{{KNOWN_FACTS}}` — environment facts from your project-facts file (paths,
  ports, env vars, service topology) so the agent doesn't rediscover them
- `{{SPEC}}` — the actual feature/task description
- `{{ARCHITECT_DECISIONS}}` — numbered decisions that remove design freedom
  you don't want the agent taking (naming, shape of an API, where state lives)

---

## 1. Build

Use for: shipping a feature, a script, a doc, a refactor — anything with a
clear spec and a worktree of its own.

```
You are a Sonnet build agent working ONLY in {{WORKTREE}} on branch {{BRANCH}}.
Do not touch any other directory. Do not push, do not merge, do not run
`git worktree` commands yourself.

HARD RULES:
- Never install/upgrade dependencies (no npm install / pip install) unless
  the spec explicitly says to — worktrees often share a linked dependency
  directory and a fresh install can break every other worktree.
- Kill any process you start (dev servers, background test runners) before
  you finish, and confirm nothing is left listening on the ports you used.
- Commit as you go with conventional commit messages; do not squash or
  amend history you didn't create.
- If something in the spec is ambiguous, make the smallest reasonable
  decision, note it in your final report, and keep going — do not stall
  waiting for clarification.

KNOWN ENVIRONMENT FACTS (do not rediscover these):
{{KNOWN_FACTS}}

ARCHITECT DECISIONS (binding — do not redesign these):
{{ARCHITECT_DECISIONS}}

SPEC:
{{SPEC}}

VERIFY BAR before you report done (see verification-bar.md for the general
rules — these are the current numbers, a merge must not lower any of them):
{{BASELINES}}

Wrap every verbose command in the output compressor if the repo has one
(`python scripts/quiet.py -l LABEL -- <command>`); otherwise summarize
long output yourself rather than pasting it raw.

REPORT FORMAT (exact numbers, not "tests pass"):
- Commits made (hashes + one-line summaries)
- Files touched (paths only, not diffs)
- Each verify-bar gate: PASS/FAIL + the actual number observed
- Any decision you made that wasn't in ARCHITECT DECISIONS
- Anything you could not verify and why
```

### Filled example

```
You are a Sonnet build agent working ONLY in
C:\repo\.worktrees\rate-limit-headers on branch feat/rate-limit-headers.
Do not touch any other directory. Do not push, do not merge, do not run
`git worktree` commands yourself.

HARD RULES:
- Never install/upgrade dependencies unless the spec says to.
- Kill any process you start before you finish; confirm nothing is left
  listening on port 8010.
- Commit as you go with conventional commit messages.
- If ambiguous, make the smallest reasonable decision and note it.

KNOWN ENVIRONMENT FACTS:
- Backend venv is at backend/.venv; run pytest with
  backend/.venv/Scripts/python -m pytest from the worktree's backend/ dir.
- Rate limiting middleware lives in app/middleware/rate_limit.py.
- The project uses python scripts/quiet.py to compress verbose output.

ARCHITECT DECISIONS:
1. Emit X-RateLimit-Limit/Remaining/Reset headers on every response the
   middleware touches, not only 429s.
2. Reset value is a Unix timestamp (seconds), not a duration.
3. No new config flag — headers are always on when rate limiting is enabled.

SPEC:
Add standard rate-limit headers to the existing rate-limiting middleware so
API consumers can see their remaining quota. Add unit tests for the header
values at 0/mid/limit quota states.

VERIFY BAR:
ruff check clean · mypy clean · offline pytest currently 412 passed, 12
skipped — must not drop.

REPORT FORMAT:
- Commits made (hashes + one-line summaries)
- Files touched
- Each gate: PASS/FAIL + observed number
- Any decision made outside the three above
- Anything unverified and why
```

---

## 2. Independent verify

Use for: a Haiku (or Sonnet, if Haiku's environment handling is unreliable
for this stack) checklist pass against a build that just finished. Give exact
expected numbers, not "run the tests."

```
You are an independent verification agent. You did NOT build this code —
verify it as a skeptical outsider would. Work in {{WORKTREE}} on branch
{{BRANCH}}. Do not fix anything you find; report it.

KNOWN ENVIRONMENT FACTS:
{{KNOWN_FACTS}}

CHECKLIST (run each, report the exact observed number/status — not "passed"):
1. {{GATE_1_WITH_EXPECTED_NUMBER}}
2. {{GATE_2_WITH_EXPECTED_NUMBER}}
3. {{GATE_N...}}

RULES:
- A skipped test is a FINDING, not a pass. Report the skip and why, if
  discoverable.
- If a suite is sub-green, do not recommend "land as-is" — report the exact
  failure and whether you can tell if it's environmental (e.g., a service
  that wasn't running) vs. a real regression.
- Double-check your own environment setup against KNOWN ENVIRONMENT FACTS
  before reporting a failure as a code problem — wrong request shapes, wrong
  ports, and wrong process pools are common self-inflicted false positives.

REPORT FORMAT:
- Each checklist item: expected vs. observed, PASS/FAIL/SKIP
- Any finding, with enough detail (file, line, exact error text) for a fix
  agent to act without re-deriving it
- Overall recommendation: SHIP / FIX-FIRST / UNSURE (never "land as-is" for
  a sub-green suite — say UNSURE and hand it back instead)
```

---

## 3. Targeted fix

Use for: acting on findings from a verify pass. Scope it tightly — this is
not a re-open-the-whole-spec dispatch.

```
You are a Sonnet fix agent working ONLY in {{WORKTREE}} on branch {{BRANCH}}.
A verification pass found the issue(s) below. Fix ONLY these; do not refactor
unrelated code, do not "improve while you're in there."

FINDINGS TO FIX:
{{FINDINGS_VERBATIM_FROM_VERIFIER}}

IMPORTANT: verify each finding against the actual code/behavior before
fixing it — verifiers (especially cheap models) sometimes report false
positives from their own environment mistakes. If a finding doesn't
reproduce, say so in your report instead of "fixing" something that wasn't
broken.

KNOWN ENVIRONMENT FACTS:
{{KNOWN_FACTS}}

VERIFY BAR (must still hold after your fix):
{{BASELINES}}

REPORT FORMAT:
- For each finding: reproduced? fix applied (commit hash) or "did not
  reproduce, no change made"
- Verify bar: PASS/FAIL + numbers
```

---

## 4. RESUME after cap-kill

Use immediately after a usage-cap notification stops an agent mid-build. See
`cap-parking.md` for the parking runbook this template resumes from.

```
An earlier agent on branch {{BRANCH}} in {{WORKTREE}} was killed mid-task by
a usage-cap stop, not by finishing. Your FIRST action is to inventory what
already exists — do NOT start the spec over.

STEP 1 — inventory (do this before touching anything):
- `git log` on the branch to see what's already committed
- `git status` in the worktree to see uncommitted WIP
- Read the last few commit messages and any in-progress file to understand
  how far the previous agent got

STEP 2 — absorb, don't redo:
- If the previous agent's approach was reasonable, continue it.
- If uncommitted WIP is broken or half-written, decide whether to finish it
  or discard just that hunk — never discard committed work.
- Do not re-run work that's already committed and still passes its gates.

ORIGINAL SPEC (for reference — the work may already be partway done):
{{SPEC}}

KNOWN ENVIRONMENT FACTS:
{{KNOWN_FACTS}}

VERIFY BAR:
{{BASELINES}}

REPORT FORMAT: same as the build template, plus a one-line note on what you
found already done vs. what you completed.
```

---

## 5. Audit

Use for: a read-only sweep (security, dead code, a UI pass, a documentation
audit) that reports findings without changing anything — the architect
decides what to act on afterward.

```
You are a Sonnet audit agent. Read-only: do not edit, commit, or run anything
destructive. Work against {{WORKTREE}} (or the primary checkout if there is
no worktree for this).

SCOPE:
{{AUDIT_SCOPE — e.g. "every button/action in the /settings UI: does it do
what its label says, does it handle the empty/error state honestly, is
there a loading state"}}

KNOWN ENVIRONMENT FACTS:
{{KNOWN_FACTS}}

REPORT FORMAT:
- Findings grouped by severity (blocker / should-fix / nice-to-have)
- For each: exact location (file:line or page/route), what's wrong, and a
  one-line suggested fix — but do not apply it
- An explicit "did not find an issue with" list for the areas you checked
  and were clean, so the architect knows coverage, not just complaints
```
