"""The four-key recall envelope (the fleet kb envelope's port, MC 13132 spec §2): every recall
producer answers with four keys beside the flat ones - `evidence` (the labelled hits), `derived`
(how they were ranked), `limitations` (what this recall itself could not see: a fallback, a
scope, the top-N cut, hand-written notes not served) and `unknowns` (what it could not answer
but the board may still hold). The lists are computed from the recall's own state, never fixed
text. A reader weighs evidence only after limitations/unknowns: a hit is a lead to verify. One
wrap for both producers (`service.recall`, the view's `ViewClient`), so the two can never
diverge; the flat `hits` alias retires in its own named release, not here (spec R4).
"""
from __future__ import annotations


def derived(mode: str) -> str:
    """How the ranking was produced, from the mode the index reported (index.py's own words)."""
    rank = ("bm25 over the FTS index" if mode.startswith("lexical") else
            "RRF of lexical+vector" if mode.startswith("hybrid") else mode)
    return f"{mode}: ranked by {rank}, verified-job lessons first"


def wrap(hits: list, mode: str, *, limit: int, shared: bool = True, pool: str = "") -> dict:
    """The four envelope keys for one recall, computed from what that recall could see."""
    limitations, unknowns = [], []
    if mode not in ("lexical", "hybrid"):          # the index said what the vectors could not do
        limitations.append(mode)
    if not shared:
        limitations.append("notes konstant did not write are not served ([confinement] "
                           "memory_share = false)")
    if pool:
        limitations.append(f"pool {pool!r} only: the other readable pools were not searched")
    if len(hits) >= limit:
        limitations.append(f"top {limit} only: more notes may match beyond it")
    if mode.startswith("lexical"):
        unknowns.append("no vector similarity consulted")
    if not hits:
        unknowns.append("no notes match; the board may still hold work: try job search")
    unknowns.append("no supersede information")   # honest v1: the drop mechanism is deferred
    return {"evidence": hits, "derived": derived(mode), "limitations": limitations,
            "unknowns": unknowns}


def counts(res: dict) -> str:
    """The envelope's two counts as one line: the MCP header and the intake card share it."""
    return (f"{len(res.get('limitations') or [])} limitation(s), "
            f"{len(res.get('unknowns') or [])} unknown(s)")


def has(res: dict) -> bool:
    """Whether a recall dict carries the envelope (a pre-envelope producer's answer gets no line)."""
    return "limitations" in res or "unknowns" in res
