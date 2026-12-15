"""`konstant task run`: the phase runner plus the DoD loop (DESIGN §6.5).

1. classify; small -> one harness run with the task as-is, exit = harness exit.
2. write the run record (mode runner); `--job N` is claimed when queued.
3. run every phase (runner.PhaseRunner.run_all: back-edge, cycle cap), then the close-out.
4. `task check`. UNMET -> re-run the phase that owns the FIRST reason (producer: producers +
   verifiers; verifier: that verifying phase; orchestrator: the close-out), then the close-out,
   up to [gate] max_resumes. When the first reason repeats unchanged between two rounds
   (whitespace, timestamps, shas and the run paths normalised) the next resume is ESCALATED
   once: its feedback carries the prior failure as an instruction and demands a material change
   or an honest partial; a second unchanged repeat stops (MC 13475: respawning the identical
   producer on the identical FAIL was half of the bench's reward-0 episodes). A loop that
   stops UNMET with its cycles spent DELIVERS the partial: the project's uncommitted work is
   committed (partial delivery beats zero delivery). No re-run can fix owner none (AUTHORSHIP).
   BLOCKED is never resumed.
5. MET with --job -> `job close` with evidence = the offline check command + VERIFY_EXIT=0, then
   `konstant verify` when [gate] verify_after_close.
Exit: 0 MET (and verified PASS when it ran), 3 UNMET, 4 BLOCKED, 5 check error, 2 usage,
128+n killed by signal n.
"""
from __future__ import annotations

import json
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

from konstant.gate import check as check_mod
from konstant.gate import harness as harness_mod
from konstant.gate.record import konstant_cmd
from konstant.gate.runner import PhaseRunner


def normalise(reason: str, rec: dict) -> str:
    s = reason.replace(rec.get("run_dir", "\0"), "<run>").replace(rec.get("out", "\0"), "<out>")
    s = re.sub(r"\b[0-9a-f]{12,64}\b", "<sha>", s)
    s = re.sub(r"\d{4}-\d{2}-\d{2}[T ][0-9:.]+Z?", "<ts>", s)
    s = re.sub(r"\b\d{9,}\b", "<n>", s)
    return re.sub(r"\s+", " ", s).strip()


class Killed(Exception):
    def __init__(self, sig: int):
        self.sig = sig


def install_signals(started: float, err) -> None:
    def handler(signum, _frame):
        harness_mod.kill_all()
        name = signal.Signals(signum).name
        err(f"konstant task: KILLED ({name}) after {int(time.time() - started)}s - DoD UNMET")
        raise Killed(signum)
    for s in (signal.SIGINT, signal.SIGTERM):
        signal.signal(s, handler)


def deliver_partial(pr, first, err) -> None:
    """Partial delivery beats zero delivery (MC 13475, the bench-proven product law for this
    defect class): when the DoD loop stops UNMET with cycles spent, the phases' uncommitted
    work must not die with a clean tree — konstant commits what the project's worktree holds
    beyond its base, so the run delivers the partial. MET runs close normally (close_and_verify);
    BLOCKED never delivers silently."""
    rec = pr.rec
    top = rec.get("git_top") or rec.get("project")
    if not top:
        return
    from konstant.gate.rules.common import git, git_head, worktree_drift
    try:
        base = rec.get("git_base") or git_head(top)
        drift = worktree_drift(str(top), base or "")
    except (OSError, ValueError, subprocess.SubprocessError):
        return
    if not drift:
        return
    reason = first.line()[:120]
    ident = ("-c", "user.name=konstant", "-c", "user.email=deliver@konstant.invalid")
    msg = (f"konstant: partial delivery, run {Path(rec.get('run_dir') or '-').name} "
           f"(DoD UNMET: {reason})\n\nThe DoD loop stopped UNMET with its cycles spent; this "
           "delivers the work the phases left, as-is: partial delivery beats zero delivery.")
    head = None
    if git(top, *ident, "add", "-A").returncode == 0:
        if git(top, *ident, "commit", "-q", "-m", msg).returncode == 0:
            head = git_head(top)
    if head:
        err(f"konstant task: PARTIAL DELIVERY committed {head[:12]} ({len(drift)} file(s); "
            f"the run ends UNMET, not MET: {reason})")
    else:
        err("konstant task: the partial work could not be committed (git refused); it stays "
            "in the project worktree")


def dod_loop(pr: PhaseRunner, board, max_resumes: int, err) -> tuple:
    """Check, resume the owning phase, repeat. Returns (exit code, final check lines).

    MC 13475: the resume that meets a REPEATED unchanged first reason (same fingerprint as the
    round before) is escalated ONCE — its feedback carries the prior failure as an instruction
    and demands a material change or an honest partial, never another identical respawn — and
    an exhausted loop DELIVERS the partial work (deliver_partial)."""
    rec, run_dir = pr.rec, pr.run_dir
    prev, resumes, rnd, escalated = None, 0, 1, False
    while True:
        code, lines, warns, findings = check_mod.run_check(run_dir, board)
        for w in warns:
            err(f"konstant check: {w}")
        if code != check_mod.UNMET:
            return code, lines
        first = next(f for f in findings if f.severity == "unmet")
        norm = normalise(first.line(), rec)
        repeat = prev is not None and norm == prev
        if repeat and escalated:
            err(f"konstant task: STOP - first unmet reason repeated unchanged (round {rnd} == "
                f"round {rnd - 1}): {first.line()}")
            deliver_partial(pr, first, err)
            return code, lines
        if first.owner == "none":
            err(f"konstant task: STOP - no phase re-run can fix this: {first.line()}")
            return code, lines
        if resumes >= max_resumes:
            err(f"konstant task: UNMET after {resumes} resumes: {first.line()}")
            deliver_partial(pr, first, err)
            return code, lines
        done_only_max = rec.get("gate", {}).get("done_only_max_resumes")
        if done_only_max is not None:
            unmet = [f for f in findings if f.severity == "unmet"]
            if unmet and all(f.rule not in check_mod.UNEXCUSABLE for f in unmet):
                if resumes >= int(done_only_max):
                    err(f"konstant task: STOP (done_only_max_resumes={done_only_max}) - only "
                        f"cosmetic findings after {resumes} resumes: {first.line()}")
                    return code, lines
        prev, resumes, rnd = norm, resumes + 1, rnd + 1
        feedback = "The mechanical DoD check is UNMET:\n" + "\n".join(f"- {ln}" for ln in lines)
        if repeat:
            escalated = True
            err(f"konstant task: the same unmet reason repeated; this resume carries it as an "
                f"instruction: {first.line()}")
            feedback += ("\n\nThe SAME unmet reason ended your previous resume unchanged: do "
                         "not repeat that attempt. Change something material about what you "
                         "produce (a different approach, or the part of the deliverable still "
                         "missing); if the DoD cannot be met, commit and record the PARTIAL "
                         "work honestly (partial delivery beats zero delivery). Prior failure: "
                         + first.line())
        err(f"konstant task: resume {resumes}/{max_resumes} ({first.owner}): {first.line()}")
        if first.owner == "producer":
            pr.rerun_producers(feedback)
        elif first.owner.startswith("verifier:"):
            pr.rerun_verifiers(only=first.owner.split(":", 1)[1])
        pr.closeout(feedback if first.owner == "orchestrator" else "")


def close_and_verify(rec: dict, client, cfg, err, out: dict | None = None) -> int:
    """MET with --job: close the job with the offline check as its evidence, then verify it.
    `out` (optional) receives the verifier's `verdict` and `reasons`."""
    job = rec["job"]
    check_cmd = konstant_cmd("task", "check", "--offline", rec["run_dir"])
    done = Path(rec["out"]) / "DONE.md"
    rows = done.read_text(errors="replace")[:2500] if done.is_file() else ""
    text = (f"VERIFY_CMD: {check_cmd}\nVERIFY_EXIT=0\nkonstant task check: MET for run "
            f"{rec['run_dir']} (type {rec['type']}, every verifying phase PASS)\n")
    if "holdouts" in rec:          # the commit the holdouts run on (docs/LEVEL5.md 3.6 step 1)
        from konstant.gate.rules.common import git_head
        head = git_head(rec.get("git_top"))
        text += (f"COMMIT={head}\n" if head else "") + \
            (f"BASE={rec['git_base']}\n" if rec.get("git_base") else "")
        rows = "".join(ln for ln in rows.splitlines(keepends=True)   # DONE.md never pins it
                       if not re.match(r"\s*(COMMIT|BASE)=", ln))
    text += rows
    ev = Path(rec["run_dir"]) / "evidence.md"
    ev.write_text(text, encoding="utf-8")
    from konstant.cli.job import parse_evidence
    res = client.post(f"/api/jobs/{job}/close", parse_evidence(str(ev)))
    err(f"konstant task: job {job} closed -> {res.get('status')}")
    if not cfg.data["gate"]["verify_after_close"]:
        return 0
    v = subprocess.run([sys.executable, "-m", "konstant", "verify", str(job), "--json"],
                       capture_output=True, text=True, env=_env(cfg), timeout=3600)
    try:
        res = json.loads(v.stdout)
    except ValueError:
        res = {}
    verdict = res.get("verdict")
    if out is not None:
        out.update(verdict=verdict, reasons=res.get("reasons") or
                   ([v.stderr.strip()[-300:]] if not verdict else []))
    err(f"konstant task: konstant verify {job} -> {verdict or v.stderr.strip()[-200:]}")
    return {"PASS": 0, "FAIL": 3, "BLOCKED": 4}.get(verdict, 5)


def _env(cfg) -> dict:
    import os
    env = {k: v for k, v in os.environ.items() if not k.startswith("KONSTANT_")}
    env["KONSTANT_HOME"] = str(cfg.home)
    return env
