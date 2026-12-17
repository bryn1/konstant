# FIX-PHASEBUDGET — MC 13520 (konstant, branch `fix/phase-budget`, base v0.8.1)

Phase budgets: work phases fell back to the 3600 s `[harness] timeout_s` and were SIGKILLed
mid-work (exit 124, empty delivered patch). Fixed in the ONE existing mechanism — the
`[gate] phase_timeout_s` defaults table (src/konstant/config.py). No second timeout
mechanism was authored. No version bump (v0.8.2 is the lead's cut after review).

## The real role list walked (not guessed, not hardcoded)

`tests/gate/test_phase_budget.py` walks the phase graph from its real sources: every phase
agent of every type in `catalog/types.yaml` through `konstant.catalog`, plus the close-out
role the runner adds (`ORCHESTRATOR` imported from `konstant/gate/runner.py`). v0.8.1 graph:

architect, coder, da, frontend, infra, orchestrator, planner, reviewer, security, tester,
writer, researcher (12 roles).

On v0.8.1 the defaults named only tester, reviewer, researcher (+ the `research` task-type
key) — **9 of the 12 roles fell back to 3600 s**, which matches the measured exit-124 tally
over the four era-P episodes (coder 6, tester 5, orchestrator 5, architect 3, reviewer 2, da 1).

## Before / after (config DEFAULTS, `[gate] phase_timeout_s`)

| role         | v0.8.1 default | fix     | class (reading stated) |
|--------------|----------------|---------|------------------------|
| coder        | fallback 3600  | **10800** | heavy work (card-named) |
| architect    | fallback 3600  | **10800** | heavy work (card-named) |
| orchestrator | fallback 3600  | **10800** | heavy work (card-named) |
| da           | fallback 3600  | **10800** | heavy work (card-named) |
| tester       | 7200           | **10800** | raised — it times out at 7200 (card-named) |
| frontend     | fallback 3600  | **10800** | reading: producer that builds+commits, same class as coder |
| infra        | fallback 3600  | **10800** | reading: producer that builds+commits, same class as coder |
| planner      | fallback 3600  | **10800** | reading: intake planning, same class as architect |
| reviewer     | 7200           | 7200     | stays (card-named) |
| researcher   | 7200           | 7200     | stays (card-named) |
| security     | fallback 3600  | **7200**  | reading: thorough verifying phase, same class as reviewer |
| writer       | fallback 3600  | **7200**  | reading: doc deliverable, same class as researcher |
| research (type key) | 7200      | 7200     | unchanged |

Merge semantics unchanged (`_merge` keeps `{**default, **val}` for this table): a workspace
`[gate.phase_timeout_s]` key still overrides per key — covered by the existing override legs
in tests/gate/test_harness.py, tests/intake/test_research.py and
tests/review/test_level5_r2_speed.py, all green.

## RED demo — the new gate on the v0.8.1 defaults (before the fix)

    $ PYTHONPATH=src python3 -m pytest tests/gate/test_phase_budget.py -q   # tree at v0.8.1
    _ test_every_phase_graph_role_has_an_explicit_budget_above_the_harness_fallback _
    >       assert not unnamed, (f"phase roles with no [gate] phase_timeout_s default fall back to "
                                 f"the {fallback} s [harness] timeout and are killed mid-work: "
                                 f"{unnamed}")
    E       AssertionError: phase roles with no [gate] phase_timeout_s default fall back to the 3600 s [harness] timeout and are killed mid-work: ['architect', 'coder', 'da', 'frontend', 'infra', 'orchestrator', 'planner', 'security', 'writer']
    E       assert not ['architect', 'coder', 'da', 'frontend', 'infra', 'orchestrator', ...]
    tests/gate/test_phase_budget.py:31: AssertionError
    FAILED tests/gate/test_phase_budget.py::test_every_phase_graph_role_has_an_explicit_budget_above_the_harness_fallback
    1 failed in 3.12s

The test never hardcodes the role list: a phase added to types.yaml without a budget goes RED
by omission — the gate itself cannot be starved.

## GREEN — fixed tree

Focused (new gate + the two tests that encoded the old fallback):
    $ PYTHONPATH=src python3 -m pytest tests/gate/test_phase_budget.py tests/gate/test_harness.py tests/review/test_level5_r2_speed.py -q
    36 passed in 609.54s (0:10:09)

Full DoD command:
    $ cd /home/claudecode/konstant-wt/fix-phasebudget && PYTHONPATH=src python3 -m pytest tests/gate tests/intake -q
    233 passed in 2183.23s (0:36:23)

The 4 "known pre-existing env failures" (tests/gate/test_cli_task.py::test_classify_cli x3 +
tests/intake/test_tiers.py::test_classify_cli_prints_the_tier_and_its_reason) did NOT occur on
this host — verified on the PRISTINE v0.8.1 tag via a stash round-trip (21 passed in those two
files) and the full base suite ran exit 0. So the fixed run is a clean 233/233, stricter than
"exit 0 modulo 4".

## Files changed

- src/konstant/config.py — the new DEFAULTS table (the only mechanism touched)
- src/konstant/gate/harness.py — phase_timeout docstring restated (no behaviour change)
- tests/gate/test_phase_budget.py — NEW: the walked graph-budget gate (red→green above)
- tests/gate/test_harness.py, tests/review/test_level5_r2_speed.py — the two tests that
  encoded the old 3600 fallback, updated to the new defaults; fallback coverage kept via a
  role outside the phase graph (scenario-writer) and the `default`/type-key legs
- CHANGELOG.md — Unreleased section, no version bump
- docs/DESIGN.md, docs/LEVEL5.md — the config tables/sentences quoting the old defaults
  (retired-claim grep sweep: no `7200`-only / "others 3600" claim survives the tree)

VERIFY_EXIT=0
