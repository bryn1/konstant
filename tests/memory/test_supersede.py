"""Supersede-drop (MC 13184, the spec's named v2 deferral): a stored note can name the note it
supersedes (by path, from a recall); an unknown path is refused, naming it. Recall then EXCLUDES
superseded notes from the hit set before the envelope wrap and states the drop in limitations —
a computed state, never the v1 fixed supersede unknown (which is gone: grep it to zero).
Every producer surface (board route, factory view, MCP, intake prior-work) shows the same
behaviour through the shared wrap (the parity row the envelope spec named, R5 extended).
"""
from __future__ import annotations

from konstant.memory import view
from konstant.memory.mcp import Server
from tests.memory.test_view import BoardClient

DROP = "1 superseded note(s) excluded"
NO_DATA = "no supersede data: no note declares another superseded"


class StubLookup:
    """intake.card.Lookup's read interface over one stored recall answer (prior_notes' only read)."""

    ok, errors = True, []

    def __init__(self, res):
        self.res = res

    def get(self, path, /, **params):
        return self.res


def paths(res: dict) -> list:
    return [h["path"] for h in res["evidence"]]


def test_storing_a_note_can_record_what_it_supersedes(mb):
    a = mb.store("worker", "greeter lesson: names are used verbatim").json()["path"]
    b = mb.store("worker", "greeter lesson: names are kept exactly as given",
                 supersedes=[a])
    assert b.status_code == 200, b.text
    assert b.json()["path"] != a
    from konstant.memory import note as note_mod                  # the stored row carries the link
    meta, _ = note_mod.split((mb.home / "memory" / b.json()["path"]).read_text())
    assert meta.get("supersedes") == [a]


def test_a_superseded_note_is_dropped_and_counted(mb):
    a = mb.store("worker", "greeter lesson: names are used verbatim").json()["path"]
    assert a in mb.paths("planner", "greeter names")                      # red twin: listed first
    mb.store("worker", "greeter lesson: names are kept exactly as given", supersedes=[a])
    r = mb.recall("planner", "greeter names").json()
    assert a not in paths(r)
    assert DROP in r["limitations"]


def test_the_superseder_is_still_recalled(mb):
    a = mb.store("worker", "greeter lesson: names are used verbatim").json()["path"]
    b = mb.store("worker", "greeter lesson: names are kept exactly as given",
                 supersedes=[a]).json()["path"]
    got = mb.paths("planner", "greeter names")
    assert b in got and a not in got          # the drop hits the superseded, never its superseder


def test_an_unknown_supersede_id_is_refused_naming_it(mb):
    mb.store("worker", "greeter lesson: names are used verbatim")
    r = mb.store("worker", "a lesson about widgets", supersedes=["shared/worker/facts/nope.md"])
    assert r.status_code == 422 and "shared/worker/facts/nope.md" in r.text
    writes = mb.call("worker", "GET", "/api/memory/writes?limit=5").json()["writes"]
    assert sum(1 for w in writes if w["state"] == "stored") == 1          # nothing landed


def test_a_note_cannot_supersede_the_note_it_is_written_into(mb):
    p = mb.note("planner", "Greeting rules", "Names are used verbatim.").json()["path"]
    r = mb.note("planner", "Greeting rules", "Names are kept as given.", supersedes=[p])
    assert r.status_code == 422 and "it is written into" in r.text
    assert p in mb.paths("planner", "greeting rules names")               # the note is intact


def test_the_supersede_state_is_computed_not_hardcoded(mb):
    mb.store("worker", "widget lesson: flanges are metric")
    r = mb.recall("planner", "widget flanges").json()
    assert NO_DATA in r["unknowns"]                                       # honest, until a link
    assert not any("superseded" in x for x in r["limitations"])
    a = mb.store("worker", "greeter lesson: names are used verbatim").json()["path"]
    mb.store("worker", "greeter lesson: names are kept exactly as given", supersedes=[a])
    r = mb.recall("planner", "widget flanges").json()
    assert not any("no supersede data" in u for u in r["unknowns"])       # links exist now
    assert not any("superseded" in x for x in r["limitations"])  # nothing dropped from THIS recall


def test_all_four_producer_surfaces_drop_the_superseded_note(mb, tmp_path):
    a = mb.store("worker", "greeter lesson: names are used verbatim").json()["path"]
    b = mb.store("worker", "greeter lesson: names are kept exactly as given",
                 supersedes=[a]).json()["path"]
    # 1. the board route
    board = mb.recall("planner", "greeter names").json()
    assert paths(board) == [b] and DROP in board["limitations"]
    # 2. the MCP surface: the rendered text and structuredContent share the wrap's answer
    tool = Server(BoardClient(mb, "worker")).call("kb_recall", {"query": "greeter names"})
    assert not tool["isError"]
    struct = tool["structuredContent"]
    assert paths(struct) == [b] and DROP in struct["limitations"]
    assert "limitations/unknowns first:" in tool["content"][0]["text"]
    assert "used verbatim" not in tool["content"][0]["text"]              # the dropped note is gone
    # 3. the factory (scenario writer's) view: its own index over the exported copy drops too
    drafts = tmp_path / "drafts"
    drafts.mkdir()
    env = view.prepare(BoardClient(mb, "scenario"), drafts)
    vc = view.ViewClient(env[view.VIEW_ENV], env[view.OUT_ENV])
    res = vc.get("/api/memory/recall", q="greeter names")
    assert paths(res) == [b] and DROP in res["limitations"]
    assert res["limitations"] == [x for x in board["limitations"] if "not served" not in x]
    # 4. the intake card's prior-work reader
    from konstant.intake.card import prior_notes
    hits, note = prior_notes(StubLookup(board), ["greeter"], 8)
    assert [h["path"] for h in hits] == [b]
    assert f"{len(board['limitations'])} limitation(s)" in note           # counts name the drop


def test_mcp_kb_store_names_the_refused_id(mb):
    tool = Server(BoardClient(mb, "worker")).call(
        "kb_store", {"text": "a lesson about widgets", "supersedes": ["shared/worker/facts/x.md"]})
    assert tool["isError"] is True
    assert "shared/worker/facts/x.md" in tool["content"][0]["text"]       # fail-loud, naming it
