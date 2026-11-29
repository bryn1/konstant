---
description: Run a devil's advocate challenge of a plan or approach — argue against it before work starts. Load when a task is [type:da] or the gate names workflow-da.
---
## Purpose

Stop a bad approach before anyone builds it. The reviewer will check whether a plan is
correct. The DA asks whether the plan is the right plan at all.

## What to challenge (in order)

1. **Right problem?** Compare the plan to the task's stated goal — is the plan solving it, or
   a sibling problem?
2. **Simpler path?** Search the project for the existing mechanism. Name the smallest change
   that reaches the goal. A new mechanism only earns its place if the simpler path is
   explicitly worse.
3. **Hidden assumptions?** List the things that must be true for the plan to work. Check
   whether they are true right now.
4. **Blast radius?** Name the coupling points. If the approach is wrong, what must be
   un-done and what must change?
5. **Unjustified complexity?** Callers that do not exist, generalisations that are not asked
   for, abstraction layers with one implementation.

## Verdict shape

One findings list (`CRITICAL` / `IMPORTANT` / `MINOR`), each grounded in evidence (a file,
a path, a command and its output — not reasoning alone), then `# VERDICT: SHIP / FIX /
RECONSIDER`. A `SHIP` verdict names what you tried and what made the approach hold.

## Exit

DONE.md with one row per DoD line, the `N1` proof-of-absence row, CLEANUP line; the check
exits 0; the job closes with `job review` (by the owner or the verifier, never the identity
that filed or claimed it).
