# project-facts.md (template)

Copy this into your own repo (suggested path: `docs/PROJECT-FACTS.md`) and
fill it in once. The whole point is that a dispatch prompt can paste the
relevant section instead of an agent spending its own budget rediscovering
paths, ports, and baselines — or worse, guessing them wrong.

Keep it current: update it at merge time the same way you'd update a
changelog. Stale facts are worse than no facts, because an agent will trust
them.

Delete any section that doesn't apply to your stack. Add sections freely —
this is a starting shape, not a schema.

---

## Dispatch effort

The effort level each dispatched role runs at. Fill this in and the architect
stops asking — see `SKILL.md` §0a. Levels: `low` · `medium` · `high` ·
`xhigh` · `max`.

- Builder: `{{LEVEL}}` (suggested: `medium` — it executes a spec you already
  reasoned through)
- Verifier: `{{LEVEL}}` (suggested: `low` — it runs a checklist whose expected
  numbers you already supplied)
- Auditor: `{{LEVEL}}` (suggested: `high` — finding an unspecified gap is
  judgement work, and this is the case where a cheap model at high effort
  earns its keep)

Apply with
`python scripts/configure-agents.py --builder <level> --verifier <level>`,
check with `--show`. The same script sets models (`--auditor-model opus`) if
you want a role on a different tier than the default. If a level is rejected
at dispatch time, the model does not offer it — step down one and note that
here so nobody retries it.

## Paths

- Repo root: `{{ABSOLUTE_PATH}}`
- Where worktrees are created: `{{PATH_OR_CONVENTION}}`
- Backend root / frontend root / other top-level components: `{{PATHS}}`
- Virtualenv / dependency install location(s): `{{PATH}}`
- Any script that must be run "by path" and why (see the sys.path-shim
  anti-pattern): `{{SCRIPT_PATH}} — {{WHY}}`

## Environment variables

List every env var a build/verify agent needs to set, with the value used
locally (redact real secrets — use a placeholder and point to where the
real value lives):

- `{{VAR_NAME}}` = `{{LOCAL_VALUE_OR_PLACEHOLDER}}` — `{{WHAT_IT_CONTROLS}}`

## Service topology

For every service a full verification run depends on:

- `{{SERVICE_NAME}}` (e.g. database, cache, queue, worker) — how to check
  it's up (`{{HEALTH_CHECK_COMMAND}}`), how to start it
  (`{{START_COMMAND}}`), how to stop it (`{{STOP_COMMAND}}`), and the port(s)
  it uses: `{{PORTS}}`.
- Which services need a restart after a merge that touches their code path
  (see the stale-worker anti-pattern): `{{SERVICE_LIST}}`.

## Ports agents commonly bind

List every port a build or e2e agent might start a listener on, so cap-kill
cleanup and pre-run stray-listener checks know what to check:

- `{{PORT}}` — `{{WHAT_RUNS_THERE}}`

## Current baselines (update at every merge)

The exact numbers a verify agent should compare against — not "tests pass,"
the actual counts:

- Lint / format / type-check: `{{CLEAN or KNOWN EXCEPTIONS}}`
- Offline test suite: `{{N passed, M skipped}}`
- Live-dependency test suite: `{{N passed, M skipped}}` (skips are findings —
  see verification-bar.md)
- Frontend unit tests: `{{N}}`
- End-to-end suite: `{{N specs}}`
- Any other gate specific to this repo: `{{...}}`

## Paired drift guards

Enumerate every generated-artifact pair so nobody forgets the second half:

- `{{ARTIFACT_A}}` ↔ `{{ARTIFACT_B}}` — regenerate command for each:
  `{{CMD_A}}` / `{{CMD_B}}`.

## Verification recipe

The exact, copy-pasteable sequence for a full/live verification run —
including quota resets, which shared service to pause, which env vars to
set in the same shell call, and the pool/mode flags your stack needs (e.g. a
task-queue worker that needs a specific concurrency pool on your OS):

```
{{STEP-BY-STEP COMMANDS}}
```

And the cleanup sequence afterward (kill PIDs, confirm no stray listeners,
restart anything paused, confirm services back up):

```
{{CLEANUP COMMANDS}}
```

## Known gotchas

Repo-specific traps not already covered by the generic `anti-patterns.md` —
keep each to 1-3 lines: what happens, why, the fix.

1. `{{GOTCHA}}`
2. `{{GOTCHA}}`

## Where things live

Pointers, not copies — the roadmap doc, the architecture decision log, the
review-history folder, whatever your repo already has:

- `{{DOC}}` — `{{WHAT_IT_COVERS}}`
