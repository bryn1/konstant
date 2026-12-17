"""MC 13520: every phase-graph role gets an explicit budget above the harness fallback.

RED on v0.8.1: the `[gate] phase_timeout_s` defaults named only tester, reviewer and
researcher; every OTHER phase role (coder, architect, orchestrator, da, ...) fell back to
the 3600 s `[harness] timeout_s`, was SIGKILLed mid-work (exit 124) and the episode closed
with an EMPTY delivered patch (bench era-P v0.8.1, episodes F-P1/F-P2/F-P3 2026-12-16).
The role list is WALKED from the real phase-graph source, never copied here.
"""
from __future__ import annotations

from konstant import catalog, config
from konstant.gate import harness
from konstant.gate.runner import ORCHESTRATOR


def phase_graph_roles() -> list:
    """Every agent the gate phase graph can run: every phase of every type in
    catalog/types.yaml, plus the close-out role the runner adds (gate/runner.py
    ORCHESTRATOR). Walked through konstant.catalog so a new phase can never dodge the
    budget gate by omission."""
    cat = catalog.load()
    roles = {p["agent"] for t in cat.type_names() for p in cat.phases(t)}
    return sorted(roles | {ORCHESTRATOR})


def test_every_phase_graph_role_has_an_explicit_budget_above_the_harness_fallback(tmp_path):
    from konstant.config import DEFAULTS
    fallback = DEFAULTS["harness"]["timeout_s"]
    table = DEFAULTS["gate"]["phase_timeout_s"]
    unnamed = [r for r in phase_graph_roles() if not isinstance(table.get(r), int)]
    assert not unnamed, (f"phase roles with no [gate] phase_timeout_s default fall back to "
                         f"the {fallback} s [harness] timeout and are killed mid-work: "
                         f"{unnamed}")
    (tmp_path / "konstant.toml").write_text('[harness]\nname = "command"\n'
                                            'command = "true {prompt_file}"\n')
    hs = harness.HarnessSet(config.load(tmp_path).data["harness"], tmp_path, catalog.load())
    starved = {r: hs.phase_timeout(r) for r in phase_graph_roles()
               if hs.phase_timeout(r) <= fallback}
    assert not starved, (f"phase roles resolving to <= the {fallback} s harness fallback "
                         f"(measured exit-124 class, MC 13520): {starved}")
