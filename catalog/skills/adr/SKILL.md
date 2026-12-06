---
name: adr
description: Write an architecture decision record only for decisions with two or more viable options that are costly to reverse - one template, sequential numbering, the owner as the only accept authority, superseded records kept. Load when a design or plan forces a decision someone will later ask "why did we choose this?" about.
---
# Architecture decision records

## When to write one

Both must hold: **two or more viable options** exist, and the choice is **costly to reverse**
(rework, redeploy, data migration, operational change). A single sensible path (a security patch, a
compliance fix) needs no record. An ADR on a routine edit is noise that teaches everyone to ignore
ADRs. Test: will someone come back in six months and wonder why?

## Where and how numbered

`docs/adr/adr-NNNN-<slug>.md` in the project, indexed in `docs/adr/README.md` (number, title, status,
date, board job). Take the highest number + 1, zero-padded; never reuse or renumber; write the file
and its index row in the same commit, so two authors cannot claim one number unnoticed. Claim the
number as you take it: write the file with its number *before* finishing other work. No write access
to the shared repo? Draft with a placeholder number and hand it to whoever has write access to
allocate the final one.

## Template (one format, never a second)

```
# ADR-NNNN: <the decision, phrased as a question or a choice>

- Status: DRAFT | PROPOSED | ACCEPTED <date> | REJECTED | SUPERSEDED by ADR-MMMM
- Job: <board job id>   Date: <drafted> / <decided>
- Verified at source: <the files, commands or measurements the facts below were read from>

## The question
What was asked, in the asker's words, and what forced a decision now.

## Options considered
| Option | What it buys | What it costs | Killer fact (file:line, measurement) |

## Decision
One paragraph: the chosen option and its boundary.

## Why: load-bearing facts
Numbered; each cites the artifact it was read from.

## Consequences
What changes, what is rejected and why, the cost accepted, when to revisit.

## Rule of thumb (optional)
The one line a future reader can apply without re-reading the record.
```

Implementation detail belongs in the board job, not the record.

## Lifecycle

DRAFT -> PROPOSED (author done) -> ACCEPTED or REJECTED, decided by the owner only; the owner is the
only accept authority and an agent never marks its own ADR accepted. **The draft must precede the
decision**: an ADR written after the fact is a rationalisation, not a record. A detail that is stale
while the decision still binds is `AMENDED <date>` in place; a reversed decision or a gone premise
gets a NEW ADR that supersedes the old, which stays with its status line set to `SUPERSEDED by
ADR-MMMM`, never deleted or rewritten.

## Evidence discipline

Label every factual claim: VERIFIED (read this session — file, command output, probe), UNVERIFIED
(inferred, not checked), ASSUMED (reasonable but unconfirmed — say so), BLOCKED (name what blocked
it). Cite `file:line` or the probe output. Never invent evidence; a fact with no artifact behind it
is a guess, not a load-bearing one.

## What actually makes ADRs get written

A rule in a document does not cause an ADR; structure does. One gets written when the task record
names it as a required artifact (the task cannot close without it) or a later task reads it as an
input (a missing one structurally blocks the next step). What does not: this skill on its own, a soul
rule, or a git pre-commit hook (the author may not be committing from a checkout). Recognising work as
decision-class happens at task-filing time and takes judgement — that is the honest limit.
