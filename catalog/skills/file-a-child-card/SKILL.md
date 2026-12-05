---
name: file-a-child-card
description: Make a sub-step of your work exist as a tracked job on the board - job add with a parent, a DoD line a verifier can check, and explicit ordering. Load when your work reveals a follow-up, a blocked dependency or a piece another identity should do that deserves its own trail.
---
# File a child card

A sub-step with no job does not exist. The board is the trail: the next session (or the verifier,
or the owner) reads jobs, not your transcript. A step you carry only in your head, or mention in a
`job note` on your own card, is invisible the moment this session ends.

## When a sub-step earns a job

- It is independently verifiable (its own artifact, its own check).
- It is blocked, deferred, or owned by another identity (another agent, the verifier, the owner).
- Another session might act on it while you are still working.

Everything else stays in your current brief - do not fan ceremony onto the board. Search first:
`bin/konstant job search "<words>" --open`. Extend or cite an existing job instead of filing a twin.

## Filing it

```
bin/konstant job add "T2: <one-line outcome>" --project <slug> --type <type> \
    --brief child.md --parent <feature id> [--after <id>] [--priority N]
```

- `--parent <feature id>` hangs it under the feature; the board allows depth 2 (project → feature
  → task) and refuses depth 3. Tasks read as `T1:`, `T2:` in order.
- **A step under a task has no link to hang on.** File it at the same feature, cross-reference by
  id in the title or brief ("step of #123"). The linkage is manual - `job move` re-parents later,
  nothing nests deeper.
- `--after <id>` is the ordering: the child is not claimable before its predecessor is verified.
  `--priority` (0 highest) is set at filing.

## The DoD line - write it before you start

The brief (`child.md`) carries a `DoD:` section: checkable lines, each naming an artifact path or
a command and its expected result. Checkable means someone else - the verifier with
`bin/konstant verify` - can settle it without asking you. Live state gets a probe:

```
DoD:
- `pytest -q tests/unit` passes in the project checkout
- PROBE: test -f docs/RUNBOOK.md => ^$
```

- `bin/konstant job lint child.md` names DoD rows no check can grade and PROBE lines the allowlist
  would refuse. Run it before filing, not after closing.
- The acceptance text cannot be changed after filing. A DoD written after the work certifies what
  you happened to do, not what was asked: decide done-ness first, then start.

## Then

`job claim <id>` when work starts · `job note <id> "<text>"` for findings worth keeping ·
`job close <id> --evidence <file>` only with a real `VERIFY_EXIT=0` (review-type jobs close with
`job review`, run by someone who neither filed nor claimed them). A blocked child is
`job block <id> "<reason>"` - an honest block beats silence, and beats a quiet inline fix you
never tracked.

## Stop condition

The sub-step exists as a job: filed under the right parent, linted, ordered, with a DoD a verifier
can settle - or it is explicitly none of the above and stays in your brief.
