# Launch playbook

A practical, ordered guide for distributing architect-loop. Everything here
is a draft or a command for the owner to run by hand. Nothing in this file
posts anything automatically.

## 1. Repo topics (gh CLI)

Run once from the repo root:

```
gh repo edit masood-ahmed-k/architect-loop --add-topic claude-code --add-topic claude --add-topic claude-skills --add-topic ai-agents --add-topic llm --add-topic token-optimization --add-topic subagents --add-topic developer-tools
```

## 2. Awesome-list entries

One-liners ready to paste. Each list has its own CONTRIBUTING format
(alphabetical order, category placement, description length), so read the
target list's CONTRIBUTING.md and adjust before opening the PR.

Target lists:

- [awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code)
- [awesome-claude-prompts](https://github.com/langgptai/awesome-claude-prompts)
- [awesome-ai-agents](https://github.com/e2b-dev/awesome-ai-agents)

Entry (adjust to each list's house style):

```
- [architect-loop](https://github.com/masood-ahmed-k/architect-loop) - Token-lean architect discipline for Claude Code: the lead model specs and reviews, cheaper models build and verify. Does not reduce total tokens; moves ~90% of them to cheaper, non-compounding contexts.
```

Shorter variant if the list caps description length:

```
- [architect-loop](https://github.com/masood-ahmed-k/architect-loop) - Lead model architects, cheaper models build and verify; ~90% of tokens move to cheaper cold contexts.
```

## 3. Show HN draft

Title options, strongest first:

1. Show HN: A Claude Code skill that doesn't reduce tokens, it moves them to cheaper models
2. Show HN: architect-loop - Opus specs, Sonnet builds, Haiku verifies
3. Show HN: Running a real codebase on Claude Code with 90% of tokens on cheaper models

Body (about 190 words):

> architect-loop is a Claude Code skill that encodes an operating discipline
> rather than a prompt trick: the lead model (ideally Opus) never touches
> mechanical work. It writes specs, dispatches Sonnet subagents to build and
> Haiku subagents to verify, reviews the riskiest hunks of the diff, and
> merges.
>
> The honest pitch is that it does not reduce total tokens. Running three
> contexts instead of one can mean more raw text processed for the same unit
> of work. What changes is where the tokens land: roughly 90%+ of the volume
> moves to Sonnet and Haiku, priced about 2-5x cheaper per token than Opus at
> today's rates, and those tokens sit in cold contexts that never compound
> the way a growing lead conversation does.
>
> The numbers in the README are from one real ~3-day engagement on a
> production FastAPI + Next.js codebase, not a benchmark: 7 features shipped,
> the live test suite grew from 953 to 1285 (green at every merge), 3 real
> bugs caught before merge by the verification chain, and 5 usage-cap kills
> with 5 clean resumes.
>
> Happy to answer questions about what went wrong before the loop existed.

## 4. r/ClaudeAI post draft

Title: I stopped letting Opus do the typing. A skill that moves ~90% of tokens to Sonnet and Haiku.

> I kept burning through usage caps by letting the lead model do everything
> inline: reading files "just in case", watching test output scroll by,
> re-reading a growing conversation every single turn.
>
> So I wrote architect-loop, a Claude Code skill that enforces a different
> split: Opus writes specs and reviews the risky parts of the diff, Sonnet
> subagents build in cold contexts, Haiku subagents verify, and a subagent's
> report is treated as a claim, not a fact.
>
> To be clear about what it is not: it does not reduce total tokens. It moves
> them. About 90%+ of the volume lands on Sonnet and Haiku (2-5x cheaper per
> token than Opus right now) in contexts that never compound.
>
> Real numbers from one ~3-day engagement on a production codebase are in the
> README: 7 features, tests 953 to 1285, 3 bugs caught before merge, 5/5
> clean resumes after usage-cap kills.
>
> Repo: https://github.com/masood-ahmed-k/architect-loop

## 5. X/Twitter thread outline

1. Hook: "My Claude Code skill doesn't reduce tokens. It moves them. That
   distinction cut my real bill anyway. Here's how." Link to repo.
2. The problem: a lead session re-reads its entire conversation every turn.
   Cost compounds triangularly. Ten turns of inline work can cost 25x+ what
   a cold-context dispatch does, before price tiers even enter it.
3. The split: Opus specs and reviews, Sonnet builds, Haiku verifies. The
   lead never touches mechanical work, and a subagent's report is a claim,
   not a fact.
4. Real numbers, one ~3-day production engagement: 7 features shipped,
   test suite 953 to 1285 and green at every merge, 3 real bugs caught
   before merge (including a circular import that only crashed fresh
   workers).
5. The honest part: total tokens can go UP. But 90%+ land on models 2-5x
   cheaper, in cold contexts that don't compound. Two effects stack; that
   is the whole trick.
6. Close: it's a skill, install takes one command, MIT licensed. Repo link
   plus the demo GIF.

## 6. Launch checklist (in order)

- [ ] Demo GIF or SVG at the top of the README. This lands BEFORE any post
      goes out; every link below leads to the README, and a wall of text
      converts worse than thirty seconds of watching the loop run.
- [ ] Social preview image set on the GitHub repo settings.
- [ ] Set repo topics (section 1).
- [ ] Tag and publish the v1.1.0 release on GitHub.
- [ ] Open awesome-list PRs (section 2), each following that list's
      CONTRIBUTING format.
- [ ] Show HN post (section 3). Weekday morning US time tends to do best.
- [ ] r/ClaudeAI post (section 4), same day or the day after.
- [ ] X thread (section 5), linking whichever of the above got traction.
- [ ] Watch issues and comment threads for the first 48 hours; the honest
      "it moves tokens, it doesn't save them" framing invites good-faith
      pushback, and answering it well is part of the launch.

All posting is manual and done by the owner. Nothing here automates
publication, and none of the drafts should be posted by an agent.
