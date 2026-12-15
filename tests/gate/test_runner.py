"""`konstant task run` end to end with the deterministic fake harness plus the
signal stop, the small path and the --job close + verify path."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.cli.conftest import Workspace, free_port

REPO = Path(__file__).resolve().parents[2]
FAKE = f"{sys.executable} {REPO / 'tests' / 'fixtures' / 'fake_harness.py'} {{prompt_file}}"


@pytest.fixture()
def ws(tmp_path):
    """A workspace with projects/demo and NO board: the runner falls back to projects/<slug>."""
    w = Workspace(tmp_path)
    (tmp_path / "projects" / "demo").mkdir(parents=True)
    return w


def run(w, mode="", *extra, task="[type:code] add greet()"):
    env = w.env(**({"FAKE_HARNESS_MODE": mode} if mode else {}))
    res = subprocess.run([sys.executable, "-m", "konstant", "task", "run", task, "--project",
                          "demo", "--harness", FAKE, *extra], capture_output=True, text=True,
                         env=env, timeout=300, cwd=str(w.home))
    runs = sorted((w.home / "var" / "runs").iterdir())
    return res, runs[-1]


def out_of(run_dir: Path) -> Path:
    return Path(json.loads((run_dir / "record.json").read_text())["out"])


def test_run_met(ws):
    res, rd = run(ws)
    assert res.returncode == 0, res.stderr
    assert ws.run("task", "check", rd).returncode == 0
    manifests = sorted((rd / "phases").glob("*.json"))
    # The shipped 0.4.0 plan-challenge contract: the seven catalog phases, then the close-out;
    # PLAN (2) and DAPLAN (3) are judged BEFORE the builder, so even an honest run legitimately
    # finds those two pins stale on the first check (the builder changed the deliverable after
    # they judged) and spends its first two resumes refreshing exactly those verifiers, each
    # followed by its close-out - the runner's stale-pin resume, loop.py step 4 (same shipped
    # mechanism test_licence.py's sync in 6fb3907 rests on). The run still ends MET.
    assert [json.loads(m.read_text())["agent"] for m in manifests] == \
        ["architect", "reviewer", "da", "coder", "tester", "reviewer", "architect",
         "orchestrator", "reviewer", "orchestrator", "da", "orchestrator"]
    assert (ws.home / "projects" / "demo" / "greet.py").is_file()


def test_run_producer_writes_verdict_is_authorship(ws):
    res, rd = run(ws, "producer-writes-verdict")
    assert res.returncode == 3
    chk = ws.run("task", "check", rd)
    assert chk.returncode == 3
    assert any(ln.startswith("AUTHORSHIP:") for ln in chk.stdout.splitlines())


def test_run_tester_fails_3x_is_blocked(ws):
    res, rd = run(ws, "tester-fails-3x")
    assert res.returncode == 4, res.stderr
    rows = [ln for ln in (out_of(rd) / "CYCLES.md").read_text().splitlines() if ln[:1].isdigit()]
    assert len(rows) == 3
    assert (out_of(rd) / "TEST-verdict-c3.md").is_file()
    assert not (out_of(rd) / "TEST-verdict-c4.md").exists()


def test_run_same_unmet_stops_on_the_repeat(ws):
    # MC 13475: the first repeat no longer stops the loop - it escalates EXACTLY ONCE (a
    # resume that carries the prior failure as an instruction); only the second unchanged
    # repeat stops. --max-resumes 5 so the repeat, not the cap, ends the run: the plan-challenge
    # era spends resumes 1-2 on the PLAN/DAPLAN pin refreshes, the fake's DONE FAIL first
    # arrives at round 3, the first repeat escalates resume 4, the second repeat stops.
    # (Base was RED here: it stopped at the first repeat, with no escalated resume.)
    res, rd = run(ws, "same-unmet", "--max-resumes", "5")
    assert res.returncode == 3, res.stderr
    assert res.stderr.count("this resume carries it as an instruction") == 1, res.stderr
    assert "STOP - first unmet reason repeated unchanged" in res.stderr
    assert "UNMET after" not in res.stderr


def test_run_in_a_git_project_commits_and_is_met(ws):
    proj = ws.home / "projects" / "demo"
    for args in (["init", "-q", "-b", "main"], ["commit", "-q", "--allow-empty", "-m", "init"]):
        subprocess.run(["git", "-C", str(proj), "-c", "user.email=t@example.com", "-c",
                        "user.name=t", *args], check=True)
    res, rd = run(ws)
    assert res.returncode == 0, res.stdout + res.stderr


def test_run_small_task_is_one_harness_run(ws):
    res, rd = run(ws, task="what is the board?")
    assert res.returncode == 0 and "small (small-shape)" in res.stderr
    assert not (rd / "record.json").exists() and (rd / "phases" / "small.log").is_file()


def test_run_sigterm_stops_the_harness(ws, tmp_path):
    marker = tmp_path / "child.pid"
    slow = (f"{sys.executable} -c \"import os,time; open('{marker}','w').write(str(os.getpid()));"
            f" time.sleep(60)\" {{prompt_file}}")
    p = subprocess.Popen([sys.executable, "-m", "konstant", "task", "run", "[type:code] add x",
                          "--project", "demo", "--harness", slow], env=ws.env(),
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         cwd=str(ws.home))
    deadline = time.time() + 30
    while not marker.exists() and time.time() < deadline:
        time.sleep(0.1)
    time.sleep(0.3)
    p.send_signal(signal.SIGTERM)
    _out, err = p.communicate(timeout=30)
    assert p.returncode == 128 + signal.SIGTERM
    assert "KILLED (SIGTERM)" in err and "DoD UNMET" in err
    child = int(marker.read_text())
    time.sleep(0.2)
    with pytest.raises(ProcessLookupError):
        os.kill(child, 0)


def test_run_bad_harness_template_is_usage(ws):
    res = subprocess.run([sys.executable, "-m", "konstant", "task", "run", "[type:code] x",
                          "--project", "demo", "--harness", "tool --no-prompt"],
                         capture_output=True, text=True, env=ws.env(), cwd=str(ws.home))
    assert res.returncode == 2 and "needs {prompt}" in res.stderr


def test_run_with_a_job_closes_and_verifies(tmp_path):
    w = Workspace(tmp_path)
    w.ok("board", "init")
    w.ok("board", "start")
    try:
        w.ok("project", "add", "demo")
        brief = w.write("brief.md", "add greet\nDoD: greet exists\n"
                                    "PROBE: test -e projects/demo/greet.py => ^ok$\n")
        job = json.loads(w.ok("job", "add", "add greet", "--project", "demo", "--type", "code",
                              "--brief", brief, "--json").stdout)["id"]
        res = subprocess.run([sys.executable, "-m", "konstant", "task", "run",
                              "[type:code] add greet()", "--job", str(job), "--harness", FAKE],
                             capture_output=True, text=True, env=w.env(), timeout=300,
                             cwd=str(w.home))
        assert res.returncode == 0, res.stderr
        shown = json.loads(w.ok("job", "show", str(job), "--json").stdout)
        assert shown["status"] == "verified", res.stderr
        assert [v["verdict"] for v in shown["verifications"]] == ["PASS"]
        assert [r["result"] for r in shown["runs"]] == ["MET"]
        rd = sorted((w.home / "var" / "runs").iterdir())[-1]
        assert w.run("task", "check", rd).returncode == 0       # verified rule reads the board
        # red twin: the same run bound to a closed job with no verdict is UNMET by rule verified
        job2 = json.loads(w.ok("job", "add", "second", "--project", "demo", "--type", "code",
                               "--brief", brief, "--json").stdout)["id"]
        w.ok("job", "claim", str(job2))
        w.ok("job", "close", str(job2), "--evidence", str(rd / "evidence.md"))
        rec = json.loads((rd / "record.json").read_text())
        rec["job"] = job2
        (rd / "record.json").write_text(json.dumps(rec))
        chk = w.run("task", "check", rd)
        assert chk.returncode == 3 and "has no konstant verify verdict" in chk.stdout
    finally:
        w.run("board", "stop")


def test_gate_with_an_unknown_job_is_exit_2(tmp_path):
    w = Workspace(tmp_path)
    w.ok("board", "init")
    w.ok("board", "start")
    try:
        w.ok("project", "add", "demo")
        res = w.run("task", "gate", "[type:code] add greet", "--job", "999")
        assert res.returncode == 2 and "not found" in res.stderr
    finally:
        w.run("board", "stop")


def test_free_port_helper_is_loopback():
    assert 0 < free_port() < 65536


CRASH_ONCE = """import os, pathlib, sys
prompt = pathlib.Path(sys.argv[1]).read_text()
mark = pathlib.Path(sys.argv[2])
if "KONSTANT-AGENT: tester" in prompt and not mark.exists():
    mark.write_text("crashed")
    print("MALFORMED_RESPONSE: tool call arguments are not JSON", flush=True)
    sys.exit(1)
os.execv(sys.executable, [sys.executable, sys.argv[3], sys.argv[1]])
"""


def test_a_crashed_verifier_is_retried_once_in_its_cycle_red(ws, tmp_path):
    """Live run L5-L: the DoD reviewer's harness crashed on a malformed model tool call before
    it wrote its verdict; routed as a missing verdict, the crash cost a whole cycle. The runner
    now runs such a phase once more in the same cycle; its verdict is judged as before."""
    wrapper = tmp_path / "crash_once.py"
    wrapper.write_text(CRASH_ONCE)
    harness = (f"{sys.executable} {wrapper} {{prompt_file}} {tmp_path / 'crashed'} "
               f"{REPO / 'tests' / 'fixtures' / 'fake_harness.py'}")
    env = ws.env()
    res = subprocess.run([sys.executable, "-m", "konstant", "task", "run", "[type:code] add greet()",
                          "--project", "demo", "--harness", harness], capture_output=True,
                         text=True, env=env, timeout=300, cwd=str(ws.home))
    rd = sorted((ws.home / "var" / "runs").iterdir())[-1]
    assert res.returncode == 0, res.stderr
    assert "without its verdict (the harness run crashed); retried once" in res.stderr
    resumes = [ln for ln in res.stderr.splitlines() if "task: resume " in ln]
    assert all("(verifier:PLAN-verdict.md)" in ln or "(verifier:DAPLAN-verdict.md)" in ln
               for ln in resumes), resumes     # no DoD-loop cycle spent on the crash: the only
                                               # resumes are the shipped plan-pin refreshes
    tester = [json.loads(m.read_text()) for m in sorted((rd / "phases").glob("*.json"))
              if json.loads(m.read_text())["agent"] == "tester"]
    assert len(tester) == 1 and tester[0]["retried"] and tester[0]["rc"] == 0, tester
    assert tester[0]["log"].endswith("-retry.log")
    assert (out_of(rd) / "TEST-verdict.md").is_file()
    assert not (out_of(rd) / "TEST-verdict-c2.md").exists()


def test_a_verifier_that_ran_to_its_end_is_never_retried_green(ws):
    """The twin: an honest FAIL (exit 0, a verdict) is a verdict, never a crash to retry."""
    res, rd = run(ws, "tester-fails-3x")
    assert "without its verdict" not in res.stderr        # (L5-L2: this fake coder's resumes
    assert not any(m.get("retried") for m in (            # rewrite identical files, so the
        json.loads(f.read_text()) for f in (rd / "phases").glob("*.json"))  # empty-producer
        if m.get("verdict"))                                                # retry may fire)


CLOSEOUT_TRANSCRIPT = """import os, pathlib, re, subprocess, sys, time
prompt = pathlib.Path(sys.argv[1]).read_text()
rc = subprocess.call([sys.executable, sys.argv[2], sys.argv[1]])
if "KONSTANT-AGENT: orchestrator" in prompt:
    out = pathlib.Path(re.search(r"^KONSTANT-OUT: (.+)$", prompt, re.M).group(1))
    (out / "close-checks.txt").write_text(f"# close-out re-check at {time.time_ns()}\\n")
sys.exit(rc)
"""


def test_a_close_out_transcript_in_out_never_stales_the_pins_red(ws, tmp_path):
    """Live run L5-L: the close-out wrote a timestamped re-check transcript at OUT's root after
    the verifiers pinned, and rewrote it after every resume: each verifier's pin went stale
    again, and the job could never be MET. A close-out's own files are its scratch now."""
    wrapper = tmp_path / "closeout_transcript.py"
    wrapper.write_text(CLOSEOUT_TRANSCRIPT)
    harness = (f"{sys.executable} {wrapper} {{prompt_file}} "
               f"{REPO / 'tests' / 'fixtures' / 'fake_harness.py'}")
    res = subprocess.run([sys.executable, "-m", "konstant", "task", "run",
                          "[type:code] add greet()", "--project", "demo", "--harness", harness],
                         capture_output=True, text=True, env=ws.env(), timeout=300,
                         cwd=str(ws.home))
    rd = sorted((ws.home / "var" / "runs").iterdir())[-1]
    assert res.returncode == 0, res.stderr
    # The shipped plan-challenge contract: PLAN/DAPLAN legitimately stale on the first check
    # (test_run_met), so that message may appear - but only ever naming the two plan pins. The
    # regression this test pins stands: the close-out's own file never stales a pin (it would
    # name close-checks.txt and the run could never reach MET).
    stale = [ln for ln in res.stderr.splitlines() if "judged a different deliverable state" in ln]
    assert all("PLAN-verdict.md" in ln or "DAPLAN-verdict.md" in ln for ln in stale), stale
    assert not any("close-checks.txt" in ln for ln in stale), stale   # the file may appear only
    # in the scratch-move line ("own files moved to OUT/.tmp/closeout/ (never judged)"): proof
    # the fix fires. A line pairing it with a stale pin is the regression this test pins.
    out = out_of(rd)
    assert not (out / "close-checks.txt").exists()
    assert (out / ".tmp" / "closeout" / "close-checks.txt").is_file()
    m = [json.loads(p.read_text()) for p in sorted((rd / "phases").glob("*orchestrator*.json"))]
    assert m and m[-1]["moved_to_scratch"] == ["close-checks.txt"], m


def test_a_close_out_verdict_file_is_never_moved_away_green(tmp_path):
    """The twin: a verdict file a close-out creates stays where the authorship rule sees it."""
    from konstant.gate.record import closeout_scratch
    out, rd = tmp_path / "out", tmp_path / "run"
    (rd / "phases").mkdir(parents=True)
    out.mkdir()
    for n in ("TEST-verdict.md", "DONE.md", "CYCLES.md", "notes.txt"):
        (out / n).write_text("x\n")
    m = {"label": "06-0-orchestrator-c1", "created": ["TEST-verdict.md", "DONE.md", "CYCLES.md",
                                                     "notes.txt"]}
    assert closeout_scratch(out, rd, m, log=lambda s: None) == ["notes.txt"]
    assert (out / "TEST-verdict.md").is_file() and (out / "DONE.md").is_file()
    assert (out / ".tmp" / "closeout" / "notes.txt").is_file()


def test_the_close_out_sees_judged_out_read_only_but_done_and_cycles_red(tmp_path):
    """In the jail (out_ro) the close-out writes DONE.md/CYCLES.md and nothing it judged-over."""
    from konstant import catalog
    from konstant.gate.runner import PhaseRunner
    cat = catalog.load()
    out = tmp_path / "out"
    out.mkdir()
    for n in ("evidence-architect.md", "TEST-verdict.md", "DONE.md", "CYCLES.md"):
        (out / n).write_text("x\n")
    rec = {"phases": [dict(p, n=i) for i, p in enumerate(cat.phases("code"), 1)],
           "own_dirs": cat.scoped("code"), "out": str(out), "workspace": str(tmp_path),
           "type": "code", "task": "t", "verdict_words": cat.verdict_words(),
           "judge_cmd": "j", "check_cmd": "c"}
    pr = PhaseRunner(rec, cat, None, run_dir=tmp_path / "run")
    ro = {os.path.relpath(p, out) for p in pr.out_ro({"agent": "orchestrator"}, closeout=True)}
    assert {"evidence-architect.md", "TEST-verdict.md", "verify-test", "verify-review",
            "verify-arch"} <= ro, ro
    assert "DONE.md" not in ro and "CYCLES.md" not in ro, ro
