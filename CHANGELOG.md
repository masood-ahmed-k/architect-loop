# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Distrust-the-builder rule: the verifier now treats every claim in the
  builder's report as unproven, and reads the diff for changes the report
  leaves out. Wired into the verifier agent, the independent-verify template
  (new `{{BUILDER_REPORT_VERBATIM}}` and `{{BASE}}` slots), the verification
  bar, and the loop in `SKILL.md`.

## [1.1.0] - 2026-08-29

### Added

- `scripts/cost-report.py`: per-role token and cost receipts generated from
  local transcripts, so the "where did the tokens go" question has an answer
  you can print instead of an estimate you have to defend.
- Auto-draft project-facts flow at session start: the loop now drafts the
  project facts it needs rather than waiting for someone to remember to
  supply them.
- Install-test CI matrix across three OSes, plus a style gate that
  machine-enforces the character policy so it no longer depends on anyone's
  discipline.
- Animated demo and social preview assets.
- `docs/launch.md`: a practical distribution playbook for getting the skill
  in front of people.
- `references/session-state.md`: cross-session memory template, written in
  full at every merge and read at session start, so a resumed session
  recovers state from one file instead of re-deriving it.

### Changed

- Every em dash and section sign removed repo-wide and banned going forward,
  with the ban propagated into every dispatch prompt and agent definition.
- Communication discipline added: crisp outcome-first messaging, capped
  reports.
- Dispatch report formats tightened.

## [1.0.2] and earlier

Releases before 1.1.0 predate this changelog. See the git history for what
changed and when.
