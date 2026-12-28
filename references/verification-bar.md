# Verification bar

The bar a change must clear before the architect merges it. It exists
because "the agent said it's green" is not evidence: it's a claim, and
claims get verified.

## The never-merge-below-this bar

Adapt the specific gates to your stack, but the shape is fixed:

- **Static gates clean**: linter, formatter-check, type-checker, all with
  zero findings, not "only pre-existing ones."
- **Full offline test suite** at or above the last known baseline count.
  Never merge on "no failures" alone: compare the actual pass/skip/fail
  counts to the baseline in your project-facts file. A suite that quietly
  lost 40 tests to a collection error still prints "no failures."
- **Any live-dependency suite** (real database, real queue, real external
  service) run with its actual dependencies up, not mocked, not skipped.
  See "skips are findings" below.
- **Any generated-artifact drift guards** your project has (OpenAPI spec vs.
  hand-written docs, generated client types vs. the server schema, database
  migration vs. model state): regenerate and diff in-branch. Missing one is
  usually invisible locally and a red CI run remotely, which costs more
  round-trip time than just running the generator.
- **End-to-end / integration tests** for anything user-facing that changed,
  run against the merged code, not an old build.
- **After merging anything a long-running stateful service depends on**
  (a worker, a daemon, a background processor): restart that service onto
  the merged code and run one real check that exercises the changed path.
  See the worker-blind-spot anti-pattern below; this single step has caught
  a merge that crashed every fresh worker process while local tests stayed
  green because the old worker process was still running the pre-merge code.

## Skips are findings, not passes

A skipped test is not a pass. It is a finding: "this gate did not run,"
which is strictly worse than either outcome you actually wanted. Common
causes: a live dependency wasn't reachable, an environment variable wasn't
set, a test collection error silently excluded a whole file. Any of these
can hide a real regression behind a suite that "shows no failures."

Concretely: check the exact reported counts (`N passed, M skipped`) against
your baseline every time, not just the exit code. If skips went up, treat it
as a red build until you know why.

## Environment-honest end-to-end specs

Don't write an e2e assertion that only passes because your local environment
happens to have long-lived data (a seeded database, a cached fixture) that a
fresh environment, or CI, won't have. Branch on the actual state
(populated vs. empty, authenticated vs. not) and assert the real fallback
behavior for both. An assertion that only works against your machine's
accumulated state isn't testing the feature: it's testing your history.

## The builder's report is unproven

A builder's report is its own account of its own work. Hand it to the verifier
as a list of claims to test, never as background to rely on. Two checks, and
the second is the one that gets skipped:

1. **Is each claim true?** Check it against the diff, the files, or the
   running code. "Removed the old notice" means looking for the notice.
2. **Is anything missing from the report?** Read the diff for changes the
   builder never mentioned, removals above all.

This has paid for itself: on a page rewrite, a verifier told to treat every
claim as unproven found that a sentence the builder listed as removed was
still on the page, and that four other sentences had gone without a mention.

## Trust rules for verifier findings

A verifier (especially a cheap model doing checklist verification) reports
**claims**, not facts. Before dispatching a fix:

1. **Re-derive the finding against the actual code or a direct check.**
   Cheap-model verifiers have produced false-positive "critical regressions"
   from their own environment mistakes: wrong request payload shapes, wrong
   process pool settings, a port that was still in use from a previous run.
   A finding that doesn't reproduce when you check it directly gets
   dropped, not fixed.
2. **Never accept "recommend land as-is" on a sub-green suite.** Either the
   verifier can point to a specific, provable environmental cause (a service
   that wasn't running, a fixture that wasn't loaded): in which case fix
   the environment and re-run, or the failure is real and gets fixed. There
   is no third option where a sub-green suite ships anyway because a model
   was optimistic about it. See `anti-patterns.md` for why this specific
   failure mode is expensive to let slide.
3. **A verdict of "unsure" from a verifier is useful; force-fitting it to
   SHIP or FIX isn't.** If the verifier can't tell whether something is
   environmental, escalate (a second, more capable check) rather than
   picking the convenient interpretation.

## Restart stateful services onto merged code before trusting green

Repeat, because it's the single most expensive gotcha to skip: any service
that holds process state and executes changed code (a background worker, a
long-running daemon, a cache warmed at boot) must be restarted onto the
merged commit before you trust a green post-merge check. A check that runs
against a stale process can look identical to a check that ran against the
real thing right up until the stale process silently swallows a broken code
path.
