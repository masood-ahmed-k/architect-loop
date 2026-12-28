# Dispatch templates

Five templates: **build**, **independent-verify**, **targeted-fix**,
**RESUME-after-cap-kill**, and **audit**. Each has fill-in slots and a filled
example. Copy the template, fill every `{{SLOT}}`, delete anything that
doesn't apply, and paste the result as the Agent prompt.

## Dispatch with the agent types, not with a bare prompt

Each template names the `subagent_type` to dispatch it with. Those agents live
in this package's `agents/` directory and must be installed to
`~/.claude/agents/` (the installer does this) before the names resolve.

**This is not cosmetic.** The agent definition is the only place `effort` can
be set (the Agent tool has no `effort` parameter), so a dispatch sent as a
bare prompt inherits the architect's own effort level and quietly runs your
cheap model at expensive-model effort. See `SKILL.md` section 2a.

It also shortens every dispatch. The standing hard rules (never push, never
install deps, kill your own processes, commit conventionally, report exact
numbers) now live in the agent's system prompt, so they no longer need to be
retyped into each prompt. The templates below carry only what changes per
dispatch. If you have **not** installed the agents, fall back to
`subagent_type: general-purpose` with `model: sonnet` and paste the rules from
the relevant `agents/*.md` body into the prompt yourself.

One rule that frontmatter **cannot** enforce: "never push/merge." Tool
allowlists gate tools, not shell arguments, so `git push` inside Bash stays
reachable. It remains a prose rule in the builder's system prompt. To harden it
structurally, add a `permissions.deny` rule such as `Bash(git push:*)` in
`settings.json`: that is a session-wide setting, not an agent field.

Placeholder legend used throughout:

- `{{WORKTREE}}`: absolute path to the pre-created worktree the agent works in
- `{{BRANCH}}`: the branch name inside that worktree
- `{{BASELINES}}`: exact current numbers for every gate (test counts, lint
  status) so the agent can tell "held" from "regressed" without guessing
- `{{BASE}}`: the commit the build branched from, so the verifier can diff the
  whole change
- `{{BUILDER_REPORT_VERBATIM}}`: the builder's final report, pasted unedited
- `{{KNOWN_FACTS}}`: environment facts from your project-facts file (paths,
  ports, env vars, service topology) so the agent doesn't rediscover them
- `{{SPEC}}`: the actual feature/task description
- `{{ARCHITECT_DECISIONS}}`: numbered decisions that remove design freedom
  you don't want the agent taking (naming, shape of an API, where state lives)
- `{{COMPRESSOR_CMD}}`: this repo's output-compressor invocation, if it has
  one (e.g. `python scripts/quiet.py -l LABEL -- <command>`); delete the line
  otherwise
- `{{PORTS}}`: ports this dispatch is allowed to bind, so the agent knows
  which ones to confirm free before it reports done

---

## 1. Build

Use for: shipping a feature, a script, a doc, a refactor: anything with a
clear spec and a worktree of its own.

**Dispatch with:** `subagent_type: architect-loop-builder` (sonnet, effort
`medium`). The hard rules live in that agent's system prompt, so do not retype
them here.

```
Work ONLY in {{WORKTREE}} on branch {{BRANCH}}.

HARD RULES (in addition to your standing rules):
- Output bans (active whenever this skill is loaded, non-negotiable): never emit the em dash character (U+2014) or the section sign character (U+00A7) in ANY output: chat replies to the user, code, comments, docs, commit messages, reports, dispatch prompts, and generated deliverables of every format (PDF, DOCX, slides, HTML, anything). Use a comma, colon, parentheses, or plain hyphen instead of an em dash. Write "section 2a" in words instead of a section mark. Copy this rule verbatim into every dispatch prompt so every builder, verifier, and auditor inherits it.

KNOWN ENVIRONMENT FACTS (do not rediscover these):
{{KNOWN_FACTS}}

ARCHITECT DECISIONS (binding, do not redesign these):
{{ARCHITECT_DECISIONS}}

SPEC:
{{SPEC}}

VERIFY BAR before you report done (verification-bar.md has the general
rules, these are the current numbers, and a merge must not lower any of them):
{{BASELINES}}

This repo's output compressor: {{COMPRESSOR_CMD, or delete this line}}
Ports you may use: {{PORTS}}. Confirm they are free when you finish.
```

The report format is fixed by the agent definition, so it is not repeated
here. Hold every report to the standard cap regardless: at most 10 lines plus
the required numbers, outcome first, no restating the spec back, and no quoted
transcripts or pasted raw tool output. If you need something beyond the
standard report, add a single `ALSO REPORT:` line rather than restating the
whole format.

### Filled example

```
Work ONLY in C:\repo\.worktrees\rate-limit-headers on branch
feat/rate-limit-headers.

HARD RULES (in addition to your standing rules):
- Output bans (active whenever this skill is loaded, non-negotiable): never emit the em dash character (U+2014) or the section sign character (U+00A7) in ANY output: chat replies to the user, code, comments, docs, commit messages, reports, dispatch prompts, and generated deliverables of every format (PDF, DOCX, slides, HTML, anything). Use a comma, colon, parentheses, or plain hyphen instead of an em dash. Write "section 2a" in words instead of a section mark. Copy this rule verbatim into every dispatch prompt so every builder, verifier, and auditor inherits it.

KNOWN ENVIRONMENT FACTS:
- Backend venv is at backend/.venv; run pytest with
  backend/.venv/Scripts/python -m pytest from the worktree's backend/ dir.
- Rate limiting middleware lives in app/middleware/rate_limit.py.
- The project uses python scripts/quiet.py to compress verbose output.

ARCHITECT DECISIONS:
1. Emit X-RateLimit-Limit/Remaining/Reset headers on every response the
   middleware touches, not only 429s.
2. Reset value is a Unix timestamp (seconds), not a duration.
3. No new config flag: headers are always on when rate limiting is enabled.

SPEC:
Add standard rate-limit headers to the existing rate-limiting middleware so
API consumers can see their remaining quota. Add unit tests for the header
values at 0/mid/limit quota states.

VERIFY BAR:
ruff check clean · mypy clean · offline pytest currently 412 passed, 12
skipped, which must not drop.

This repo's output compressor: python scripts/quiet.py -l LABEL -- <command>
Ports you may use: 8010. Confirm it is free when you finish.
```

---

## 2. Independent verify

Use for: a checklist pass against a build that just finished. Give exact
expected numbers, not "run the tests."

**Dispatch with:** `subagent_type: architect-loop-verifier` (haiku, effort
`low`). That agent has no edit tools, so its independence is structural rather
than a promise. If Haiku's environment handling proves unreliable for your
stack, override the model per invocation with `model: sonnet`. The effort
setting and the read-only tool list still apply.

```
Work in {{WORKTREE}} on branch {{BRANCH}}.

HARD RULES (in addition to your standing rules):
- Never emit U+2014 (em dash) or U+00A7 (section sign) in any output or file; hyphen/comma/colon instead; write section references in words.

KNOWN ENVIRONMENT FACTS:
{{KNOWN_FACTS}}

CHECKLIST (run each, report the exact observed number/status, not "passed"):
1. {{GATE_1_WITH_EXPECTED_NUMBER}}
2. {{GATE_2_WITH_EXPECTED_NUMBER}}
3. {{GATE_N...}}

BUILDER'S REPORT (every claim below is unproven; check each one yourself, then
read the diff against {{BASE}} for changes it does not mention):
{{BUILDER_REPORT_VERBATIM}}

REPORT: at most 10 lines plus the required numbers. Lead with the verdict.
Do not restate this checklist or the spec; no transcripts or pasted raw
tool output, just the observed number/status per gate.
```

Paste the builder's report word for word. A summary has already dropped the
claims worth checking, and the verifier cannot catch an omission in a report
it never saw.

The distrust-the-builder rule, the skip-is-a-finding rule, the
environmental-vs-regression rule, the self-inflicted-false-positive check, and
the SHIP / FIX-FIRST / UNSURE verdict are all in the agent's system prompt. Do not restate them.

---

## 3. Targeted fix

Use for: acting on findings from a verify pass. Scope it tightly: this is
not a re-open-the-whole-spec dispatch.

**Dispatch with:** `subagent_type: architect-loop-builder`: a fix agent is a
builder with a narrower spec, not a separate role.

```
Work ONLY in {{WORKTREE}} on branch {{BRANCH}}. A verification pass found the
issue(s) below. Fix ONLY these; do not refactor unrelated code, do not
"improve while you're in there."

HARD RULES (in addition to your standing rules):
- Never emit U+2014 (em dash) or U+00A7 (section sign) in any output or file; hyphen/comma/colon instead; write section references in words.

FINDINGS TO FIX:
{{FINDINGS_VERBATIM_FROM_VERIFIER}}

IMPORTANT: verify each finding against the actual code/behavior before
fixing it: verifiers (especially cheap models) sometimes report false
positives from their own environment mistakes. If a finding doesn't
reproduce, say so in your report instead of "fixing" something that wasn't
broken.

KNOWN ENVIRONMENT FACTS:
{{KNOWN_FACTS}}

VERIFY BAR (must still hold after your fix):
{{BASELINES}}

REPORT FORMAT (at most 10 lines plus the required numbers; lead with the
overall outcome; do not restate the findings or the spec; no transcripts
or pasted raw tool output):
- For each finding: reproduced? fix applied (commit hash) or "did not
  reproduce, no change made"
- Verify bar: PASS/FAIL + numbers
```

---

## 4. RESUME after cap-kill

Use immediately after a usage-cap notification stops an agent mid-build. See
`cap-parking.md` for the parking runbook this template resumes from.

**Dispatch with:** `subagent_type: architect-loop-builder`.

```
An earlier agent on branch {{BRANCH}} in {{WORKTREE}} was killed mid-task by
a usage-cap stop, not by finishing. Your FIRST action is to inventory what
already exists: do NOT start the spec over.

HARD RULES (in addition to your standing rules):
- Never emit U+2014 (em dash) or U+00A7 (section sign) in any output or file; hyphen/comma/colon instead; write section references in words.

STEP 1 - inventory (do this before touching anything):
- `git log` on the branch to see what's already committed
- `git status` in the worktree to see uncommitted WIP
- Read the last few commit messages and any in-progress file to understand
  how far the previous agent got

STEP 2 - absorb, don't redo:
- If the previous agent's approach was reasonable, continue it.
- If uncommitted WIP is broken or half-written, decide whether to finish it
  or discard just that hunk: never discard committed work.
- Do not re-run work that's already committed and still passes its gates.

ORIGINAL SPEC (for reference, the work may already be partway done):
{{SPEC}}

KNOWN ENVIRONMENT FACTS:
{{KNOWN_FACTS}}

VERIFY BAR:
{{BASELINES}}

REPORT FORMAT: same as the build template (at most 10 lines plus the
required numbers, outcome first, no restating the spec, no transcripts or
pasted raw tool output), plus a one-line note on what you found already
done vs. what you completed.
```

---

## 5. Audit

Use for: a read-only sweep (security, dead code, a UI pass, a documentation
audit) that reports findings without changing anything: the architect
decides what to act on afterward.

**Dispatch with:** `subagent_type: architect-loop-auditor` (sonnet, effort
`high`). The high effort on a mid-tier model is deliberate: finding the gap
nobody specified is judgement work, and it is the clearest case in this loop
where cheap-model-plus-high-effort beats the reverse.

```
Work against {{WORKTREE}} (or the primary checkout if there is no worktree
for this).

HARD RULES (in addition to your standing rules):
- Never emit U+2014 (em dash) or U+00A7 (section sign) in any output or file; hyphen/comma/colon instead; write section references in words.

SCOPE:
{{AUDIT_SCOPE, e.g. "every button/action in the /settings UI: does it do
what its label says, does it handle the empty/error state honestly, is
there a loading state"}}

KNOWN ENVIRONMENT FACTS:
{{KNOWN_FACTS}}

REPORT: at most 10 lines plus the required numbers. Lead with the top
finding. Do not restate this scope back; no transcripts or pasted raw
tool output.
```

The severity grouping and the "checked and clean" coverage list are in the
agent's system prompt. Do not restate them; the 10-line cap above applies on
top of them.
