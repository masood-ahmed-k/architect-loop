# Anti-patterns

Expensive mistakes this loop exists to prevent, each with its counter-move.
Most of these were learned the hard way — they cost real time or real
tokens once, which is why they're written down instead of re-learned.

---

**The lead doing mechanical work inline.** The architect opens a file, makes
a multi-line edit, runs a test, fixes a typo, runs it again — three turns
later it's burned as many tokens as an entire build-and-verify dispatch
would have, and none of that context is reusable next turn because the lead
re-reads its whole conversation every time.
→ *Counter:* the moment you notice you're doing step 2 of a multi-step
mechanical task, stop and dispatch it instead. One dispatch, one report.

**Reading agent transcripts or raw output files.** Pulling a subagent's full
tool-call log, or a saved log file, into the lead's context to "double
check" defeats the entire point of dispatching — you just re-paid for
everything the dispatch was supposed to make cheap.
→ *Counter:* read the completion report. If you don't trust a specific
claim in it, spot-verify that one claim with a cheap direct check (a grep,
a status call, one curl) — not by reading the agent's transcript.

**Watching CI in the foreground.** A foreground watch loop blocks the lead
session on wall-clock time and can exceed tool timeouts on slow runs, for
zero benefit over checking once it's done.
→ *Counter:* background it. Poll status in a background loop or just ask to
be notified; do something else in the meantime.

**Whole-file reads when you needed ten lines.** Reading an entire large file
to understand one function costs the same context whether you needed 1% of
it or all of it.
→ *Counter:* grep for the symbol, read a bounded range around the match. If
the file is genuinely small, reading it whole is fine — the anti-pattern is
reflexively reading whole files as a default habit.

**Re-deriving project facts an agent already needs.** Sending a build agent
into a codebase with no context forces it to spend its own budget
rediscovering paths, ports, baselines, and known gotchas that you already
know — and it may derive them wrong.
→ *Counter:* maintain a project-facts file (`project-facts.md` template) and
paste the relevant slice into every dispatch prompt.

**Trusting a "land as-is" recommendation on a sub-green suite.** A verifier
— especially a fast/cheap one — will sometimes recommend shipping despite a
failing or partially-skipped suite, reasoning that the failures look minor.
This has been how real regressions reached a merge point before being
caught by a second check.
→ *Counter:* the verification-bar rule is absolute: sub-green needs a
*proven* environmental cause or it's not green. No exceptions for a
confident-sounding recommendation.

**The stale-worker (or stale-daemon) blind spot.** Local end-to-end checks
can look fully green while a background worker, daemon, or long-running
process is still executing the code it booted with — not the code you just
merged. A backend change that introduced a circular import once crashed
every *fresh* process while the test suite stayed green, because the
already-running worker never reloaded the broken module.
→ *Counter:* after merging anything a stateful background process depends
on, restart that process onto the merged commit and run one real check
before trusting the green.

**Trusting a suite because "no failures printed."** Live-dependency tests
can silently skip when their dependency isn't reachable, and a suite with
zero failures and forty new skips looks identical to a passing suite at a
glance.
→ *Counter:* compare the exact pass/skip/fail counts to your baseline every
time, not just the exit code.

**Scripts run by path resolving the wrong package.** Running
`python scripts/foo.py` puts `scripts/` on the import path, not the current
working directory — so a script can silently import a stale/different copy
of your package than the one in the directory you think you're in (e.g. a
globally-installed version instead of the one in your worktree).
→ *Counter:* give every path-invoked script an explicit `sys.path` shim (or
equivalent) that inserts the intended project root first, and treat any
script without one as untrustworthy in a multi-worktree setup.

**Stray listeners from a previous run poisoning the next verification.**
Leftover dev-server or test-runner processes from an earlier (especially
cap-killed) session can still be bound to the port your next verification
run needs, producing a confusing failure that looks like a code regression.
→ *Counter:* check for listeners on your stack's known ports before every
verification run, not just after a cap kill — it costs one command.

**Missing one half of a paired drift guard.** When a change affects a
generated artifact that has two consumers (an API schema and a generated
client, a database model and a migration), regenerating only one half looks
locally fine and produces a red CI run for the other — often on a
completely separate check that doesn't obviously point back at your change.
→ *Counter:* whenever a change touches a paired artifact, regenerate and
diff *both* sides in-branch before calling it done; keep the pairs
enumerated in your project-facts file so they're not tribal knowledge.

**Cloud-synced project directories silently resurrecting deleted state.**
A project directory that lives inside a continuously-syncing cloud drive
can bring back directories (old worktrees, deleted branches' working
copies) that were removed in a previous session, because the sync client
restores them from a remote copy.
→ *Counter:* if your repo lives under a sync-managed directory, re-check
for unexpectedly-present directories each session, and treat moving the
repo outside the synced tree as a standing to-do rather than a one-time fix.

**Shell quoting/flag translation across shells.** A command with
shell-specific flags (recursive delete, symlink/junction creation, force
flags) run through the wrong shell translation layer can silently no-op or
spawn an unexpected nested shell instead of erroring — so you think an
operation succeeded when it didn't.
→ *Counter:* run filesystem-structural operations (deleting directory
trees, creating symlinks/junctions) directly in the shell that natively
supports that syntax, and verify the effect afterward rather than trusting
the exit code alone.

**A dependency service dying silently on host sleep/suspend.** Local
container runtimes and similar background services can die when the host
machine sleeps, so a session that resumes after a break may have every
"service is up" assumption from the previous session silently false.
→ *Counter:* one health check at the start of a resumed session, before
running anything that depends on the service.

**A background-worktree agent branching from the wrong base.** An agent
given an isolated/sandboxed worktree may branch from the remote's default
branch rather than your current local main — if local main has commits
the remote doesn't yet have, merging the agent's branch straight in can
silently drop them.
→ *Counter:* pre-create the worktree yourself, branched from local main,
and dispatch the agent into that existing worktree rather than letting it
create its own from a remote ref. Diff-stat before merging any
agent-produced branch you didn't personally branch.

**CLI tool identity silently switching between accounts/profiles.** A
CLI that supports multiple logged-in identities (a git host CLI with
several accounts, a cloud CLI with several profiles) can flip which one is
active between sessions, producing a confusing "not found" or "permission
denied" error that reads like a real problem instead of an auth mix-up.
→ *Counter:* when a repository/resource operation fails with a
not-found/permission error you don't expect, check the CLI's active
identity before debugging anything else.

**A session restart silently changing which checkout is active.**
If your workflow uses a detached/pinned checkout that some other tool
(an IDE, a harness, a service) also touches, a session or service restart
can leave that checkout re-attached to a different branch than you expect
— and anything that mounts or serves from that checkout will then serve
the wrong code with no error at all.
→ *Counter:* after any session or service restart, explicitly re-confirm
(don't assume) which commit/branch the checkout that matters is on.
