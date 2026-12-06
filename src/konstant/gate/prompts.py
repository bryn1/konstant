"""The phase prompt (DESIGN §6.5): what a phase is told — the composed agent profile plus the
phase brief (task, DoD, OUT, the verdict file name, the judge command, the claim scope).

Split out of gate/runner.py (MC 13132, the 401-line hygiene red) as one pure move: the prompt
concern into this module, unchanged; runner's own concerns are running the groups and the plan
back-edge. PhaseRunner inherits PhasePrompts; CLAIM_SCOPE keeps its documented address
(`gate/runner.py CLAIM_SCOPE`, DESIGN §6.5) by runner importing it back."""
from __future__ import annotations

import os
from pathlib import Path

# what a close-out may claim (L5-6 live finding 2): only what it can read; konstant's sealed
# stores and its own mechanics are checked by `task check` itself, never attested by a phase
CLAIM_SCOPE = ("Claim only what you can read: OUT, the project and the task above. Never write a "
               "row about konstant's sealed stores (the research store var/research/, the holdout "
               "store var/holdout/, the memory vault) or about the board: no phase can read them, "
               "and `konstant task check` checks them itself (rules research, holdouts, verified);"
               " such a row is ignored.")
HOLDOUT_NOTE = ("This job has {n} sealed holdout scenario(s): black-box acceptance checks written "
                "before this work, stored where no phase can read them, and run only by "
                "konstant's verifier, without network, on the commit the job closes with. A "
                "failing one reveals only its id and a one-line hint. Build what the DoD asks for "
                "in general; never special-case an example. If you believe a holdout contradicts "
                "the DoD, write `DISPUTE | H<n> | <why>` in DONE.md: the owner decides; it "
                "excuses nothing.")


def all_words(rec: dict) -> str:
    return "|".join(w for ws in rec["verdict_words"].values() for w in ws)


class PhasePrompts:
    """The prompt concern of PhaseRunner (composed profiles, judge scoping, the prompt text);
    PhaseRunner supplies rec, cat, out, runs, cycles, acceptance."""

    # --- prompt ---------------------------------------------------------------------------
    def _compose(self, agent: str) -> str:
        """The composed profile (role + contract + base doctrine + skills), as `agents sync`
        writes it to .claude/agents/<agent>.md, minus the frontmatter."""
        from konstant.agents.generate import GenerateError, Generator
        try:
            return Generator(self.cat, Path(self.rec["workspace"])).agent_prompt(agent)
        except (GenerateError, KeyError, OSError):
            return f"You are the {agent} agent of a konstant workspace."

    def profile(self, agent: str) -> str:
        if agent not in self.profiles:
            self.profiles[agent] = self._compose(agent)
        return self.profiles[agent]

    def dod_rows(self) -> list:
        from konstant.board.dod import dod_rows
        return dod_rows(self.rec.get("acceptance") or "") if self.rec.get("job") else []

    def scoped(self, phase: dict, closeout: bool = False) -> bool:
        return not closeout and phase.get("verdict") in (self.rec.get("own_dirs") or [])

    def judge_cmd(self, phase: dict, closeout: bool = False) -> str:
        r = self.rec
        return r["judge_cmd"] + (f" --for {phase['verdict']}" if self.scoped(phase, closeout)
                                 else "")

    def private_dirs(self) -> dict:
        """{verdict file: OUT/verify-<stem>} of this run's scoped verifiers (created here, so
        the jail can bind them)."""
        from konstant.gate.rules.judged import own_dir
        out = {}
        for v in self.rec.get("own_dirs") or []:
            d = self.out / own_dir(v)
            d.mkdir(parents=True, exist_ok=True)
            out[v] = d
        return out

    def out_ro(self, phase: dict, closeout: bool) -> list:
        """What the jail binds read-only inside OUT for this phase (REVIEW L5-R2 item 5a): every
        private dir but the phase's own; for a scoped verifier also every file already in OUT
        outside the private dirs (its inputs: it writes its evidence into its own dir)."""
        from konstant.gate.rules.common import out_files
        dirs = self.private_dirs()
        mine = dirs.get(phase.get("verdict")) if self.scoped(phase, closeout) else None
        ro = [d for d in dirs.values() if d != mine]
        if mine is not None or closeout:
            from konstant.gate.rules.common import META_NAMES
            names = {d.name for d in dirs.values()}
            shared = [f for f in out_files(self.out)
                      if os.path.relpath(f, self.out).split(os.sep, 1)[0] not in names
                      and not (closeout and f.name.lower() in META_NAMES)]
            ro += shared[:1000]
        return ro

    def prompt(self, phase: dict, verdict_file, feedback: str, closeout: bool) -> str:
        r = self.rec
        head = [f"# konstant phase {phase.get('n', '-')}: {phase['agent']}"
                + (f" ({phase['step']})" if phase.get("step") else ""),
                f"KONSTANT-AGENT: {phase['agent']}", f"KONSTANT-STEP: {phase.get('step') or '-'}",
                f"KONSTANT-TYPE: {r['type']}", f"KONSTANT-OUT: {r['out']}",
                f"KONSTANT-PROJECT: {r.get('project') or '-'}",
                f"KONSTANT-VERDICT: {verdict_file or '-'}",
                f"KONSTANT-JUDGE: {self.judge_cmd(phase, closeout)}",
                f"KONSTANT-CYCLE: {self.runs.get(phase.get('n'), 0) + 1}"]
        if self.scoped(phase, closeout):
            from konstant.gate.rules.judged import own_dir
            head.append(f"KONSTANT-OWN-DIR: {Path(r['out']) / own_dir(phase['verdict'])}")
        if r.get("job"):
            head.append(f"KONSTANT-JOB: {r['job']}")
        if "holdouts" in r:
            head.append(f"KONSTANT-HOLDOUTS: {r['holdouts']}")
        for key in ("goal", "target", "max_jobs"):          # an intake run (LEVEL5 4.2)
            if r.get("intake") and r.get(key) not in (None, ""):
                head.append(f"KONSTANT-{key.upper().replace('_', '-')}: {r[key]}")
        head += [f"KONSTANT-CYCLE-ROW: {row}" for row in (self.cycles if closeout else [])]
        head += [f"KONSTANT-DOD-ROW: DoD-{i} | {row}"
                 for i, row in enumerate(self.dod_rows() if closeout else [], 1)]
        body = ["", "## Your profile", self.profile(phase["agent"]).strip(), "",
                "## The task", r["task"]]
        if r.get("card") and not closeout:          # computed by konstant before any planning
            from konstant.triage import card as card_mod
            body += ["", "## Intake card", card_mod.render(r["card"])]
            if (r.get("research") or {}).get("summary"):
                body += ["", r["research"]["summary"].strip()]
        if self.acceptance:
            body += ["", "## Definition of Done", self.acceptance]
        if "holdouts" in r:
            body += ["", "## Holdouts", HOLDOUT_NOTE.format(n=r["holdouts"])]
        body += ["", "## Your phase", phase.get("task") or "",
                 "You are a leaf: never spawn agents or sub-sessions. Work in the project "
                 f"directory; OUT is {r['out']}; scratch goes under OUT/.tmp/."]
        if closeout:
            body += ["Write DONE.md in OUT (`ID | claim | STATUS | evidence` per DoD claim, plus "
                     "the CLEANUP line) and CYCLES.md (`cycle | trigger | action | outcome`, one "
                     "row per KONSTANT-CYCLE-ROW above), from the artifacts in OUT. Never write "
                     "or edit a verdict file. Write nothing else in OUT: the verifying phases "
                     "judged it, and the rest of it is read-only to you; your own notes, re-checks "
                     "and transcripts go under OUT/.tmp/closeout/ (konstant moves any other file "
                     "you create in OUT there).", CLAIM_SCOPE]
            if self.dod_rows():
                body += ["DONE.md carries one row per KONSTANT-DOD-ROW above, with its ID "
                         "(`DoD-<n> | <claim> | PASS or BLOCKED | <evidence>`); a DoD row is "
                         "never N/A."]
        elif verdict_file:
            body += [f"Write your verdict to OUT/{verdict_file}: findings, then as your LAST step "
                     f"run `{self.judge_cmd(phase)}` and put its printed `# JUDGED:` line "
                     f"directly above the final line `# VERDICT: {all_words(r)}`. Write no "
                     "file after the judge command (a file changed after your pin stales your "
                     "own verdict, e.g. a saved transcript of it); never write or edit any other "
                     "verdict file."]
            if self.scoped(phase):
                from konstant.gate.rules.judged import own_dir
                body += [f"Your own directory is OUT/{own_dir(phase['verdict'])}/: put your "
                         "evidence, notes, logs and any test file you add there and ONLY there "
                         f"(files there are evidence whatever their names: konstant reads your "
                         f"verdict only from OUT/{verdict_file}). "
                         "The rest of OUT and the other verify-* directories are what you judge: "
                         "read-only to you (konstant's jail enforces it). A change there, or in "
                         "the project, after another verifier judged it makes that verdict "
                         "stale and costs a re-run."]
        else:
            body += ["Produce your part of the deliverable and commit it. Never write a verdict "
                     "file (any *verdict*.md): verdicts belong to the verifying phases."]
        if not verdict_file and self.rec.get("own_dirs"):
            body += ["The OUT/verify-*/ directories belong to the verifying phases: never write "
                     "there (read-only to you in konstant's jail)."]
        if feedback:
            body += ["", "## Feedback to act on", feedback]
        return "\n".join(head + body) + "\n"
