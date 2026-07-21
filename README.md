# architect-loop

A Claude Code skill for running a real, multi-week engineering project on a
fraction of the tokens — not by making prompts terser, but by changing *who*
does the work. The lead model (ideally Opus) never touches the mechanical
work at all: it writes specs, dispatches Sonnet subagents to build, Haiku
subagents to verify, reviews the riskiest hunks of the diff, and merges.
Everything expensive about a long agentic session — re-reading a growing
conversation every turn, watching test suites scroll by, holding whole files
in context "just in case" — gets replaced with cold-context dispatches and a
verification bar that treats a subagent's report as a claim, not a fact.

## Real numbers

This isn't a benchmark harness — it's a loop that ran a real production
codebase (a FastAPI + Next.js SaaS backend/frontend, anonymized here) for
about three days of continuous operation. In that window:

- **Shipped**: 7 product features, a retrieval/groundedness eval harness, a
  security-hardened web-research provider (SSRF-safe fetch + extraction), a
  full UI functionality audit with fixes, and a complete CD pipeline
  (build → GHCR publish → SSH deploy → health-check probe).
- **Live test suite grew 953 → 1285, all green** at every merge point — the
  bar only ever moved up, never down.
- **3 real bugs caught before merge** by the verification chain, not after:
  a cache-invalidation bug, a 3-way circular import that crashed *every
  fresh* worker process while local tests stayed green (the stale-worker
  blind spot — see `references/anti-patterns.md`), and an RBAC gap that let
  one persona reach a view it shouldn't have.
- **5 usage-cap kills, 5 clean resumes.** Every single one picked back up
  from committed work and worktree WIP with zero rework, using the
  RESUME-after-cap-kill dispatch pattern in `references/dispatch-templates.md`.

No cherry-picking: this is one continuous engagement, described honestly,
including the parts that went wrong before this loop existed to catch them.

## How it works

```mermaid
sequenceDiagram
    participant O as Opus (architect)
    participant S as Sonnet (builder)
    participant H as Haiku (verifier)

    O->>O: Write spec: worktree, decisions,<br/>known facts, verify bar
    O->>S: Dispatch (build)
    S->>S: Build in worktree, commit as it goes
    S-->>O: Report: commits, gates, numbers
    O->>H: Dispatch (independent verify)
    H->>H: Run checklist vs. exact baselines
    H-->>O: Findings (claims, not facts)
    alt findings found
        O->>S: Dispatch (targeted fix)
        S-->>O: Fix report
        O->>H: Re-verify
        H-->>O: Clean report
    end
    O->>O: Review riskiest hunks only
    O->>O: Merge, push, watch CI (background),<br/>restart stateful services, update memory
```

The architect never runs the test suite inline, never reads a diff line by
line, and never reads a subagent's transcript — it reads reports and
spot-verifies one or two load-bearing claims with a cheap direct check. See
`SKILL.md` for the full loop and `references/` for the depth: dispatch
templates you can copy-paste and fill in, the usage-cap parking runbook, the
verification bar, a catalog of anti-patterns with counters, and a
project-facts template so dispatches carry facts instead of agents
rediscovering them.

## Install

```bash
git clone https://github.com/masood-ahmed-k/architect-loop.git
cp -r architect-loop ~/.claude/skills/architect-loop
```

Then, at the start of a lead/architect session (Opus or your strongest
available model):

```
/architect-loop
```

That loads `SKILL.md` into context. It's deliberately short — depth lives in
`references/`, loaded only when that specific topic comes up, so invoking
the skill doesn't itself burn a large chunk of your budget.

### Per-project setup

Copy `references/project-facts.md` into your own repo (suggested path:
`docs/PROJECT-FACTS.md`) and fill it in once: paths, ports, environment
variables, service topology, current baseline numbers, and known gotchas.
This is what makes dispatch prompts carry facts instead of agents spending
their own budget rediscovering them — and it's the single highest-leverage
file in this whole package. An architect session that skips it will still
work; it will just cost more per dispatch.

Also copy `scripts/quiet.py` somewhere on your path (or into the repo's own
`scripts/`) if you want compressed local test/build output — see the
script's docstring for usage.

## When NOT to use this

- **Tiny tasks.** A one-line fix or a single-file change doesn't need a
  spec, a worktree, and a three-model relay — just make the edit. The loop
  pays for itself on multi-step work, not on everything.
- **No-subagent environments.** If your setup can't dispatch background
  agents at all, the core mechanic (cold-context delegation) isn't
  available. What still transfers: the token mechanics in `SKILL.md` §3
  (targeted reads, output compression, batching, background long tasks),
  the verification bar, and the anti-patterns catalog — all useful even
  working solo in one context.
- **Solo exploratory/throwaway work.** Prototyping, spike code, "let me see
  if this is even possible" — the overhead of specs and verification bars is
  wasted on work you might delete in an hour.
- **When you don't trust the lead model to write a precise spec.** The
  entire loop depends on step 1 (a spec precise enough that a cold-context
  agent doesn't have to guess). If the spec is vague, the dispatch will
  produce something plausible-looking but wrong, and you'll pay for the
  redo. Garbage spec in, garbage build out — same as any delegation.

## How this differs

Two existing tools cover related but distinct ground. Worth knowing both;
neither does what this does, and this doesn't try to do what they do.

**[caveman](https://github.com/JuliusBrussee/caveman)** compresses an
agent's *output* — it rewrites responses to be terser (sentence fragments,
dropped filler) while keeping code and commands byte-exact, with measured
~65% output-token reduction across many agents. It's a prompt-level
technique: one model, one context, talking less. It's honest that input and
reasoning tokens are untouched, so net session savings vary.

**[token-savior](https://github.com/mibayy/token-savior)** attacks a
different layer: symbol-indexed code navigation instead of full-file reads,
persistent cross-session memory, and a large library of Bash-output
compactors (git, test runners, cloud CLIs). It's an MCP server with real
benchmark numbers — a big win on single-context token efficiency, and its
Bash compaction and targeted-read philosophy overlap with pieces of
`SKILL.md` §3.

**architect-loop** doesn't compress a single context — it changes how many
contexts there are and who's expensive in each. The pitch tools above
optimize "one model doing the whole job, using fewer tokens per turn."
This one says the lead model shouldn't be doing most of the job in the
first place: hand mechanical work to a cold-context Sonnet dispatch, hand
checklist verification to a cold-context Haiku dispatch, and reserve the
expensive, ever-growing lead context for judgement calls only. It also ships
something neither of the above does: a **verification discipline** (skips
are findings, sub-green needs a proven cause, verify the verifier) and a
**failure-mode runbook** (cap-kill parking, stale-worker blind spot, drift
guards) distilled from operating this loop on a real production project —
not a token-shaving trick, an operating model. You could reasonably run all
three together: caveman/token-savior-style compression *inside* each
dispatch this loop creates.

## FAQ

**Does this work without Opus as the lead?** Yes, with a caveat: the loop's
value comes from the cost asymmetry between the lead and the dispatched
models. Any capable model can be the architect; the bigger the gap between
its cost/turn and Sonnet/Haiku's, the more this loop saves. If your lead and
builder are the same model and price, you still get the verification bar
and anti-patterns catalog, but the core "spend cold tokens on mechanical
work" saving shrinks.

**Does this work on the API (pay-per-token) instead of a subscription?**
Yes — arguably it's easier to see the win there, since every avoided lead
token and every dispatched-to-a-cheaper-model token is a line item you can
total up directly. The mechanics don't change; only the units the savings
are measured in do.

**Do I need all three model tiers?** No. Two tiers (a lead + one dispatch
model doing both building and verification) still captures most of the
benefit — the biggest single win is *not doing mechanical work in the lead
context at all*, which you get with two tiers. Three tiers adds the
false-positive discipline of a cheap, fast, independent verifier.

**What if my agent runtime doesn't support background dispatch?** Then run
the loop's spec-writing and diff-review discipline manually and sequentially
— write the same precise spec, execute it yourself in a clean context (a new
chat/session rather than the same growing one), and apply the same
verification bar before merging. You lose the parallelism and the
cold-context cost saving, but the "spec precisely, verify honestly, never
trust a claim you haven't checked" discipline still holds.

**Is this specific to Python/JS backends?** No — the loop, the verification
bar, and the anti-patterns are stack-agnostic. `project-facts.md` and
`quiet.py` are the only stack-flavored pieces, and both are templates meant
to be adapted, not used verbatim.

**Why is `SKILL.md` so short?** Because the skill itself has to practice
what it preaches. A skill file that's expensive to load defeats its own
purpose. Depth lives in `references/`, read on demand when that specific
topic — a dispatch, a cap kill, a verification question — actually comes up.

## License

MIT — see `LICENSE`.
