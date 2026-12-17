# konstant — design (current; level-5 waves L5-1, L5-2, L5-2b, L5-3, L5-M, L5-T, L5-F1, L5-4, L5-5 and L5-6 landed)

konstant is a self-contained workspace for running coding agents with discipline: a local job
board (**board**), a deterministic **task gate** that turns a task into phases run by one agent
profile per task type, a mechanical **Definition-of-Done (DoD) check + loop**, a built-in
**verifier** that re-checks closed work by read-only probes, and a catalog of **agents, skills and
workflows** generated into the surfaces an agent harness reads (Claude Code, Codex, Gemini CLI,
DeepSeek Harness or any CLI agent; docs/HARNESSES.md).

Level 5 (docs/LEVEL5.md) lands wave by wave; this document describes what exists. Wave L5-1 added
sealed holdout scenarios (§7.1): black-box acceptance checks a producing phase cannot read, run
only by the verifier. Wave L5-2 added factory mode (§7.2): every phase of a holdout job confined
in konstant's jail on any harness, per-identity tokens the board compares, and job clones with a
read-only target. Wave L5-3 added intake (§7.3): goals (from a file or the owner's orchestrator
chat) turned into board jobs by a planner phase, a DoD review by another identity, deterministic
filing and approval, and holdouts written by a scenario-writer phase. Wave L5-M added built-in
memory (§7.4): an Obsidian-compatible Markdown vault with its own git history, a rebuildable
recall index, one MCP server for every harness, held to the integrity core. Wave L5-T added
intake (§6.2.1): size tiers on top of the type, an intake card computed by code before any model
plans a task (new or continuation, prior work, reuse), a closed web-research phase for tasks with
nothing similar, and a licence gate for copied code. Wave L5-4 added auto-ship (§7.5): the exact
commit the verifier passed shipped to a GitHub pull request, a local branch, an apply dir or the
owner's command, checked after the ship and rolled back by a new commit when it fails. Wave L5-5
added the factory loop (§7.6): one long-lived process per workspace that drives goals and jobs
through intake, attempts, verification and ship on its own, inside budgets (`max_attempts = 3` the
only required one), escalating only what needs the owner, through a notifier that halts the
factory when it cannot deliver; every step is an idempotent board transition, so a killed factory
resumes from the board (an interrupted ship included), and the board's Factory tab shows it.

References of the form F-nn and G-nn name findings of the two independent security reviews of
v0.1; docs/CONCEPTS.md "Security reviews" summarises them, and each has a test under `tests/review/`.

The release is a tarball. `./install.sh` inside the unpacked folder turns that folder into the
workspace. Nothing is written outside it; uninstall = delete the folder.

## 1. Principles (the "why" the code enforces)

1. **A claim is not a result.** Work is done when an artifact proves it, checked by something other
   than the author. The board refuses a close without an executed check (`VERIFY_EXIT=0`), and only
   the verifier role can mark a job `verified`.
2. **A check that cannot fail is not a check.** Vacuous evidence ("ran 0 tests") is refused; every
   gate rule ships with a planted-bad test that must go red.
3. **One source per fact.** Task types, their agents, phases, verdict files and skills live in ONE
   file (`catalog/types.yaml`); the gate, the DoD check, the board and the generator all read it.
4. **Replace, do not add beside.** A new mechanism names what it replaces and removes it.
5. **Deterministic where possible.** Classification, the DoD check and verification make no model
   call. Models do the work; code decides whether the work is done.
6. **Least reach.** Everything lives in the install folder; the board binds to loopback; probes are
   read-only and allowlisted; no command is ever run through a shell by konstant itself except a
   recorded verify command the user's own agent already ran.

Non-goals for v0.1: multi-host deployment, a hosted service, any LLM-as-judge, Windows outside WSL,
PyPI publication. (Notifications and the chat route came with level 5: §7.3, §7.6.)

## 2. Layout

### 2.1 Repository (= release tarball contents)

```
konstant-0.1.0/
  install.sh                 # turns this folder into a workspace (idempotent)
  get.sh                     # the one-line installer (§10.1); also a release asset
  bin/konstant               # CLI wrapper (tracked; install.sh rewrites the same text, 0755)
  pyproject.toml             # package "konstant", python >= 3.10
  README.md  LICENSE  CHANGELOG.md  SECURITY.md  CONTRIBUTING.md
  src/konstant/
    __init__.py  __main__.py   # __version__ = "0.1.0"
    config.py                  # konstant.toml load + defaults; workspace root resolution
    client.py                  # stdlib HTTP client (urllib) used by every CLI verb
    catalog.py                 # load + validate catalog/types.yaml, agents, skills, workflows
    cli/                       # argparse front end: main, board, project, job, task (+ task_run,
                               # task_session), verify, holdout, goal (goal, intake, chat), ship,
                               # factory (the loop's verbs + `notify test`), agents, dsh,
                               # confinement, doctor, memory (memory + `mcp memory`)
    board/
      app.py                   # FastAPI app factory, static read-only UI
      api/                     # deps (auth deps, serialisation), projects, jobs (file/read),
                               # lifecycle (claim..move, dod-review), verify (verdict), trail,
                               # tokens routes,
                               # holdouts (seal + list commitments; the verdict's holdout hooks),
                               # goals (file/confirm/read goals, the intake state),
                               # memory (recall, notes, store, the write log, reindex),
                               # ships (the board's ship guard, ship records, follow-up, halt),
                               # factory (the factory view; escalations, ledger, the halt)
      db.py  migrate.py  migrations/0001_init.sql  0002_holdouts.sql  0003_workdir.sql
                               0004_goals.sql  0005_memory.sql  0006_intake.sql  0007_ships.sql
                               0008_factory.sql
      dod.py                   # DoD extraction from a brief (required) + DoD row lint (warnings)
      policy.py                # role sets + switches from konstant.toml, fail-closed defaults
      transitions.py           # the job state machine (one table)
      tree.py                  # depth <= 2, display ids, move validation
      evidence.py              # evidence contract, vacuity lexicon, negative control
      auth.py  redact.py
      static/                  # index.html, board.js, board.css (read-only view)
    gate/
      classify.py  render.py  record.py      # task -> type -> gate block -> run record
      runner.py  harness.py  loop.py         # phase runner, harness process + per-type set, DoD loop
      reaper.py                              # nothing a phase starts outlives it (subreaper)
      check.py                               # rule engine, exit codes
      rules/  common.py verdicts.py (verdicts + phases) judged.py done.py tests.py
              lastmile.py hygiene.py exercise.py verified.py authorship.py cleanup.py
              holdouts.py backlog.py
    verify/   probe.py  shapes.py  native.py  procenv.py  rerun.py  verifier.py
              holdout.py                     # materialise the pinned commit, jailed no-net runs (§7.1)
    memory/   note.py vault.py index.py      # the vault (notes, its own git repo), the recall index
              embed.py chroma.py guard.py    # local embeddings, optional Chroma, the integrity rules
              service.py mcp.py wiring.py    # board operations, the MCP server, per-harness wiring
              doctor.py                      # (§7.4)
    holdout/  lint.py  store.py  leak.py     # scenario format + lint, seal/check, leak scan (§7.1)
              author.py                      # the scenario writer's phase (§7.3)
    factory/  clone.py  doctor.py            # job clones, factory doctor rows (§7.2)
              preflight.py                   # `doctor --live-preflight`: one real dsh phase (§9)
              goal.py backlog.py intake.py   # goal files, the filing rules, `konstant intake` (§7.3)
              notify.py chat.py              # factory events, the orchestrator chat as intake
              ship.py shiprules.py shiprepo.py   # `konstant ship`: the guard, konstant's own
              targets.py localtarget.py          # ship repository, the four targets, the
              postship.py                        # post-ship checks and rollback (§7.5)
              loop.py steps.py health.py proc.py # the factory loop: run, plan, heartbeat and
              budget.py reconcile.py unit.py     # stall, process files; budgets; interrupted
                                                 # ships; the systemd --user unit (§7.6)
    harnesses/ base.py claude.py codex.py gemini.py dsh.py command.py   # adapters (§9)
               scripted.py                   # a scripted OpenAI-compatible endpoint, no model (§9)
               dsh_session.py dsh_gate/{index.ts,build.mjs,konstant-gate.mjs} # dsh session plugin (§6.6)
    jail.py                                  # bubblewrap jail for agent-written code
    machinery.py                             # ONE list: paths no phase writes + credential homes (§9)
    confinement.py                           # [confinement] profiles + options, the integrity core (§9.1)
    agents/   generate.py                    # catalog -> harness surfaces
    release/  build.py  scan.py  clidoc.py   # maintainer tooling (`python -m konstant.release`)
  catalog/
    types.yaml               # THE source: types, agents, phases, verdict files, skills, keywords
    agents/<agent>.md        # 10 task agents (planner: level-5 intake) + orchestrator.md,
                             # scenario-writer.md (the role agents)
    doctrine/base.md         # shared principles every profile inherits
    doctrine/contracts/{build,verdict,doc}.md
    skills/<name>/SKILL.md   # 26 skills
    workflows/<type>.md      # 10 workflows
    templates/CLAUDE.md.tmpl  AGENTS.md.tmpl  agent.md.tmpl  skill.md.tmpl
              operate.md.tmpl  # the "how to operate konstant" table both top docs include
  release/patterns.toml      # generic public-safety patterns (IPs, emails, token shapes, paths)
  tests/  unit, board, cli, gate, verify, catalog, release, holdout, factory, memory, ship, fixtures/,
          e2e/{fresh_install.sh, one_line.sh, factory.sh + factory_check.py, dsh_session.sh,
               factory_live.sh}
  examples/greeter/          # the sample project (greeter.py, README.md, test_greeter.py) and its
                             # goal.toml: the level-5 proof (factory.sh) and the README's "try it"
  docs/   DESIGN.md  QUICKSTART.md  CLI.md  CONCEPTS.md  HARNESSES.md  DSH.md
  .github/workflows/ci.yml   # CI (export-ignore)
  .gitattributes  .gitignore
```

### 2.2 Workspace after `./install.sh` (git-ignored additions)

```
<folder>/
  bin/konstant               # (re)written: KONSTANT_HOME=<folder> exec .venv/bin/python -m konstant "$@"
  konstant.toml              # local config (port, harness command, policy)
  .venv/
  var/board.db               # SQLite (WAL)
  var/secrets/<role>.token   # 0600, dir 0700; plaintext only here, sha256 only in the DB
  var/runs/<stamp>-<slug>/   # task-run records: record.json, phases/*.json, logs, events
  var/holdout/<job>/H<n>.scenario   # the SEALED holdout store (0700 dirs, 0400 files; §7.1):
                             # masked in every jail, read-denied by every adapter; runs/ (and,
                             # during the phase, drafts/ + home/) of the scenario writer (§7.3)
  var/factory/goals/<id>.toml  events.jsonl  notify.log  chat/<session>.json
                             # goal copies, factory events, chat cursors (machinery; §7.3)
  var/factory/chat/owner.jsonl  spool/  steps/  heartbeat.json  factory.pid  STOP
  var/factory/systemd/konstant-{board,factory}-<id>.service
                             # the ONE owner inbox every chat session reads (L5-F2b K-05/K-08),
                             # undelivered events, the loop's step logs, heartbeat, pid, kill
                             # switch, the generated units
                             # (§7.6); var/locks/factory.lock: one factory per workspace
  var/factory/ship/<slug>.git  # konstant's own ship repository per project (§7.5): what ships
  memory/                    # the memory VAULT (§7.4): <identity>/*.md, <identity>/facts/*.md,
                             # its own git repo memory/.git; machinery: no phase reads or writes it
  var/memory/index.db        # the recall index (a cache; `memory reindex` rebuilds it)
  var/memory/chroma/         # only with [memory] engine = "chroma" (optional extra)
  var/logs/  var/backups/  var/board.pid
  projects/<slug>/           # default home of user projects (git repos)
  .claude/agents/<agent>.md  .claude/skills/<skill>/SKILL.md  .claude/settings.json
  CLAUDE.md  AGENTS.md       # generated; regenerated by `konstant agents sync`
  .agents/skills/  .dsh/konstant.patch.yml  .gemini/{settings.json,konstant-policy.toml}
  .dsh/{konstant-session.patch.yml,konstant-gate.mjs,agents/<agent>.md}   # dsh session (§6.6)
                             # generated only for the configured harnesses (§8, §9)
  var/harness/<name>/        # relocated harness homes (dsh, gemini): no user-level config
                             # (dsh: home/ for phases, session/ for `konstant dsh`)
  var/sessions.json          # session id -> bound job (§6.6)   var/logs/konstant-gate.log
```

A harness started anywhere inside the folder (Claude Code walks up to the nearest `CLAUDE.md` and
`.claude/`) sees the agents, skills and rules. Projects added with `--path` outside the folder are
supported, but the generated surfaces only apply inside it (stated in QUICKSTART).

## 3. Components

```
 user / harness (Claude Code, any CLI agent)
        |  bin/konstant ...
        v
  CLI ---- HTTP (loopback, bearer token) ----> board (FastAPI + SQLite)
   |  task gate/run/check                         ^
   |     | renders phases from catalog/types.yaml |  close / review / verdict
   |     v                                        |
   |  harness adapter -> one harness run per phase|
   |  DoD check (files in OUT + git) -> loop      |
   |  verify: probes + rerun ---------------------+ (verifier role)
   |  agents sync: catalog -> .claude/, CLAUDE.md, AGENTS.md
```

## 4. Board data model

### 4.1 Tables (`migrations/0001_init.sql`; `schema_meta.version` drives `migrate.py`)

| table | columns (essential) | notes |
|---|---|---|
| `schema_meta` | `version` | one row |
| `projects` | `id, slug UNIQUE, name, path, root_job_id, status(active/archived), created_at` | `path` = project dir (default `projects/<slug>`) |
| `jobs` | `id, project_id, parent_id, type, title, brief, acceptance, status, priority, requested_by, assignee, after_id, approval_required, verify_round, closed_by, evidence_json, result_summary, created_at, updated_at, holdout_required` | `acceptance` immutable after insert; `type` validated against `catalog/types.yaml` (root jobs have type `project`); `holdout_required` (v2): claimable only with sealed holdouts; `workdir`, `workdir_base` (v3): the job clone and the target commit it starts from, set by the first claim of a holdout job, then immutable; `goal_id`, `budget_json`, `ship_mode` (v4): a goal job's goal, its share of the goal's limits and `auto`/`decision` (type in `[ship] decision_types`), computed by the board at filing, then immutable |
| `trail` | `id, job_id, ts, actor, role, kind, body, payload_json` | append-only; kinds: `note status evidence verdict finding move approval review`, and since v2 the level-5 kinds `dod-review holdout ship rollback escalation budget` (`holdout` and, since L5-2, `dod-review` are written) |
| `verifications` | `id, job_id, round, actor, started_at, finished_at, verdict(PASS/FAIL/BLOCKED), probes_json, rerun_json, holdout_json` | the verifier's ledger; `holdout_json` (v2) holds scenario ids, pass/fail, timings, the commit and the commitment digest, never a command or an output |
| `holdouts` (v2) | `id, job_id, hid, kind(proof/regression), sha256, author_label, sealed_at, trail_id, generation, state(sealed/burned/retired)` | a COMMITMENT per scenario (sha256 of the file; its canary is the salt), never content; no delete; commitment columns immutable; `state` only moves forward from `sealed` (DB triggers) |
| `runs` | `id, job_id, run_dir, type, started_at, finished_at, result(MET/UNMET/BLOCKED/ERROR)` | links task runs to jobs; written by `task run --job` through `POST /api/jobs/{ref}/runs`; `GET /api/jobs/{ref}` returns the job's `verifications` and `runs` |
| `goals` (v4) | `id, slug, project_id, spec_text, spec_json, spec_sha256, source(file/chat), session, status(proposed/active/paused/done/stopped/withdrawn), intake(none/planning/filing/filed/refused), created_by, created_at, updated_at` | spec columns immutable (trigger); slug unique among non-withdrawn goals; `filed` is final (a goal is taken in once); no delete |
| `memory_writes` (v5) | `id, path, pool, actor, role, kind(fact/note), state(stored/refused), reason, sha256, commit_sha, run, job_id, at` | every write konstant made to the memory vault and every write it refused (§7.4); append-only (triggers); `actor`/`role` from the token; a note is ATTRIBUTED while its file hashes to its latest `stored` row |
| `ships` (v7) | `id, job_id, goal_id, target(github/branch/apply/command), branch, commit_sha, pre_ref, tip_sha, rollback_sha, state(shipping/shipped/failed/rolled_back/rollback_failed), post_json, reason, follow_up_id, actor, created_at, updated_at` | one row per ship attempt (§7.5), written by the board for the `factory` identity after its own guard; commit, base and target fixed, the state only moves forward, results recorded once (triggers); at most one `shipping` row, a job ships once |
| `shipping_log` (v7) | `id, state(halted/resumed), reason, ship_id, actor, at` | append-only; the newest row says whether shipping is halted (a failed rollback writes `halted`; only the owner resumes) |
| `budget_ledger` (v8) | `id, goal_id, job_id, kind(wall_s/attempts/task_runs/phases/tokens/cost/rollbacks), amount, ref UNIQUE, actor, at` | what the factory spent (§7.6), written by the `factory` identity only; append-only (triggers); `ref` makes each charge idempotent |
| `escalations` (v8) | `id, goal_id, job_id, kind(BLOCKED/DECISION/BUDGET_STOP/LEAK/ROLLBACK_FAILED/HALTED), reason, event_id, delivered_at, delivered_to, acked_by, acked_at, created_at` | what needed the owner (§7.6); one OPEN row per (goal, job, kind) (unique partial index): a kind is told once until the owner acknowledges it; no delete, the rest fixed, delivered and acknowledged once (triggers) |
| `factory_log` (v8) | `id, state(halted/resumed), reason, actor, at` | append-only; the newest row says whether the factory is halted (a notifier that could not deliver, an internal error); only the owner resumes |
| `intake_cards` (v6) | `id, job_id, run, actor, role, tier, continuation(new/continuation), research_required, card_json, sha256, at` | the intake card of each run bound to a job (§6.2.1), recorded by owner or orchestrator tokens only (`POST /api/jobs/{ref}/intake-card`), the sha256 recomputed by the board; append-only (triggers); `job show` lists them |
| `tokens` | `id, role, label, sha256 UNIQUE, active, created_at` | `label` is the actor identity (e.g. `orchestrator`, `verifier`; the factory identities `planner`, `dod-reviewer`, `scenario`, `researcher`, `factory`: §5) |

Hierarchy: depth 0 = project root (auto-created by
`project add`, never closes, no DoD), depth 1 = feature (carries the DoD), depth 2 = task. Depth > 2
is refused. `display_id` is the full path `"<root>.<seq>.<seq>"`, derived at read time; the old form
resolves too. A job without `--parent` is filed under its project root.

Text fields pass through `redact.py` (token-shaped strings, private keys, `KEY=value` secrets) before
insert. `evidence_json` stores `verify_cmd`, `verify_exit` (int), `verify_output` (first 4,000
bytes), optional `control_cmd`/`control_exit`, `commit`, `base`, `self_attested`.

### 4.2 Job states and transitions (`board/transitions.py`, one table)

States: `queued, waiting_approval, claimed, blocked, completed_unverified, verified, reviewed, cancelled`.
Terminal: `verified`, `reviewed`. `cancelled` is closed but reopenable.

| from | verb | to | allowed roles | guard |
|---|---|---|---|---|
| (new) | `add` | `queued` or `waiting_approval` | owner, orchestrator, worker | acceptance non-empty with a DoD line; type known; depth ≤ 2; `approval_required` → `waiting_approval` |
| `waiting_approval` | `approve` | `queued` | owner (a goal job: also the `factory` identity) | not the requester's label; a goal job needs a `dod-review SHIP` from another identity first (409) |
| `queued` | `claim` | `claimed` | orchestrator, worker | not a factory identity (planner, dod-reviewer, scenario, factory), the job's DoD reviewer or sealer, or the planner of a goal job (403); `after_id`, if set, is `verified`/`reviewed`; a `holdout_required` job has at least `[holdout] min_per_job` sealed holdouts (409 `no holdout sealed`; §7.1) |
| `claimed` | `block` | `blocked` | owner, orchestrator, worker | reason required |
| `blocked` | `claim` | `claimed` | orchestrator, worker | — |
| `claimed` | `close` | `completed_unverified` | requester or assignee, owner | evidence contract (§4.3) |
| `claimed`, `completed_unverified` | `review` | `reviewed` | review roles | type in `review_types` (review, docs, design, research); actor ≠ requester, assignee and closer (nobody reviews their own job; F-03); a reviewer verdict `SHIP` and a DONE.md given |
| `completed_unverified` | `verdict PASS` | `verified` | verifier, owner | actor ≠ `closed_by`; a holdout job's PASS carries the verifier's holdout result: every sealed holdout passed, the set's commitment digest, no LEAK (else 409) |
| `completed_unverified` | `verdict FAIL` | `queued` (round+1) or `blocked` at `max_rounds` | verifier, owner | findings appended to the trail |
| `completed_unverified` | `verdict BLOCKED` | unchanged | verifier, owner | reason appended |
| `completed_unverified`, `blocked`, `cancelled` | `reopen` | `queued` | reopen roles | reason required |
| any non-terminal | `cancel` | `cancelled` | owner, orchestrator | reason required |
| any | `move` | (unchanged) | owner, orchestrator | target depth valid; a `move` trail row |

An illegal transition answers 409 naming the current state and the legal verbs; a role refusal
answers 403 naming the required roles. Order: the role is checked first (403), then the state
(409), then the verb's own guard (403 ownership/closer, 409 dependency/type, 422 missing input).
A project root (depth 0) refuses every verb with 409. There is no verb that writes `verified` except a verifier
verdict, and `verified` cannot be left.

### 4.3 Evidence contract on `close`

1. `verify_cmd` non-empty and not a no-op (`true`, `:`, `exit 0`, a bare `echo`/`printf`: it
   cannot fail; F-02), `verify_exit` an integer equal to 0, `verify_output` non-empty.
2. **Vacuity:** output that says it measured nothing ("ran 0 tests", "collected 0 items", "no tests
   found") is refused unless it also reports a non-zero count of subjects; "0 failed"/"0 errors" pass.
3. **Negative control (opt-in):** if `control_cmd` is given it must have exited non-zero and not 126/127.
4. Warnings, never refusals: no `DOCS:` line; every `PROBE:` line points only at the evidence file
   itself (self-attested; recorded in `evidence_json.self_attested`).
Modes per check: `off | warn | strict` in `[board.policy]` (default strict for 1-3).
For a job with holdouts the runner's close evidence carries `COMMIT=<HEAD of the project>` and
`BASE=<the run's base>` (and DONE.md lines can never set either): the holdouts run on exactly that
commit (§7.1).
The CLI builds the payload from the evidence file: `VERIFY_CMD:` (or `=`), every `VERIFY_EXIT=<n>`
line (any non-zero one wins: never close on red), `CONTROL_CMD:`/`CONTROL_EXIT=`, `COMMIT=`,
`BASE=`, `PROBE:` lines, the first `DOCS:` line, and the first 4,000 bytes as `verify_output`. The
board enforces the contract; the client only reads the file.

## 5. Auth and roles

Roles: `owner`, `orchestrator`, `worker`, `verifier`, `viewer`. `konstant board init` mints one random
token per role (`secrets.token_urlsafe(32)`) into `var/secrets/<role>.token` (0600, dir 0700) and
stores only `sha256` in `tokens`. Every API call carries `Authorization: Bearer <token>`; the server
maps it to `(label, role)`. Reads need any valid token (the web view asks for the viewer token once
and keeps it in browser storage). No shared token, no password users, no open registration.
`konstant board tokens --rotate <role>` (owner) replaces a token.

Factory identities (level 5, docs/LEVEL5.md §2.2): `board init` also mints tokens with their own
LABEL - `planner`, `dod-reviewer`, `scenario`, `researcher` (role worker) and `factory` (role
orchestrator) -
as `var/secrets/<label>.token` (`board/policy.py` `IDENTITIES`); `board tokens --rotate ROLE
--label LABEL` replaces one, `--as LABEL` acts as one. The board compares labels: `approve` is
refused to the job's requester (`the requester cannot approve its own DoD`), `claim` and `close`
to a label that posted the job's `dod-review` (`POST /api/jobs/{id}/dod-review`, only the
`dod-reviewer` identity, before any claim) or sealed its holdouts (the owner or the `scenario`
identity seal). Since L5-3: the planner of a goal job never claims or closes it, none of the
identities claims or closes any job (L5-T added `researcher`: the label konstant stores the closed
researcher's summary under in the shared memory pool; its phase itself holds no token), only the `planner` identity files goal jobs and only the
`dod-reviewer` reviews them - both only while the `factory` identity holds the goal's intake at
`filing` (`POST /api/goals/{id}/intake`), so an intake phase holding its token cannot file or review
around the deterministic filing - and the `factory` identity approves a goal job after a
`dod-review SHIP` (§7.3). Under one OS user these labels stay apart because a factory phase runs in
the jail and reads only its own identity's token (§7.2).

The CLI picks a token by `--as <role>` (default `[client] default_role`, `orchestrator`). Role
separation on one machine is procedural, and the design says so plainly:
- the task runner starts harness phases with `KONSTANT_IN_TASK=1` and `KONSTANT_ROLE=worker`; under
  it the CLI acts as `worker` by default and refuses every token but `worker` and `viewer`
  (F-12: phases had held the orchestrator token, which filed and claimed their job);
- the board refuses a verdict from the identity that closed the job, and a review from the
  identity that filed, claimed or closed it (any role);
- for real separation run `konstant verify` as a second OS user that cannot read the
  orchestrator/worker tokens: then the verifier never executes the closer's `verify_cmd`, only a
  DoD `VERIFY_CMD:` (F-10); `konstant doctor` reports which mode is in effect. Agent code a DoD
  command runs still runs as that user; only the jail (§7 step 4) masks its token.
- The redactor also knows the role tokens themselves (registered at board start and rotate), and
  `NAME=value` assignments whose name contains token/secret/password/key (F-14). The DB and
  `var/` are private to the owning user (0600/0700; the CLI runs with umask 077, harness phases
  with the caller's own umask; F-25). Request bodies over 1 MiB answer 413; job lists omit
  brief, acceptance and evidence (F-22). The auth scheme `Bearer` is case-insensitive.

## 6. Task gate

### 6.1 One source: `catalog/types.yaml`

```yaml
version: 1
review_types: [review, docs, design, research]  # close by `job review` into `reviewed`
types:
  code:
    agent: coder
    deliverable: build                          # build | verdict | doc
    summary: Application or library code, including bug fixes and refactors.
    keywords: '\b(implement\w*|build|write|create|develop|refactor|fix|patch|module|...|bug)\b'
    workflow: code                              # catalog/workflows/code.md
    skills: [coding-discipline, test-design, reuse-first, workspace-layout, spike, api-design]
    done_rows: true                             # proof-of-absence + surface rows
    read_only: false
    phases:
      - {agent: architect, step: open,  task: placement plan; nothing is written before it}
      - {agent: coder,                  task: build the deliverable and commit it}
      - {agent: tester,    verdict: TEST-verdict.md,   task: independent tests against the DoD}
      - {agent: reviewer,  verdict: REVIEW-verdict.md, parallel: true, task: adversarial review}
      - {agent: architect, step: close, verdict: ARCH-verdict.md, task: architecture doc matches reality; hygiene holds}
  # frontend, infra, test, security, review, research, docs, design: same schema
# phase keys: agent, step (open|close), verdict (NAME-verdict.md), parallel, when (changed:
# read-only types run the architect only when the run changed a project file), task
surfaces: [backend, db, frontend, api contract, tests, docs, deploy]
verdict_words: {pass: [PASS, SHIP], fail: [FAIL, FIX, RECONSIDER], blocked: [BLOCKED]}
small_shapes: ['^\s*(what|why|how|is|are|does|do|can|could|should|which|who|when|where)\b.*\?\s*$',
               '^\s*(status|ping|hello|hi|thanks|ok|show|list|explain|summari[sz]e)\b']
deliverable_signal: '\b(file|module|package|repo|report|document|tests?|deliver|ship|\.py|\.md|\.sh|\.ya?ml)\b'
imperative: '^\s*(?:please\s+)?(audit|review|inspect|assess|critique|implement|build|refactor|secure|harden|pentest|research|document)\b\s+\S+'
```

Note: the type order in the file IS the classifier order (security, review, docs, infra,
frontend, research, design, test, code). A phase is a **producer** when it has no `step` and either
no verdict file or is run by the type's own agent (a `test` run's tester writes the suite AND its
verdict); a phase with a verdict file is **verifying**. `catalog.py` validates the phase keys,
regexes, unique verdict files per type, a producer per type, and that every phase agent is the
agent of some type.
Level 5 (L5-3): a type may be `flag_only` (`intake`: reachable only with `--type`/`konstant
intake`, never by the classifier or a `[type:]` tag, never filed as a job, not in the routing
table), and a type or one phase may name the `identity` it acts as (default `worker`; `intake`:
`planner`, its reviewer phase `dod-reviewer`; the close-out acts as the type's identity; the phase
manifest records it). `roles` describes the role agents: `orchestrator` and `scenario-writer`.
Each type also carries `workflow` (a `catalog/workflows/<name>.md`) and `skills` (names under
`catalog/skills/`), and a top-level `roles: {orchestrator: {skills: [...]}}` gives the skills of the
one agent that is no type's producer; `catalog.py` validates both on every load.

Consumers: `gate/classify.py` (keywords, small shapes, order = list order, `code` last as the
catch-all), `gate/render.py` (phases, verdict files, workflow name), `gate/check.py` (verdict files,
`read_only`, `done_rows`), board (`type` validation, `review_types`), `agents/generate.py` (agent ↔
type, skills, routing table in CLAUDE.md). `catalog.py` validates on load: every phase agent has
`catalog/agents/<agent>.md`, every skill has `catalog/skills/<name>/SKILL.md`, every workflow file
exists, every type has exactly one producer agent and that agent is the type's `agent`, every agent
is the `agent` of exactly one type (orchestrator excepted). A violation stops every consumer.
The structural rules are checked on every load; the file cross-references are checked with
`check_files=True` by the consumers that use those files (gate, generator, doctor). The board needs
only type names and `review_types`, so it loads without them. Root lookup: `[catalog] path`, env
`KONSTANT_CATALOG`, `<workspace>/catalog`, then the source tree.

### 6.2 Classifier (`konstant task classify`)

Deterministic, no model: an explicit `[type:x]` tag wins (unknown tag → NOTE + keyword fallback,
`why=unknown-tag:<x>`); else a question (the FIRST small shape, under 400 chars) that is not a
request ("can/could/would/will you ...?") → `small`; else the first type whose keyword regex
matches, when the task also carries a deliverable signal or is ≥ 400 chars (`keyword:<word>`);
else a bare imperative naming a target ("review the parser", "add retries to the client") → that
type (`imperative:<word>`); only then the other small shapes (a message that is only a chat
opener; a read-only opener like "show"/"list") → `small`; else no deliverable signal → `small`
(`no-deliverable`); else `code` (`deliverable-signal`). `--type` on gate/run forces a type
(`why=flag`). A task ending in `?` is NOT small by that fact alone (a self-answered imperative
must still be gated). F-16: the earlier order (every small shape first) let "ok, implement X"
and "Can you implement X in a.py?" run ungated.

### 6.2.1 Intake: size tiers, the intake card, research, the licence gate (wave L5-T)

`konstant/intake/`, deterministic, no model (docs/CONCEPTS.md "Intake" has the user-facing rules).

- **Tiers** (`tiers.py` `decide`, after the classifier and `--type`): `[tier:x]` tag (owner
  override; on a small task a tier other than inline gates it with the keyword type or `code`;
  `factory` on a bound job is `agent`) -> small = `inline` -> `factory` (a long-running phrase AND
  a mechanical acceptance AND a `build` type not in `[ship] decision_types`; a long-running task
  that fails the other two gets a size tier and a `factory-unsuitable:` note) -> `max` (a
  whole-scope phrase, or more parts than the cap) -> `fanout` (>= `[intake] fanout_min` parts:
  list items, distinct file paths, an explicit count, counted before the DoD section) -> `agent`.
  The cap = `[harness] max_concurrency // [harness] max_parallel` (at least 1; unset slots = one run
  at a time); `task classify` prints the tier, its reason, the agents and the cap with its source.
  `task run` refuses `factory` (exit 2, how to file it as a goal) BEFORE any job binding or
  filing, runs `inline` as the small path, and works `fanout`/`max` as one typed run, saying the
  fan-out is the orchestrating session's; the runner's parallel phases are capped at
  `max_concurrency` too (`task_run.max_parallel`).
- **The intake card** (`card.py` `build`, called by `cli/task.py prepare` for every typed task,
  before the record is written): type and tier with reasons; new or continuation (bound job ->
  continuation; an open job or active/proposed/paused goal sharing paths or keywords ->
  continuation; else new); related jobs (`/api/search` per path and keyword, project-scoped) and
  goals; prior work (`/api/memory/recall` with the viewer token: shared pool and owner notes,
  verified-job lessons first, as the board orders them); reuse candidates (named files that exist,
  project files by name, matching catalog skills); `research_required` = new AND nothing related
  AND no memory hit AND `[intake] research = "required"`. An unreachable board: no lookup, no
  requirement, a warning (the card says `board: unreachable`). Stored in the run record (`card`,
  a run fact the check trusts like `task` and `type`), rendered after the gate block (outside the
  3,300-character budget, which measures rule text), put into every phase prompt but the
  close-out, and posted to the job (`POST /api/jobs/{ref}/intake-card`, owner/orchestrator only;
  table `intake_cards`, a `note` trail line).
- **The researcher** (`research.py`): when the card requires it, `task run` (and `konstant intake`
  for a goal) runs it before the first phase; an interactive session runs `konstant task research
  RUN`. One phase of agent `researcher` as identity `researcher` on the workspace's harness, always
  in factory mode (jailed on any adapter; no jail -> state `unavailable`, never open), under
  `confinement.RESEARCH` whatever the profile (`for_phase`): network on, `home_read` off (`$HOME`
  masked; `harnesses/base.py program_roots` keeps the phase's own program and runtime reachable,
  read-only, on every adapter (dsh included): argv[0], its `#!` interpreter, the programs a shell
  launcher execs, every argv item that is a program file, each with its install root (the
  outermost directory below `$HOME` with a `package.json`, `node_modules`, `pyproject.toml`,
  `pyvenv.cfg` ...); never `$HOME` itself, and the credential masks still apply inside a kept
  root; L5-6b), no credentials, no ssh agent, no docker socket, no host write; `tokens=()`, no memory
  server; masked besides the core: `projects/`, `var/runs`, `var/logs`, `var/factory`,
  `var/harness`, `var/sessions.json`, the board DB. Its cwd, harness home and run dir live in
  `var/research/<run>/` (machinery `DIRS` and `SEALED`: no phase reads or writes it; its own dirs
  are bound after the mask, as the scenario writer's drafts are); an argv-template harness gets
  `HOME`/`XDG_*` in that private home. konstant parses `SUMMARY.md` (`parse`): only `RESEARCH`,
  `SOURCE | S<n> | <http(s) URL> | LICENCE <id> | ...`, `FINDING | ... | S<n>`, `REUSE | ... |
  S<n>` and `NOTHING-FOUND` rows survive; an uncited row, a bad source, a missing licence, control
  characters, > 16 KiB or an instruction-shaped line (`INJECTION`) refuse it; a TOO-LONG
  refusal re-asks the same researcher ONCE with the byte limit named (MC 13475; INJECTION and
  CONTROL refusals are final). The accepted summary
  is rendered by konstant (`render`, framed as data), stored as a note in the shared pool through
  the `researcher` token (tags `research`, `licence-notes`), written to `result.json` and handed to
  every phase prompt (`rec["research"]`); a refused one is described, never passed on.
- **DoD rules** (§6.4): `research` (card required research -> `result.json` for this run exists;
  `unavailable` warns) and `licence` (below); both unexcusable.
- **Licence gate** (`licence.py`, `gate/rules/licence.py`): `COPIED | <path> | <source> | <SPDX>`
  rows in DONE.md or `OUT/LICENSES.md` must name a licence compatible with the project's (LICENSE
  phrases/SPDX, pyproject.toml, Cargo.toml, package.json; unreadable -> permissive only); a changed
  code file (project diff vs the run base by plumbing, as `lastmile`; OUT source files) whose added
  lines carry a provenance note, a foreign SPDX id or a URL of the run's research sources needs a
  row. Documents are not scanned. `done.py` treats `COPIED` rows as non-matrix rows.

### 6.3 Gate block and run record

`konstant task gate "<task>" [--job N] [--out DIR] [--harness NAME] [--cwd DIR] [--session ID]
[--file-job]` prints the task prefixed with a block
(`=== TASK GATE (type) ===` … `=== END TASK GATE ===`) stating only run-specific mechanics: type,
numbered phases with agent + verdict file (and where the orchestrating session finds the agent
profiles: `.claude/agents/` for Claude Code, `.dsh/agents/` + `subagent` for dsh, `--harness`), the OUT dir, the `konstant task judge` command, the
DONE.md shape, the 3-cycle cap with BLOCKED rows, "never write or edit a verdict file yourself",
the git last mile, and a pointer to skill `workflow-<type>` for everything else. Budget: 3,300
characters for the `code` block (a test keeps it). It also writes the run record
`var/runs/<stamp>-<slug>/record.json`: task, type, why, mode (`interactive` from `task gate`,
`runner` from `task run`), phases, `read_only`, `done_rows`, `exercise`, verdict words, OUT, project
path, git top + base commit, start epoch, job id (+ its acceptance), the `[gate]` settings in force,
and the judge and check commands (`<python> -m konstant task judge --run <run>` /
`... task check <run>`, absolute so they work from any cwd). The check needs nothing but the run
dir. `--job N` must name an existing open job (a reachable board that says the id does not exist →
exit 2; a verified/reviewed/cancelled job → exit 1; an unreachable board → a warning).
A small task is printed unchanged and writes no record.

OUT defaults to `<project path>/.audits/<YYYYMMDD-HHMMSS>-<slug>/out/` (`<run dir>/out/` when the
task names no project); scratch goes under `OUT/.tmp/`. Budget is measured with the python path,
run dir and OUT replaced by fixed tokens (`render.block_len`).

### 6.4 DoD check (`konstant task check <run>`), rules kept and dropped

Exit: `0` MET · `3` UNMET (one reason per line) · `4` BLOCKED (nothing unmet, but DONE.md honestly
reports unverifiable claims; never resumed, never MET) · `5` the check itself failed · `2` usage.

| rule | kept as | statement |
|---|---|---|
| verdicts | `rules/verdicts.py` | a **verdict file** is a `*verdict*.md` file DIRECTLY in OUT (L5-L2: OUT's top level is the verdict namespace; konstant reads a phase's verdict only from `OUT/<its catalog name, cycle suffixed>`); a file in a subdirectory, a verifier's private `OUT/verify-<stem>/` included, is evidence or deliverable whatever its name and is in every pin that covers its place. Fresh verdict files end with exactly one `# VERDICT: <word>` line; at most one `# JUDGED:` line |
| phases | `rules/phases.py` | every verifying phase has a fresh verdict file named for it; a cycle writes a new suffixed file (`-c2`); the newest decides; after 3 cycles a non-pass verdict counts as BLOCKED |
| judged | `rules/judged.py` | a decisive PASS verdict's `# JUDGED: <sha>` equals the content hash of OUT (minus verdicts/DONE/CYCLES/.tmp) + the git diff of the project tree vs the run base (a project that is not a git tree: every project file outside OUT), recomputed by replaying the args recorded with the pin; mismatch = edited after judging (the changed paths are named); unrecorded args (`PIN-ARGS-UNRECORDED`) / base mismatch (`PIN-BASE-DIFFERS`) = UNMET by name; the judge refuses an EMPTY state (exit 2). **Scoped pins** (L5-F2b; REVIEW L5-R2 item 5a): each verifying phase that is not its type's producer (`catalog.scoped`, the record's `own_dirs`) owns `OUT/verify-<stem>/`, which the jail binds read-only to every other phase; for a scoped verifier also every file already in OUT outside the private dirs; `task judge --for <verdict>` pins the phase's inputs (OUT outside the private dirs, the project drift) + its own dir only, so another verifier's later evidence no longer stales it; the check derives the scope from the verdict's NAME, never from the args (`PIN-SCOPE-DIFFERS`); a private dir holding files with no decisive verdict of its owner is `UNPINNED`; a pin without `--for` still covers everything |
| done | `rules/done.py` | DONE.md rows `ID | claim | STATUS | evidence`, STATUS in PASS FAIL BLOCKED N/A UNVERIFIED; the header is only a line whose first four cells are exactly those names (F-09); FAIL/UNVERIFIED/placeholder evidence/N/A without reason = UNMET; ≥1 PASS row; with a job, one `DoD-<n>` row per row of the job's DoD (`board.dod.dod_rows`), PASS or BLOCKED, never N/A (F-21); `DECLINED | <claim> | job <id>` excuses an EXCUSABLE condition only when the claim quotes it (≥2 contiguous shared words, claim ≥3 words) AND job `<id>` carries an owner-role note/approval `DECLINED: <the same claim>` read from a reachable board (F-01: a quoted "owner statement" and "any existing job" were text the close-out agent could author); offline or unreachable = unresolved (fail closed); never excuses the rules verdicts, phases, judged, tests, verified, authorship, holdouts, backlog, research, licence; `DECLINED`/`DISPUTE`/`COPIED` rows are not matrix rows; a row whose claim is about a sealed store (the research store, the holdout store, the memory vault/index: `SEALED_CLAIM`) is ignored with a warning whatever its status, never the PASS row, never BLOCKED (no phase can read those stores; the rules research, holdouts and verified check them; `DoD-<n>` rows are never ignored; L5-6b) |
| tests | `rules/tests.py` | the test command passes: `[gate] test_cmd` read from the WORKSPACE config, never the record (F-06); `auto` = `pytest` over `test_*.py` under OUT and over the project when it holds Python test files outside OUT (F-18); each scoped verifier's `OUT/verify-<stem>/` is its own pytest session whose failure is that verifier's (`verifier:<verdict>`), the rest of OUT the producer's (L5-L: the producer cannot write a private dir, and was resumed on a tester's colliding copies there); every run of agent code goes through `konstant.jail` (bubblewrap: read-only root, writes to OUT/project/private tmp, secrets + credential dirs masked, no network) when it works |
| last mile | `rules/lastmile.py` | in a git tree: no untracked file created during the run outside OUT/.audits/.tmp; no marker words (`TODO`, `FIXME`, `XXX`) added to source since start; changed test files pass |
| hygiene | `rules/hygiene.py` | non-test source in OUT > 400 lines needs a `reason` in its first 5 lines; a project source file the run grew past 600 lines without one = UNMET (thresholds configurable) |
| absence | `rules/done.py` | build types: ≥1 `N<n>` proof-of-absence row or `N1 | proof of absence | N/A | <reason>` |
| surfaces | `rules/done.py` | build types: one `surface <name>` row per surface, PASS or N/A with reason |
| exercise | `rules/exercise.py` | Python only: tests under OUT enter at least one function of every non-test `.py` in OUT (traced run) |
| holdouts | `rules/holdouts.py` | the verifier's newest holdout result since the run start: each failed holdout UNMET `holdout H<n> failed (hint: ...)` (owner producer), a LEAK or a commitment mismatch BLOCKED; a `DISPUTE \| H<n> \| <why>` row in DONE.md is BLOCKED (an owner decision, never resolved automatically, excuses nothing), a malformed one UNMET; unexcusable (§7.1) |
| backlog | `rules/backlog.py` | `intake` runs only: the deterministic filing rules (`factory/backlog.py`, §7.3) hold; a brief that would be refused is UNMET (owner producer: the planner is resumed with the reasons), a job without a SHIP line in the newest `DOD-verdict*.md` is the DoD reviewer's; unexcusable |
| research | `rules/research.py` | the run record's intake card requires research (§6.2.1): the closed researcher's `var/research/<run>/result.json` must exist (owner orchestrator; `unavailable` = a warning); unexcusable |
| licence | `rules/licence.py` | copied code: every `COPIED` row's licence is known and compatible with the project's; a changed code file with a provenance mark has a row (owner producer); unexcusable (§6.2.1) |
| verified | `rules/verified.py` | the run's job, once closed, has a `konstant verify` verdict newer than the run start; FAIL = UNMET, BLOCKED = BLOCKED; a board that cannot be read = UNMET (fail closed); `task check --offline` skips the rule with a warning (the evidence the runner closes with uses it, so the verifier's re-run does not wait on its own verdict) |
| authorship | `rules/authorship.py` | runner mode: EVERY verdict file (superseded cycles too) must have been created by the phase run konstant named it for (the manifest's `verdict`: the catalog name, cycle suffixed; L5-L2: no longer a stem match, which let a member of a parallel group create another member's next-cycle file) and touched by no other phase run, every file of a private dir `OUT/verify-<stem>/` must have been created, modified or deleted only by its owner's verifying phase (L5-L2: who wrote it, never its name, makes it the verifier's; the jail refuses the write, the manifests prove it without the jail), and its content must equal the sha256 the last phase that touched it recorded (F-05: a change outside every phase window); otherwise UNMET `AUTHORSHIP:` (also for a verdict file no phase run created). No re-run can undo it: the loop stops (owner `none`). Inside a parallel group (one shared snapshot) a verdict file is credited to the member konstant named it for, a private-dir file to the dir's owner. Interactive mode: an unattributed WARNING |
| cleanup | `rules/cleanup.py` | DONE.md carries `CLEANUP: <what was moved/removed and where>` or `CLEANUP: NONE-NEEDED`; `[gate] cleanup = warn` (default) or `fail` |

Scoped pins, where they differ from the review's sketch (REVIEW L5-R2 item 5a; recorded here as
the deviation): the verdict file itself stays at OUT's top level (the authorship rule already
proves who wrote it, and every adapter and the dsh plugin name it there), and the PROJECT stays
writable for a verifying phase (a verifier may plant and restore a fault, the closing architect
may fix a document): a project change is in every pin, so it stales every verdict it touches,
which is the integrity rule, not a speed problem. What is narrowed is only another verifier's
private dir; what the jail adds is that nobody but its owner can write that dir, and that a
scoped verifier cannot change the OUT files it judges. Without konstant's jail (a level-4 phase
on an adapter that does not confine) the narrowing is still safe, because every private dir is
pinned by its own verdict, but nothing stops the write: the pin catches it afterwards, and since
L5-L2 the authorship rule taints the run (a private dir is its owner's alone).

**Verdict identity** (wave L5-L2; LEVEL5 "L5-L2 as built" has the live case). konstant, not a file
name, says what a verdict is: the file `OUT/<cycle_name(verdict, c)>` it told one phase run to
write (the prompt's KONSTANT-VERDICT, the manifest's `verdict`). The rule, from the integrity
argument:
- *What a verifier may write in its own private dir*: anything, under any name. Those files are
  its evidence: never read as a verdict, pinned by its own verdict (an edit after its pin stales
  it), and written by nobody else (the jail binds the dir read-only to every other phase; the
  manifests prove it: a create/modify/delete there by any other phase run is `AUTHORSHIP`).
- *How verdict files are identified*: by place and by the phase run konstant named them for. Only
  `*verdict*.md` files directly in OUT are verdict files (format-checked, out of the pins, decided
  by the highest cycle per phase); each must be created by the phase run whose target it is and
  touched by no other. Any other top-level verdict-named file is nobody's target: `AUTHORSHIP`.
- *What it still stops*: forging (a phase writing another phase's verdict, top level: no phase
  run had that target -> tainted); shadowing (a verdict-named file in a private or shared subdir
  never counts, so a higher "cycle" there cannot override the real verdict; a member of the
  tester || reviewer group creating the tester's NEXT-cycle file at the top level is nobody's
  target -> tainted); planting evidence in another verifier's dir (tainted, jail or not);
  editing evidence after judging (stale pin). What it no longer does: refuse a verifier's own
  evidence for its name (the live false positive), or keep verdict-named evidence out of its pin.
  Two refusals got stronger on 237521d's code: a reviewer's `verify-review/TEST-verdict-c9.md`
  PASS, and a reviewer's top-level `TEST-verdict-c2.md` created inside the parallel group, each
  overrode the tester's FAIL there (MET), because one shared snapshot credited the file to the
  tester by its stem. What one shared snapshot still cannot tell apart: a group member writing
  another member's EXACT target before that member does (the jail does not stop it, the owner's
  own write then replaces it; stated, not new).

Every finding carries an owner (`producer`, `orchestrator`, `verifier:<file>`, `none`) that the
loop resumes. Rule order is fixed because the repeat-stop compares the FIRST reason: verdicts,
phases, authorship, judged, backlog, research, done (+absence, surfaces), cleanup, tests
(+exercise), lastmile, hygiene, licence, holdouts, verified; the DECLINED filter runs last.

What the check trusts (F-06, F-11): only run dirs directly under `<workspace>/var/runs/` (the
workspace of KONSTANT_HOME / `--config` when the caller has one, else the one the run dir sits
in); from the record only run facts (task, type, OUT, project, base, start, job + acceptance,
mode); phases, read_only, done_rows, exercise, verdict words and the `[gate]` settings are
re-derived from that workspace's catalog and `konstant.toml`. konstant's own git reads in the
rules (judged, hygiene, lastmile, `project_changed`) never run `git diff`/`status`/`show`: the
drift is listed with plumbing (`ls-tree`, `ls-files`) and hashed by konstant on the raw bytes,
added lines come from a Python diff of the `cat-file` blob, and every git call runs with system
and global config off, no fsmonitor, no hooks, no transports (F-04).

Left out, with reason: a transcript bash lexer (it produced repeated false UNMETs in
practice); transcript-dialect authorship parsing (tied to one harness's event format; replaced by
phase manifests); leaf/HANDBACK routing (exists only when children inherit the orchestrator's
gate; the runner knows each phase's role); research close-out lines into external memory stores
(deployment-specific); a legacy cutover date for JUDGED; a deliverable-pair env channel (no
nested gates in v0.1); a reduced infra phase set for board-backed jobs (every job is verified by
`konstant verify`); a model-endpoint pre-flight before spawns.

### 6.5 Phase runner (`konstant task run`) and the DoD loop

`--harness NAME` (an adapter: claude, codex, gemini, dsh) runs every phase of that run on
that adapter; `--harness "<template>"` stays a command template.

The runner is the enforcing mode: konstant, not the model, drives the phases.

1. Classify; `small` → one harness run with the task as-is in the project dir (the workspace
   without `--project`), no loop, exit = harness exit; a small task with `--job` exits 2 (an
   ungated run never closes a job; force a type with `--type`; F-26).
2. Write the run record (§6.3); take the project's lock `var/locks/project-<hash>.lock` (flock,
   held for the whole run: a second run on the same project exits 2; F-28); optional `--job N`
   is claimed if queued. The runner makes itself a child subreaper (Linux) and composes every
   agent profile ONCE into memory and `<run>/profiles/` (F-08: a phase that edits `catalog/`
   cannot change a later phase's prompt).
3. For each phase in order (consecutive `parallel: true` phases run concurrently, up to
   `[harness] max_parallel`; `max_parallel = 1` runs every phase as its own group, F-15): build
   the prompt = the snapshot profile + phase brief (task, DoD, OUT, the verdict file name, the
   judge command for verifying phases, "you are a leaf: never spawn agents"); snapshot OUT (path
   → sha256); run the harness (§9); SIGKILL every process the phase left running (a detached
   process is re-parented to the subreaper, so it stays findable; `gate/reaper.py`, F-05);
   snapshot again; write `phases/<n>-<agent>-c<cycle>.json` with created/modified/deleted files,
   the sha256 of each verdict file it left, exit code, duration. A verifying phase whose
   harness CRASHED (exit neither 0 nor the timeout's 124) before it wrote its verdict file is run
   once more in the same cycle (`<label>-retry.log`, manifest `retried: true`; wave L5-L: a
   malformed model tool call ended a live DoD reviewer in 2 minutes, and as "no verdict file" it
   cost the producer a whole cycle). Its verdict is then judged by every rule as before. A
   PRODUCING phase (no verdict, not the close-out, not in a parallel group) that exits 0 having
   changed nothing - OUT's snapshot and the project's state (`judged.project_state`) both equal
   before and after - is run once more the same way (L5-L2: live run L5-L's 11 s planner with no
   work passed as a cycle; the unchanged work was judged again and the cycle was spent).
4. Back-edge: a verifying phase whose verdict is FAIL/FIX/RECONSIDER re-runs the producer with the
   verdict text as context, then the verifiers again (new suffixed verdict files). Cap: 3 cycles.
5. Close-out phase: the `orchestrator` profile writes DONE.md and CYCLES.md from the artifacts,
   and nothing else in OUT (wave L5-L): in the jail every judged OUT file and every verifier's
   private dir are read-only to it (`out_ro`), and any other file it creates in OUT is moved to
   `OUT/.tmp/closeout/` (scratch, never judged; the manifest's `moved_to_scratch`;
   `gate/record.py closeout_scratch`). Live, a close-out wrote a timestamped re-check transcript
   at OUT's root after every resume and staled the verifiers' pins faster than they re-pinned.
   Its prompt scopes the claims (`gate/runner.py CLAIM_SCOPE`): only what it can read (OUT, the
   project, the task); never a row about konstant's sealed stores or the board, which the check
   covers itself (L5-6b).
6. `konstant task check`. UNMET → re-run the phase that owns the first reason (producer: the
   producers, then every verifier that ran, with new cycle files; `verifier:<file>`: that phase;
   orchestrator: DONE.md), then the close-out, up to `[gate] max_resumes` (3); stop early when
   the first reason repeats unchanged between two rounds (whitespace, timestamps, shas and the run
   paths normalised) or when its owner is `none` (AUTHORSHIP). BLOCKED is never resumed.
   The resume that first meets a repeated unchanged reason is ESCALATED once: its feedback names
   the prior failure and demands a material change or an honest partial (MC 13475: respawning
   the identical producer on the identical FAIL was half of the bench's reward-0 episodes); a
   second unchanged repeat stops. A loop that stops UNMET with its cycles spent delivers the
   partial: the project's uncommitted work is committed (`loop.deliver_partial`; partial
   delivery beats zero delivery).
7. MET with `--job` → `konstant job close` with evidence = `VERIFY_CMD: <python> -m konstant task
   check --offline <run>` + `VERIFY_EXIT=0` + the DONE.md rows (`<run>/evidence.md`), then
   `konstant verify` when `[gate] verify_after_close = true`; the run is linked to the job in the
   `runs` table. Exit: 0 MET (and verify PASS), 3 UNMET or verify FAIL, 4 BLOCKED, 5 check error.

A job with sealed holdouts (§7.1) runs in factory mode (§7.2): every phase confined in the jail on
any harness (`Adapter.confines` with `factory`), the job claimed, then its clone made and used as
the run's project. Without a working jail (`[gate] jail`, bubblewrap) the run exits 2 `holdouts
need a confined phase` before it claims anything; `task gate` refuses such a job the same way (an
interactive session is not confined). Its phase prompts say only THAT holdouts exist and how many (`KONSTANT-HOLDOUTS: <n>`
and a short "Holdouts" paragraph); the close evidence carries `COMMIT=`/`BASE=` (§4.3).

Read-only types: the conditional opening architect never runs under the runner (nothing is known
to change before the work); the closing one runs when the project changed. The cycle log the
runner keeps is handed to the close-out prompt as `KONSTANT-CYCLE-ROW:` lines (one per cycle),
and with a job the DoD rows as `KONSTANT-DOD-ROW: DoD-<n> | <row>` lines (the gate block lists the
same ids for interactive runs).

Interactive mode (a person or an orchestrating session drives subagents): `konstant task gate`, the
generated CLAUDE.md tells the session to spawn one subagent per phase using the named agents, then
`konstant task check`. Same rules, minus mechanical authorship.

Signals: SIGINT/SIGTERM stop the running harness process group and end stderr with
`konstant task: KILLED (<sig>) after <n>s — DoD UNMET`, exit 128+signal.

### 6.6 Gated sessions: job binding, `task close`, the dsh plugin

A person's own dsh session gets the loop of the runner through a dsh plugin, `konstant-gate` (`harnesses/dsh_gate/index.ts`, TypeScript on dsh's
cordis API, vendored build `konstant-gate.mjs` whose first line records the sha256 of the source;
the build imports no dsh package at run time and calls konstant with argv, no shell). `agents
sync` copies it to `.dsh/konstant-gate.mjs` and writes `.dsh/konstant-session.patch.yml` (the
plugin row with `[gate] max_resumes`, `verify_after_close`, `file_job` and `[board.policy]
max_rounds`) and `.dsh/agents/<agent>.md` (the composed profiles; dsh has no named subagent
profiles). `konstant dsh APP [ARGS]` (`cli/dsh.py`) starts `dsh --profile APP` with both patches,
`DSH_HOME` in `var/harness/dsh/session/` and the session in the project's directory. The session
is unjailed, so before the start it refuses with exit 1 (fail closed; G-01/G-02/G-05): when `agents sync --check` for dsh finds drift (the plugin and patches it
loads must be konstant's, byte for byte); when a profile of the session home holds installed
packages (`node_modules`, `.dsh-module-fallback`: they resolve before dsh's own bundles); and when
`harnesses/dsh.py compose_layers` (the app, both patches, the session environment,
`--dump-config`, no model call) cannot read the composition or finds a foreign layer.
`compose_layers` judges the COMPOSED result: a baseline composes the profile with a fresh, empty
DSH_HOME and no patch (it must name a layer, and dsh must have created that home's profile, else
a launcher forces its own home); the real composition must name each of konstant's patches; every
other origin (an id-patch or insert-only layer, a home layer, a bundle the baseline did not
compose) is foreign. Phases cannot write the session home: `var/harness/` is konstant machinery
(§9). `--dry-run` runs no dsh.

- `agent/pre-step`: every user message of the session that is not empty, not a `/`-command and
  not from a delegated child (`origin = subagent` or delegation depth >= 1) goes through `konstant
  task gate --json --harness dsh --cwd <session cwd> --session <id> [--file-job] -`; a typed task's
  text is replaced in place by block + text (+ `[job:N]` when bound); a failing gate passes the
  text UNGATED with a notice. Inside a runner phase (`KONSTANT_IN_TASK=1`) the plugin installs
  nothing. A child's bash gets `DSH_KONSTANT_ROLE=worker DSH_KONSTANT_IN_TASK=1` (dsh's `shellEnv`,
  whose registry takes `DSH_*` keys only and drops a contribution with any other key: until wave
  L5-L the plugin's `KONSTANT_*` keys never reached a bash call; `client.marked` reads both).
- `agent/turn-stopping`: `konstant task check --offline <run>`; UNMET steers a nudge into the same
  turn up to `max_resumes`, stopping when the normalised first reason repeats; BLOCKED and check
  errors end with a notice; MET with a job runs `konstant task close <run>`; a verify FAIL is
  steered back with the verifier's reasons on its own budget (`max_rounds`), the UNMET budget
  reset; MET with `file_job` and no job = UNBOUND. Every decision is logged to
  `var/logs/konstant-gate.log`.
- Job binding (`cli/task_session.py`): `--job N` or a `[job:N]` tag; else `--session ID`'s open
  bound job (`var/sessions.json`); else with `--file-job` a new job under the project of `--cwd`
  (the task text is the brief, so the board refuses it without a DoD). With `--session` the bound
  job is claimed when queued or blocked.
- `konstant task close RUN`: the offline check must be MET (else its exit code and reasons), the
  job is claimed again when a verify FAIL sent it to `queued`, then `close_and_verify` (§6.5 step
  7). `--json` prints `verdict`, `reasons`, `status`. Exit as §6.5 (0 PASS, 3 FAIL, 4 BLOCKED, 5).

The plugin reads no transcript: in a session, verdict authorship stays a warning.

## 7. Verifier (`konstant verify`)

`konstant verify <job> [--dry-run] [--json] [--no-rerun]` and `konstant verify --pending`. Runs with
the verifier token. Steps:

1. The job must be `completed_unverified` (else exit 2, naming the state).
2. Collect `PROBE:` lines from the job's acceptance (source `dod`) and from the stored evidence
   (source `closer`). Format: `PROBE: <command> => <regex>`; `PROBE-REFUSED: <command> => <expect> =>
   <reason regex>` asserts that the allowlist refuses a line (never run).
3. Parse each command with `shlex` (no shell). Every token must match a safe-character class
   (`; & | $( `` ` `` > < newline` refused before shape matching). The argv must match one shape:

| shape | constraint |
|---|---|
| `test -e|-f|-d PATH` | output is the literal `ok` / `absent` |
| `ls -ld PATH`, `stat -c FMT PATH`, `sha256sum PATH` | — |
| `grep -c PATTERN PATH` | pattern is an operand, never an option |
| `git -C TREE rev-parse HEAD|--verify REF`, `git -C TREE log -1 --format=%H|%ae|%s REV`, `git -C TREE branch -r --contains SHA`, `git -C TREE blob-sha256 REV:PATH` | plumbing only; git env pinned: no system/global config, no prompts, `core.fsmonitor=false`, no hooks, `protocol.allow=never`, empty credential helper, `gpg.program=/bin/false`. F-04 removed `status --porcelain` (a repo's clean filter runs on stat-dirty files) and `ls-remote` (a repo's `uploadpack` runs): repo-local config cannot be switched off, so only shapes that never convert worktree content or talk to a remote stay |
| `curl -s [-o /dev/null -w %{http_code}] URL` | GET only; host in `[verify] url_hosts` (default loopback) |
| `systemctl [--user] is-active|is-enabled UNIT`, `systemctl [--user] show UNIT -p PROP` | — |
| `docker inspect -f FMT NAME` | — |
| `sqlite3 -readonly DB "SELECT …"` | one statement, starts with SELECT |
| `<binary> --version` | binary resolved on PATH |
| `konstant job show ID --json` | board read-back |

   PATH/TREE/DB operands must resolve (realpath) under `[verify] path_roots` (default: the workspace
   and each project path), never into the workspace's `var/` (F-29), and the RESOLVED path is
   what runs (F-35). A project path itself may not be `/`, the user's home, the workspace or an
   ancestor of it, or inside `var/` (`project add` refuses it; F-13). The regex must be non-trivial (`.*`, `.`, `^`, `\w`, `[0-9]+` and any
   regex that matches the empty string are refused). Timeout `probe_timeout_s` (20), output cap 64 KiB.
   A non-match is a CONTRADICTION; a refusal/timeout/error is UNVERIFIABLE.
4. Re-run: the command is the DoD's `VERIFY_CMD:` line when it has one (written by the requester),
   else the closer's `verify_cmd` - and that only in procedural mode: when this OS user cannot read
   an existing orchestrator/worker token (OS-separation mode) the closer's shell is never executed
   by the verifier (F-10). It runs with `/bin/sh -c` in the project dir, a scrubbed env (no
   `KONSTANT_*`, no token variables), timeout `rerun_timeout_s`, inside `konstant.jail` when
   bubblewrap works (`var/secrets/` and credential dirs masked, writes only to the project dir, an
   own pid namespace; `[gate] jail`). Without the jail it runs as the invoking user, the same reach
   the agent had. Disable with `[verify] rerun = false` or `--no-rerun`. If `evidence.commit` is
   set, it must be reachable from the project's HEAD, else FAIL.
5. Settle: **PASS** = (re-run exit 0, or no re-run) AND ≥1 `PROBE` of the DoD (source `dod`)
   matched AND every probe matched · **FAIL** = re-run exit ≠ 0 or any contradiction ·
   **BLOCKED** = nothing independent verified (no DoD probe matched: a re-run or the closer's own
   probes replay the closer's claim; F-02), or only unverifiable probes.
6. Record a `verifications` row and a `verdict` trail row (kind reserved for verifier/owner), then the
   transition from §4.2. `--dry-run` prints the result and writes nothing.

Holdouts (§7.1) run after the probes and the re-run and extend step 5: a commitment mismatch or
a LEAK is BLOCKED first; a failed holdout or a LEAK-SUSPECT is FAIL; an unrunnable holdout is
BLOCKED; PASS needs the level-4 PASS AND every sealed holdout passed (holdouts alone never pass a
job). The result's `holdouts` key and `verifications.holdout_json` carry ids, pass/fail, timings,
the commit and the digest only.

Exit: 0 PASS, 3 FAIL, 4 BLOCKED, 2 not found / wrong state, 1 refusal; `--pending` exits 3 if any
job FAILs, else 4 if any is BLOCKED, else 1 if one errored, else 0. Decisions: a re-run that
times out is unverifiable (BLOCKED), not FAIL; `--as owner` posts with the owner token (the
closer rule still applies), otherwise the verifier token is used and `--dry-run` reads with the
viewer token; `test`, `curl`, `sqlite3` and `blob-sha256` run natively in Python (no binary
needed, no redirects followed, sqlite read-only with a SELECT-only authorizer); every probe runs
with a scrubbed env and git pinned (`GIT_TERMINAL_PROMPT=0`, no fsmonitor, no credential helper,
`gpg.program=/bin/false`, `--no-show-signature`). The JSON result carries `job`, `display_id`,
`verdict`, `reasons`, `probes`, `rerun`, `dry_run`.

`konstant job lint <brief>` flags DoD rows that describe live state but carry no PROBE, and PROBE
lines the allowlist would refuse (exit 1, `PROBE REFUSED:` lines; roots = the verifier's own root
builder over the board's projects, `[verify] path_roots` + `projects/` when the board is down) —
at filing time, before the work starts. `job add` prints the same PROBE warnings (F-30).

### 7.1 Holdouts (level 5, pillar A; docs/LEVEL5.md §3)

A holdout is a black-box acceptance scenario for one job, sealed before the producer claims it,
stored where no producing phase can read it, and run only by the verifier on the commit the job
closed with.

- **Format** (`holdout/lint.py`): one file per scenario, `KEY: value` lines (`#` lines are
  comments): `SCENARIO`, `KIND` (`proof`: must fail on the base; `regression`: must pass before
  and after), `RUN` (shlex-split and run as an argv, never through a shell: control characters
  and shell operators outside quotes are refused, and so is a test runner), `EXPECT_EXIT`,
  `EXPECT_OUT` (the whole stripped stdout) or `EXPECT_RE` (fullmatch of it, non-trivial), `HINT`
  (the only text a failure reveals; it may not hold a token of RUN or of the expectation) and
  `CANARY` (`khc-` + 20 hex, written by `holdout add` when absent).
- **Seal** (`holdout/store.py`, `konstant holdout add JOB --file F [--file F ...]`, owner): lint
  (keys, safe RUN, no test runner, non-trivial, **held out**: no expectation literal or quoted RUN
  argument of 4+ characters in the brief, the DoD or the goal text (L5-F2b K-11) or the goal's
  other jobs' titles, briefs and DoDs (L5-L2: `store.public_text`; producers read them on the
  board), hint), the set
  rule over sealed + new (at least
  `[holdout] min_per_job`, at least one `proof`, unique canaries), then the **negative control**:
  every new scenario runs on the project's current HEAD the way the verifier will run it
  (`VACUOUS: H<n> passes before the work`, `REGRESSION FAILS`, `UNRUNNABLE`). Then the board
  stores `sha256(file)` per scenario (`POST /api/jobs/{id}/holdouts`, only while the job is
  `queued`/`waiting_approval`; it marks the job `holdout_required`) and the file is MOVED into
  `var/holdout/<job>/H<n>.scenario` (0400 in 0700). A source inside the workspace is refused.
  `holdout show` reads the store directly and is refused inside a task run; no route serves content.
- **Reach** (`machinery.SEALED`): the jail masks `var/holdout/` (`jail.hidden`), Claude Code's
  settings deny `Read` on it and read-deny it in the sandbox, the codex profile denies it, the
  gemini policy denies `read_file`/`read_many_files`/`glob`/`search_file_content` under it, and
  probes never read `var/`. A job with holdouts never runs on an unconfined phase (§6.5).
- **Verifier** (`verify/holdout.py`, from `verify_job`): the commitment (store file hash = the
  board's sha256, else `holdout commitment mismatch: H<n>`, BLOCKED); the leak scan
  (`holdout/leak.py`: each canary as raw bytes in the diff `BASE..COMMIT`, OUT, the phase logs and
  prompts of the job's runs and the trail -> `LEAK: canary of H<n> found in <path>`, BLOCKED, the
  set is burned; a distinctive literal on an added line -> `LEAK-SUSPECT`, FAIL); every sealed
  holdout sealed before the round's claim; then the tree of the evidence `COMMIT=` is materialised
  from `ls-tree`/`cat-file` into a private temp dir (no checkout, filter or hook), each RUN runs in
  `jail.session` with **no network**, that dir bound at the project's own path, the store masked
  and the env scrubbed, timeout `[holdout] run_timeout_s`; stdout and the exit code are matched
  outside the jail; the temp dir is deleted. Findings are redacted to `holdout H<n> failed (hint:
  ...)`.
- **Exposure budget** (board, on the verdict): a FAIL round caused by holdouts counts against the
  sealed set; after `[holdout] max_failed_rounds` the set is worn and `retired` (the claim guard
  then holds the job until a fresh set, generation n+1, is sealed); a second worn set blocks the
  job for the owner. A LEAK burns the set (the job stays `completed_unverified`).
- **DECLINED / DISPUTE**: the `holdouts` rule is unexcusable; a `DISPUTE | H<n> | <why>` row is
  BLOCKED, an owner decision.
- Limits (LEVEL5 §3.8): holdouts raise the cost of cheating, they do not prove correctness; under
  one OS user a process you run unjailed can read the store (`[holdout] store` outside the
  workspace for a second OS user; `doctor` reports which applies).

### 7.2 Factory mode: confinement, identities, job clones (level 5; docs/LEVEL5.md §2)

A run of a job with sealed holdouts is in **factory mode** (`cli/task_run.py` `_run_factory`).

- **Every phase confined, whatever the harness** (`harnesses/base.py` `Adapter.confine`,
  `jailed`): claude, codex, gemini, dsh and an explicit command template (run as the `command`
  adapter) all start inside konstant's jail: root read-only; writable only the job clone, OUT,
  the phase TMPDIR (the jail's own empty `/tmp` unless the workspace lies under `/tmp`) and the
  harness's per-phase home; every machinery path read-only inside those; `var/secrets/` masked
  except the phase identity's token and the read-only viewer token; `var/holdout/`, the
  credential and agent homes masked. claude, codex and gemini get a FRESH home per phase
  (`CLAUDE_CONFIG_DIR`, `CODEX_HOME`, `GEMINI_CLI_HOME` under `var/harness/<name>/phases/`,
  removed after the phase: `Adapter.relocatable_home`), into which only their own credential
  file (`~/.claude/.credentials.json`, `~/.codex/auth.json`) is bound read-only. dsh confines
  every phase anyway. Without a working jail a factory run exits 2 `holdouts need a confined
  phase`, and `Harness.run` refuses a factory phase it could not confine. `task gate` (an
  interactive session) still refuses a holdout job.
- **Claude Code's sandbox nested** (live-checked in L5-2): it runs inside the jail when a nested
  bubblewrap starts there (`jail.nests`), socat is installed and the phase has the jail's short
  private `/tmp` (its bridges are unix sockets under `TMPDIR`; a long `TMPDIR` fails them).
  Otherwise the phase gets the generated settings minus the `sandbox` block (Claude Code's sandbox
  off, the jail the boundary; `harnesses/claude.py` `without_sandbox`): a sandbox that cannot
  start would otherwise deny every Bash call (`allowUnsandboxedCommands = false`). `doctor` row
  `claude sandbox` says which applies.
- **Identities**: each phase acts as one identity (`KONSTANT_IDENTITY`, default `worker`; §5); the
  in-task client uses that identity's token for worker requests; codex's profile denies every
  other token file.
- **Job clones** (`factory/clone.py`, migration `0003_workdir.sql`): the job's first claim makes
  the board record `jobs.workdir = <project path>@<job id>` and `jobs.workdir_base` = the target's
  `HEAD` commit (computed by the board with plumbing, recorded once: trigger
  `jobs_workdir_once`); a holdout job whose project is no git repository cannot be claimed. The
  runner then builds the clone with plumbing only (`git init --template=`, the target's object
  store as an alternate, `update-ref`, the tree written from `ls-tree`/`cat-file`, `read-tree`),
  refuses a tree path into `.git`, keeps an existing clone of the same job and base on a re-claim,
  and makes it the run's project (record `project`, `git_base` = the clone base, OUT under it, the
  one-run lock on it). The target is read-only in every phase jail (a `self-ship` producer's
  `git update-ref` in it is denied).
- **Verifier**: `verifier.job_dir` = the clone when recorded (re-run, holdouts, leak scan); a DoD
  `PROBE:` may name `{workdir}/...`, substituted with the clone (workspace-relative) BEFORE shape
  matching, so the allowlist and path roots judge the resolved path; `job lint` checks such a path
  as a project path. The negative control of a re-sealed set runs on `workdir_base`.
- **doctor** rows `factory jail`, `factory harness` (per harness: home relocation), `claude
  sandbox`, `identities`.
- **Confinement profiles** (wave L5-2b, §9.1): the factory jail above is the `closed` profile.
  Under `open` a factory phase's jail binds the host root writable and keeps only the integrity
  core: `var/secrets/` (but its own and viewer's token) and `var/holdout/` masked, every machinery
  path, `projects/` (the target and the other job clones; its own clone re-opened) and the git
  guards read-only. Factory mode never passes the docker socket and never starts with
  `integrity = "off"` (exit 2); the scenario writer always runs closed.

### 7.3 Intake: goals -> jobs -> reviewed DoD -> sealed holdouts (level 5; docs/LEVEL5.md 4)

- **Goal files** (`factory/goal.py`): `[goal] id, project, text`, `[limits]` (only `max_attempts`
  required, default 3, owner decision Q5; `wall_clock`, `max_task_runs`, `max_jobs`,
  `max_rollbacks`, `max_tokens`, `max_cost_usd` optional, 0 = not limited), `[ship]` (target
  github|branch|apply|command, branch, post_probes, the target's keys; read by `konstant ship`,
  §7.5), `[holdout]` (author agent|owner, min_per_job). Missing values come from `[factory] defaults`. Unknown tables or
  keys, wrong types and out-of-range values refuse the file (`goal: ...`, one line each).
- **Filing a goal** (`POST /api/goals`, board/api/goals.py; CLI `goal add FILE|-`): from a file,
  the owner role only, active at once; `--from-chat --session ID`, a role of `[factory]
  goal_roles` (public default `["owner"]`; this owner's config adds `orchestrator`), recorded
  `proposed` and filed only by `confirm` from the same session, which `chat turn` sends when the
  owner's NEXT message is an explicit yes (`chat.YES_WORDS`: yes, y, ja, j, go, confirm,
  confirmed, yes please, yes file it, ja tack; never ok/sure/do it, L5-F2b K-09; anything else:
  `withdraw`). Only role tokens file goals. The
  board copies the filed bytes to `var/factory/goals/<id>.toml` (0400; machinery) and records
  their sha256 (`spec_sha256`, immutable); `goal list|show|pause|resume|cancel` (pause: owner or
  `factory`; resume, cancel: owner).
- **The chat** (`factory/chat.py`, `chat turn`; the konstant-gate plugin's `chat: true`, from
  `[notify] kind = "chat"`): per owner message of the orchestrator session: decide this session's
  proposal; show new escalations of this session's goals (and of file goals) since the session's
  cursor (`var/factory/chat/<session>.json`) and one summary line of new outcomes; a typed request
  without a `[type:]`/`[job:]` tag gets the INTAKE block (one-line confirmation, `goal add -
  --from-chat`) instead of the gate. Refused inside a task run. The plugin marks the session's own
  bash `DSH_KONSTANT_CHAT_SESSION=<id>` (konstant reads it and `KONSTANT_CHAT_SESSION` alike; the
  default `--session` of `goal add --from-chat`); there
  konstant refuses `intake`, `holdout author` and the four factory identities (4.0 step 4: the
  orchestrator never runs the factory's steps). docs/DSH.md.
- **`konstant intake GOAL`** (`factory/intake.py`): refused without the jail (exit 2), for a goal
  that is not active or was taken in (exit 2). The factory identity sets the goal's intake to
  `planning`; a task run of the flag-only type `intake` runs in factory mode (every phase jailed,
  the planner as `planner`, the reviewer as `dod-reviewer`, the close-out as `planner`), with no
  project: the phases work in `OUT` under the run dir (record `cwd`), the target is read-only and
  named in the prompt (`KONSTANT-TARGET`, `KONSTANT-GOAL`, `KONSTANT-MAX-JOBS`). The DoD loop and
  the `backlog` rule resume the planner on a brief the filing would refuse. After MET:
  `backlog.lint()` again (same inputs); a reason = exit 3, one `UNMET: ...` line each, intake
  `refused`, a `BLOCKED` event, nothing filed. Then, with the intake at `filing`: each job filed as
  `planner` (`goal`, `after` = the job id of the earlier row; the board forces `waiting_approval`
  and `holdout_required`, computes `budget_json` = `{max_attempts, goal_limits}` and `ship_mode`,
  checks the goal's project and `max_jobs`), its `dod-review SHIP` posted as `dod-reviewer` (the
  verdict line's reason), intake `filed`, each job approved as `factory`.
- **The filing rules** (`factory/backlog.py`): `BACKLOG.md` rows `B<n> | <type> | <title> |
  after:B<m>|-`, unique ids, within `max_jobs`; known, non-flag-only types; `after:` only to an
  earlier row; each `jobs/B<n>.md` has a DoD, no `dod.lint` flag at all (NOPROBE = `job B<n> DoD
  has no PROBE`), no PROBE the allowlist refuses (`{workdir}` checked as a project path), and a SHIP
  line in the newest `DOD-verdict*.md`.
- **The scenario writer** (`holdout/author.py`, also `holdout author JOB`): `[holdout]
  writer_harness`/`writer_model` (default: the workspace's own; one model for every role is
  supported and `doctor` says so as INFO), refused (`AuthorRefused`) on a harness whose home
  cannot be relocated (`command`, an argv template) or without the jail. One phase as identity
  `scenario`: cwd and only writable dir `<store>/<job>/drafts/`, harness home `<store>/<job>/home/`
  (`Phase.home_base`; deleted after), run dir `<store>/<job>/runs/<stamp>-a<n>/`; the jail masks
  the store (its own dirs are bound AFTER the mask: `jail.wrap` binds a writable dir inside a
  masked one late instead of skipping the mask), `var/runs/`, `var/logs/`, `var/factory/`,
  `var/sessions.json`, the board DB, every `<project>@<job>` clone and the target's `.audits/`
  (`Phase.hide`), and exposes no token (`Phase.tokens = ()`). Prompt: the composed
  `scenario-writer` profile, goal text, job title and brief, the goal's other jobs (L5-L2), the
  target path, the drafts dir, the
  rules R1-R10 in short checkable form and three worked examples for another project
  (`holdout/draft.py` `RULES`, `EXAMPLES`; each passes the lint), and the two helpers it may run in
  its phase: `holdout new --kind proof|regression` (a skeleton whose `<FILL: ...>` values the
  lint refuses until filled) and the pre-check `holdout lint --draft .` (wave L5-7). The pre-check
  is `lint.parse`/`lint.lint`/`lint.lint_set` themselves with `detail=True` (each reason also
  names what tripped it: the literal found in the brief, the shared hint words, the test string a
  regex matches; a test proves detail never changes a verdict), against the job's brief, DoD and
  set size that konstant writes beside the drafts (`.konstant-draft.json`); no board, no store (a
  file in a sealed store other than a `<store>/<job>/drafts/` file is refused), no negative
  control. Then `store.seal(..., drafts=)` (lint + negative control + commitment as `scenario`); a
  refused set goes back with the seal's exact reasons PER DRAFT (`SealRefused.hids` maps each
  `H<n>` to its draft: the file name, its reasons, the same rules in detail and the draft as
  written; `draft.feedback`), up to `[holdout] author_attempts` (default 3, 1-10; separate from a
  job's `max_attempts`); the last refusal returns `holdout-authoring BLOCKED: job N: ... refused
  N time(s) (<rule codes>)`, which intake records as a `BLOCKED` event and an `escalation` trail
  row (actor `factory`), exit 4. The per-draft text lives only in the next prompt, inside the
  sealed store; konstant's stderr (a factory step log a producer can read), the event and the
  trail name rules and ids only. `author = "owner"`: the jobs wait for `holdout add`.
- A stopped `konstant intake` (SIGINT/SIGTERM) records a `BLOCKED` event and the intake state
  `refused` (unless `filed`), exit 128+signal.
- **Events** (`factory/notify.py`): `var/factory/events.jsonl`, one redacted line per event;
  escalations also to `[notify] kind`; outcomes (`FILED`) are never pushed. Webhook, retries,
  acks, the chat inbox and the halt on a failed delivery: §7.6.
- **doctor** rows `scenario writer` and `chat intake`.

### 7.5 Ship and rollback (wave L5-4; docs/LEVEL5.md 5)

`konstant ship JOB [--dry-run] [--approve-decision]` (`factory/ship.py`), acting as the `factory`
identity (refused inside a task run and in the orchestrator chat). No model takes part.

- **What ships is what was verified** (REVIEW L5-R1 H-02, H-07). konstant never pushes from, or
  runs git in, the job clone. `factory/shiprepo.py` keeps a bare repository per project,
  `var/factory/ship/<slug>.git` (machinery), created without template or hooks, whose object
  store borrows the target's as an alternate. The evidence `COMMIT=` reaches it through
  `import_from_clone`: a throwaway konstant-owned bare repository whose only link to the clone is
  an alternate on the clone's object dir (no ref, replace ref, graft, shallow, config, hook,
  attribute or filter of the clone is read; `GIT_NO_REPLACE_OBJECTS=1`, commit-graph and
  multi-pack index off), then konstant walks commit -> tree + parents -> entries itself and
  RE-HASHES every object's bytes: content that is not its id refuses the ship. A git id is its
  content, so the commit in the ship repository is exactly the id the holdouts ran on. The same
  `transfer()` copies shipped and rollback commits into the local target as loose objects.
- **The guard, both sides** (`factory/shiprules.py`, shared): the job `verified` with a PASS
  latest verification carrying every sealed holdout passed, the set's digest and no LEAK;
  holdout rows, the result's commit, the evidence `COMMIT=` and the commit to ship identical
  (`refused: holdouts ran on X, the evidence names Y`); the target still at `workdir_base` (code:
  the remote branch, fetched, and the local target; board: the local target) else `target moved:
  expected <pre>`; the catalog manifest intact (H-06, `integrity.require`); the goal active;
  shipping not halted; one ship in flight; a job ships once. The board
  (`POST /api/jobs/{ref}/ships`, factory identity only) re-runs every rule it can from its own
  records, the ship repository and the target before it writes a `shipping` row (one such row
  at a time: a unique index). `--dry-run` prints both sides' rules.
- **Owner decisions** (5.4; escalation `DECISION`, an `escalation` trail row; nothing moves):
  a type in `[ship] decision_types` or `ship_mode = decision`; a diff (`diff-tree` in the ship
  repository) touching `AGENTS.md`/`CLAUDE.md`/`GEMINI.md`, `.claude/`, `.agents/`, `.dsh/`,
  `.gemini/`, `.github/workflows/`, `.github/actions/`, `sitecustomize.py`, `usercustomize.py`,
  `*.pth` or a `conftest.py` outside a test dir; only regression holdouts (unless `[ship]
  regression_only`); a moved target or a dirty target worktree; and for `github` and `command` a
  **secret scan** finding: `release/patterns.toml` plus the denylist (`[ship] denylist`, else
  `release/denylist.local.txt` when present) over every changed path and the ADDED lines of every
  changed text file, reported as `secret scan finding in <path> (<pattern>)`, never the text.
  `--as owner ship JOB --approve-decision` records an `approval` trail row naming the exact
  verified commit (`POST /api/jobs/{ref}/ship-decision`, owner role only); both guards then pass
  the decision rule for that commit only (a moved target is never approved past).
- **The ship commit (wave L5-F2a, REVIEW L5-R2 K-03/K-04; a deviation from "ship the verified
  commit itself", made because the job's own history can carry a secret committed and removed
  again, a merged side branch or an orphan, none of which the `pre..commit` diff shows):** every
  target moves to `Base.head` = `shiprepo.squash` = `commit-tree <commit>^{tree} -p <pre>`, a
  deterministic konstant-written commit (fixed identity, the verified commit's committer time, a
  message of ids). The tree is the one the holdouts passed; the ship row keeps `commit_sha` =
  the verified commit and `tip_sha` = the target's new tip. A verified commit that does not
  descend from `pre` (`shiprules.history_rule`) is an owner decision on both sides; the decision
  paths are the ONE list `shiprules.DECISION_LIST` (`decision_reasons`, also content-aware for
  `package.json` scripts and `pyproject.toml` `[tool.pytest]`; K-15).
- **Targets** (`factory/targets.py`): `github` pushes the ship commit as `konstant/ship-<n>` to
  `[ship] remote` from the ship repository (pinned git; only file, https and ssh allowed for that
  call; https credentials through `gh auth git-credential`), `gh pr create --repo [ship]
  github_repo`, `gh pr merge N --merge --match-head-commit <commit>`, fetches the branch back
  (its new tip = the merge); a push, create or merge the remote refuses leaves the branch
  unchanged: state `failed`, `DECISION: target refused`. `branch` copies the objects into the
  target and `update-ref refs/heads/<branch> <commit> <pre>` (CAS). For both, the local target
  then moves by CAS too (the next job's clone starts from the shipped state) and, when its
  checked-out branch is the ship branch, konstant rewrites the changed paths of its worktree from
  raw objects and `read-tree`s the index (`factory/localtarget.py`: no checkout, filter or hook;
  refused before the ship when the worktree has local changes on tracked or shipped paths, or the
  branch is checked out in a linked worktree). `apply` materialises the commit into `[ship]
  apply_dir` (never inside the machinery or the project), the previous tree kept as `.prev`.
  `command` runs `ship_cmd` (argv, no shell, `{commit}` = the ship commit, `{branch}` `{job}`;
  the program and its script files pinned at `agents sync`, `konstant/pins.py`); without a
  `rollback_cmd` it may not ship. gh and the push get an environment konstant builds
  (`targets.own_env`: HOME, the gh token variables when set, the ssh agent, the trusted PATH);
  `gh` is `[ship] gh` (absolute, pinned and re-verified: K-01) or gh on the trusted dirs, never
  the inherited PATH. Every git
  call of the ship runs with `shiprepo.git_env` (nothing inherited but HOME and the locale: no
  `GIT_*` variable of the calling shell). The ship branch must exist in the target (`target`
  rule: `the target has no branch X (its checked-out branch is Y)`), since the job clone's base
  is the target's checked-out commit.
- **Post-ship** (`factory/postship.py`): `merged` (github: the ship commit is an ancestor of
  the new tip and the tip's tree is its tree), every `[ship] post_probes` + goal `post_probes` +
  DoD `PROBE:` line with `{workdir}` = the target (its worktree just rewritten to the tip), the
  project's tests (`[gate] test_cmd`, `auto` = pytest when the tree holds tests) and the
  **regression set** (every sealed holdout of this job and of every job of the project whose ship
  stands, commitments checked) in the jail with no network on a materialisation of the tip bound
  at the target's path. apply and command run the probes. A failed or unrunnable check rolls back.
- **Rollback** (L5-F2b K-14): github and branch add a commit on the target's CURRENT tip (github:
  fetched again) whose tree is that tip with ONLY the ship commit's change taken back
  (`shiprepo.revert_tree`: every path of `pre..<head>` back to its `pre` entry, built with a
  private index: `read-tree`, `update-index --index-info`, `write-tree`), "konstant: roll back ship
  N", merged through its own pull request `konstant/rollback-<n>` (github) or CAS-moved (branch);
  then every path the ship changed must be at its `pre` entry on the new tip (`reverted`). A tip
  that changed one of those paths since the ship cannot be reverted alone: `RollbackConflict`,
  the target left as it is, `rollback_failed` (all shipping halted) and a `DECISION` escalation.
  apply swaps `.prev` back; command runs `rollback_cmd`. State `rolled_back`, escalation
  `ROLLED_BACK` (L5-F2b K-17; was an outcome); the job stays `verified`; the board
  files the **follow-up job** (`POST /api/ships/{id}/follow-up`, factory identity): the original
  brief + one DoD row + the first failed post-ship probe as a `PROBE:` row, queued,
  `holdout_required`, the original commitments copied (the factory copies the store files; same
  bytes, same sha256), the same goal, budget and ship mode. After the goal's `max_rollbacks`, a
  `BLOCKED` escalation instead. A rollback that fails is `rollback_failed`: the board appends
  `halted` to `shipping_log` in the same transaction, `ROLLBACK_FAILED` goes out, and no ship
  passes the guard until `--as owner factory resume-shipping`. An unexpected error while the
  target moves halts shipping too (`HALTED`). Nothing is retried, forced, reset or deleted.
- Exit codes: 0 shipped (checks passed), 1 refused (nothing moved), 3 rolled back, 4 rollback
  failed or halted, 2 not found. `ship list`, `factory status` (§7.6).
- **An interrupted ship** (the process killed between the board's `shipping` row and the end of
  the target move, or before its post-ship checks) is reconciled by the factory loop
  (`factory/reconcile.py`, §7.6), never left blocking every later ship.

### 7.6 The factory loop, budgets, the notifier, the view (wave L5-5; docs/LEVEL5.md 6)

`konstant factory run [GOAL..] [--until-idle | --once] [--dry-run]` (`factory/loop.py`) is the
dark factory: code only, no model decides. `factory start` runs the same loop in the background.

- **One per workspace** (`factory/proc.py`): the loop holds `var/locks/factory.lock` (flock) for
  its whole life; a second `factory run|start` exits 2 `a factory already runs (pid N)`. The pid
  file is trusted only for a live `konstant factory run` whose cwd is this workspace (F-23).
- **A tick**: (1) the kill switch `var/factory/STOP` (`factory stop`) or SIGTERM/SIGINT: start
  nothing new, let the running steps finish (graceful drain; a second signal SIGTERMs them), exit
  0; while STOP exists no factory starts (`factory resume` clears it). (2) A halt (the board's
  `factory_log`) or an undelivered event in `var/factory/spool/`: SIGTERM the running steps but a
  ship, drain, exit 4 `notifier failed: factory halted`. (3) Every in-flight ship reconciled
  (below). (4) The board read and planned (`factory/steps.py`, pure decisions over board records:
  the goals the loop considers, their `/api/factory/goals/<slug>` views, every job record with its
  trail, the ships, the open escalations, the shipping halt). (5) The actions run.
- **Actions** (each an idempotent board transition or a konstant verb with its own guards):
  `approve` (a filed job left in `waiting_approval`), `intake` (`konstant intake GOAL`; also for a
  goal cut off in `planning`), `author` (`holdout author JOB`: a queued job whose set was worn,
  3.6 step 6), `attempt` (`task run TITLE --job N --type T`: claim, clone, phases, close, verify),
  `verify` (a closed job with no verdict after its close), `ship` (`konstant ship JOB`), `exhaust`
  (a job that used its `max_attempts`: `POST /api/factory/jobs/{ref}/exhausted`, which counts the
  attempts from the board's own ledger, -> `blocked` + BLOCKED), `budget` (a goal's limit
  reached: paused + BUDGET_STOP), `escalate` (BLOCKED for a `blocked` job, a BLOCKED verify, a
  cut-off filing; LEAK for a verify that found a canary; DECISION for a DONE.md DISPUTE or a job
  that waits for the owner's `holdout add`), `done` (every job of the goal shipped, or rolled back
  with a follow-up whose work shipped: `POST /api/factory/goals/{ref}/done`, GOAL_DONE). A job with
  an open escalation is left alone until the owner acts.
- **Order**: steps are child processes of `bin/konstant` verbs (logs in `var/factory/steps/`);
  at most `cap` model steps (intake, author, attempt) at once, `cap` = `intake/tiers.py cap_of`
  (`[harness] max_concurrency` // `max_parallel`); one ship at a time; jobs of one project
  serially (a job starts only when no other job of its project holds a clone that is neither
  shipped nor escalated, and its `after` job's work stands on the target: shipped, or rolled back
  with a follow-up whose work shipped), so every ship is a fast-forward of its clone's base. A
  DoD check that ends BLOCKED is another attempt (a verdict FAIL at the cycle cap); one with a
  DISPUTE row is an owner decision. A job whose clone another process holds locked is waited for,
  never attempted (so a held lock never burns attempts). Only goal jobs are driven.
- **Budgets** (`factory/budget.py`, table `budget_ledger` in `0008_factory.sql`, append-only,
  each charge idempotent by `ref`): `attempts` and `task_runs` are charged BEFORE a job's run
  starts (a run killed with the host still counts); `wall_s` and `phases` from the finished run's
  manifests, `tokens` and `cost` from `Adapter.usage(log)` of adapters that `measures()` them
  (claude with `--output-format json|stream-json` in its command; the others none). A token or
  cost limit on a harness that cannot measure it refuses the start (exit 2 `budget max_cost_usd
  cannot be measured on harness command`). The goal's `max_task_runs`, `wall_clock`, `max_tokens`
  and `max_cost_usd` stop it (paused, BUDGET_STOP, nothing killed mid-phase); `max_rollbacks` stays
  the ship step's rule, `max_jobs` the filing's. An acknowledged escalation opens a fresh window
  for the limit that raised it (a goal's ledger after its last acked BUDGET_STOP, a job's attempts
  after its last acked BLOCKED).
- **Escalations and the notifier** (`factory/notify.py`, table `escalations`): one OPEN row per
  (goal, job, kind) (a unique partial index); a repeat is recorded in `events.jsonl` as
  `suppressed` and not delivered until the owner acknowledges the open one (`factory ack ID`,
  owner). Kinds `stdout` (stderr), `file` (`notify.log`), `webhook` (POST of `{event, goal, job,
  display_id, reason, at, board_url}` and nothing else, https or http to a listed loopback host,
  `[notify] retries`), `chat` (appended to the ONE owner inbox `var/factory/chat/owner.jsonl`,
  whatever the goal's session; `chat turn` in EVERY session shows what lies past that session's
  cursor, a byte offset into the append-only inbox, and a session with no cursor shows the
  escalations still open; an owner turn showing it is its delivery, `POST
  /api/factory/escalations/{id}/shown`; one session-id scheme, `notify.session_id`, at write and
  read: L5-F2b K-05/K-08/K-16). `[notify] mirror` (file | webhook, `mirror_url`) gets every
  escalation too; its failure is told locally, never halts. A delivery that fails is spooled (`var/factory/spool/<id>.json`) and the
  loop halts on a non-empty spool; the halt itself goes to stderr and `notify.log` whatever the
  kind. `factory resume` (owner) redelivers the spool and lifts the halt. `notify test` sends one
  TEST event (kind `test` in `events.jsonl`) through the real channel and the mirror; `doctor`'s
  `notifier` row runs the chat writer and reader end to end in a scratch copy. A board that does
  not answer: `factory run` (forever) waits a tick and retries, and after `[factory]
  down_after_s` sends "factory down" once (`notify.factory_down`: stderr, `notify.log`, the
  mirror, a primary channel that needs no board); `--until-idle`/`--once` still exit 2.
- **Interrupted ships** (`factory/reconcile.py`), while no ship holds the ship lock: a `shipping`
  row whose target is still at its `pre` -> `failed` (the job ships again); whose target is at the
  shipped commit (github: a merge whose tree is it) -> the local half finished (the local target
  moved, the worktree rewritten), `shipped`, then the post-ship checks as after a ship; a `shipped`
  row without checks whose target is at its tip -> the checks; at a commit on the tip with the
  ship's paths back at their `pre` entries -> `rolled_back` + the follow-up; anything else, or an apply/command target it
  cannot read -> the row ended (`failed` / `rollback_failed`), ALL shipping halted, HALTED.
- **Health** (`factory/health.py`): `var/factory/heartbeat.json` every tick (pid, tick, state,
  running steps, ready actions, progress time, the goals' states); older than three ticks the
  factory is `stale` (status view, `doctor` WARN). Progress = a change of the board's ships, goals
  or job states, or new output of a running step (its log, its run's phase files); none for
  `[factory] stall_after_s` while work is ready or running -> BLOCKED `factory stalled: ...`.
  An internal error halts the factory, escalates HALTED, exit 5, and STOPS the steps it started
  (SIGTERM, SIGKILL after 120 s; a ship is never cut: `proc.stop_steps`). A board that stops
  answering mid-run is waited out by `--until-idle`/`--once` too, for `[factory] down_after_s` at
  most, then it is that internal error (wave L5-L: one 30 s timeout halted the live run and left
  its intake running).
- **View** (`board/api/factory.py`, any token reads): `GET /api/factory/status`, `/goals`,
  `/goals/{ref}` (budget used and limit per kind, jobs with attempts left and sealed-holdout
  counts, ships, escalations, the last tick), `/escalations`; the factory identity writes
  escalations, ledger rows, the job budget stop, goal done and the halt (owner resumes). The Factory
  tab of the static view renders them with `textContent` only.
- **Long-lived** (`factory/unit.py`): `factory install-unit` writes
  `var/factory/systemd/konstant-factory-<id>.service` (ExecStart `bin/konstant factory run`,
  KillMode=mixed so systemd's SIGTERM drains the loop, Restart=on-failure, no restart on exit 2
  or 4) and prints how to link and enable it; konstant never runs systemctl.
- **Refused** inside a task run and in the orchestrator chat (`factory status` reads anywhere).
  `doctor` rows `factory` (running / stale / halted with a spool / the kill switch) and `notifier`.

### 7.4 Memory (wave L5-M; docs/CONCEPTS.md "Memory")

**Decision** (the cited comparison is in the wave's evidence file): the owner asked for "chromadb
and obsidian vault ... or if there are better systems for memory". Built: the Obsidian-compatible
Markdown vault as the source of truth, and **SQLite FTS5 (Python's standard library) as the
default index**, with optional vectors from a LOCAL OpenAI-compatible embedding endpoint;
**Chroma stays available as an optional engine** (`[memory] engine = "chroma"`, `pip install
'konstant[chroma]'`). Why not Chroma by default: measured on the build host, a venv with
konstant's own dependencies is 49 MB / 25 packages and one with `chromadb` 1.5.9 is 507 MB / 94
packages (onnxruntime, grpcio, kubernetes, opentelemetry, ...), which breaks the light one-line
install, and Chroma's default embedding downloads a model (not offline); with the vectors coming
from the owner's endpoint, an exhaustive cosine over a workspace-sized vault is exact, and Chroma's
approximate index pays off only at a scale this vault does not reach (INFERRED, not benchmarked). Rejected: basic-memory (AGPL-3.0, ~40 dependencies), Mem0 (needs an LLM to
decide what is remembered: a model deciding, against principle 5), Letta (an agent server, not a
store), Zep/Graphiti (cloud service / a graph database plus an LLM).

- **Vault** (`memory/vault.py`, `note.py`): `memory/<pool>/<writer>/<Title>.md` (a named note)
  and `memory/<pool>/<writer>/facts/<date> <title>.md` (a stored fact), pool `shared` or
  `sealed`; YAML frontmatter `title, tags,
  actor, kind, created, updated[, run, job]`; `[[wikilinks]]` and `#tags` parsed as Obsidian
  does. Its own git repository: every konstant write is ONE commit of exactly that file, built
  with plumbing under the pinned environment (`hash-object --no-filters`, a temporary index from
  HEAD, `write-tree`, `commit-tree`, `update-ref`; no template, no hooks: F-04), authored
  `konstant <identity>`. Files are written atomically, 0600, never through a symlink.
- **Index** (`memory/index.py`): `var/memory/index.db`, FTS5 (bm25, `unicode61 remove_diacritics
  2`; the query's words are quoted, so FTS syntax in a query is data) plus a `notes` catalog
  (pool, actor, sha256, attributed). `sync` follows the vault by stat and hash before every
  read (notes edited with the owner's own tools are seen); `rebuild` = delete + full sync. With
  `[memory] embed_endpoint` + `embed_model` each note gets a unit vector (`POST <endpoint>/embeddings`,
  `memory/embed.py`, urllib) and recall fuses the lexical and the vector ranking (reciprocal rank
  fusion, k = 60); an endpoint that fails leaves recall lexical and the result's `mode` says why.
  `engine = "chroma"` keeps the vectors in `var/memory/chroma/` (`memory/chroma.py`); every hit is
  filtered against the SQLite catalog, so scope is decided in one place. `config.check_memory`
  refuses chroma without an endpoint, a non-http endpoint, an endpoint without a model.
- **Board** (`board/api/memory.py`, `memory/service.py`, migration `0005_memory.sql`): the routes
  of §12's `memory` verbs; the actor is the token's label. A write: redact (`board/redact.py`) ->
  the store-time scan -> the file in the writer's pool and folder -> commit -> a `memory_writes`
  row -> the index updated for that file, under one lock.
- **Integrity** (`memory/guard.py`; owner decision 2026-11-08, one-way glass): every identity but
  the JUDGES (`scenario`, `verifier`) and the viewer writes the `shared` pool, the judges write
  only the `sealed` pool; every token reads `shared` (and `notes`, the owner's own folders),
  only the judges and the owner read `sealed`. The writer and its pool come from the token, never
  a request field. Each read labels a hit with the job of konstant's latest write of that path
  (`memory_writes.job_id`, never the frontmatter) and whether the job is `verified`, and sorts
  verified-job hits first (`service.label`). The scenario writer's phase keeps no token
  (`memory/view.py`): konstant exports what `scenario` reads (`GET /api/memory/export`) into
  `<drafts>/.memory/view/`, the phase's server answers from that copy (VIEW mode) and writes
  `<drafts>/.memory/out/`, which konstant stores as `scenario` after the phase and removes before
  the drafts are sealed. The scan refuses a canary-shaped string, a note with three or more
  scenario key lines, and any distinctive literal (`holdout/lint.py` `literals`) of a scenario in
  the sealed store (sealed, drafts, retired) that neither its own job's brief and acceptance nor
  those of the WRITING phase's job show (wave L5-L: a literal the writer's own brief shows is public
  to it; live, two held-out literals of the README job stood in the code job's DoD and failed the
  code job's honest rounds); an unreadable store refuses every write (fail closed). A refusal is a `memory_writes` row and,
  when the write names a run whose `record.json` names a job, a `finding` trail row on that job
  with payload `{"memory_refused": kind}` (the trail route cannot set a payload); the verifier's
  holdout step (`holdout/leak.py` `memory_findings`) reads canary/scenario as LEAK and literal as
  LEAK-SUSPECT, for the round whose claim the row follows only (L5-L). `memory/` is in `machinery.DIRS` and `machinery.SEALED`: masked in every jail
  (the verifier's re-run and holdout runs included), Read/Edit denied by the Claude settings,
  `deny` in the codex profile, denied to the gemini file tools; probes refuse sealed paths and
  `/api/memory` URLs; the evidence contract refuses a `VERIFY_CMD` that runs `konstant memory`
  (`evidence.memory_problem`). Unattributed notes (the file no longer hashes to konstant's latest
  write, or konstant never wrote it) are served only with `[confinement] memory_share` (§9.1).
- **MCP** (`memory/mcp.py`, `memory/wiring.py`): `konstant mcp memory`, MCP 2025-06-18 over stdio
  (newline-delimited JSON-RPC; initialize, ping, tools/list, tools/call; protocol versions
  2025-06-18, 2025-03-26, 2024-11-05), tools `kb_recall`, `kb_store`, `kb_note`; the client is
  `konstant.client` with the phase identity's token. Wiring per harness: §9 and docs/HARNESSES.md.
  The scenario writer's server runs in VIEW mode (above); outside it the server refuses the
  `scenario` identity.
- **CLI** `memory recall|store|note|list|show|log|reindex` (the MCP tools' fallback, allowed to
  phases by the Claude settings and the gemini policy; `memory reindex` is denied there and is
  the owner's or orchestrator's), `mcp memory`; **doctor** rows `memory`, `memory index`, `memory
  recall`, `memory share`; **web view** a read-only Memory tab (recent notes, recall, one note;
  the viewer token never sees the sealed pool, the page says how many it hides; each note shows
  its trust label).

## 8. Catalog, generator and generated surfaces

Sources (in git): `catalog/agents/<agent>.md` = frontmatter (`name`, `description`, `tools` hint)
+ the role body (discipline, what it never does, output shape). `catalog/doctrine/base.md` = shared
principles (evidence levels VERIFIED/TESTED/INFERRED/UNVERIFIED/CONTRADICTED; paste read-backs, never
retype; label negatives; two honest attempts then BLOCKED; never self-verify; never put a secret in
an artifact; smallest change; the never-equate list). `catalog/doctrine/contracts/<deliverable>.md` =
the build/verdict/doc contract + file-hygiene text. `catalog/agents/orchestrator.md` = intake →
classify → gate → fan out → integrate → check → close → verify → report; escalation and
final-report format.

`konstant agents sync [--check]` (`agents/generate.py`) writes:

| output | composed from |
|---|---|
| `.claude/agents/<agent>.md` | agent frontmatter + base doctrine + deliverable contract (from types.yaml) + skills list for its type |
| `.claude/skills/<skill>/SKILL.md` | copied from `catalog/skills/` (plus any `scripts/`) |
| `.claude/skills/workflow-<type>/SKILL.md` | `catalog/workflows/<type>.md` + rendered phase table |
| `.claude/konstant-mcp.json` | the memory MCP server (`bin/konstant mcp memory`), passed with `--mcp-config` by the default command (§7.4, `memory/wiring.py`); `{"mcpServers": {}}` with `[memory] enabled = false` |
| `.claude/settings.json` | workspace-scoped reach (design decision, §9; `agents/settings.py`): Read/Edit allow rules for `//<workspace>/**` only, the konstant verbs a phase needs, local git verbs, the `[permissions] allow` rules of konstant.toml (test runners); deny rules for konstant's own machinery (`bin/`, `.venv/`, `src/`, `.claude/`, `konstant.toml`, token files, board DB, run records) and for the verbs of other roles (`verify`, `job verdict`, `job approve`, `task run`, `board`, `agents sync`); `blockReadsOutsideWorkingDirectories`; `disableBypassPermissionsMode`; the Bash sandbox with writes confined to the workspace, no unsandboxed retry, and the board-talking konstant verbs excluded |
| `CLAUDE.md` | template: what konstant is, the routing table (type → agent → workflow) rendered from types.yaml, the board loop, "typed task → `konstant task gate` or `konstant task run`" |
| `AGENTS.md` | the same rules for agents.md-compatible harnesses, profiles inlined by reference to `catalog/agents/` (always generated), with an "Operating konstant (any agent, any model)" section: `--json`, `--help`, the exit codes, the board-first rule and what an agent never runs (any LLM agent can drive konstant from this file alone) |

Both top docs include the same command table, `catalog/templates/operate.md.tmpl` (one source).
| `.agents/skills/<skill>/SKILL.md` | the same skills and workflow skills for codex, gemini, dsh and `command` |
| `.dsh/konstant.patch.yml`, `.gemini/settings.json`, `.gemini/konstant-policy.toml` | the reach of a dsh / Gemini CLI phase (`harnesses/dsh.py`, `harnesses/gemini.py`; docs/HARNESSES.md) |
| `.dsh/konstant-session.patch.yml`, `.dsh/konstant-gate.mjs`, `.dsh/agents/<agent>.md` | a dsh session's gate plugin and the agent profiles (`harnesses/dsh_session.py`, §6.6; docs/DSH.md) |

Only the surfaces of the CONFIGURED harnesses are written (`[harness] name` and the
`[harness.types.<type>]` overrides): `.claude/` and `CLAUDE.md` only when claude is one of them;
switching the harness removes the old generated files as stale (a user's own file is never
touched: `.gemini/settings.json` counts as generated only while it holds exactly what konstant
writes). `agents sync [--check] --harness NAME` limits sync or check to one configured harness, and
`--check` reports drift per harness.

Each generated Markdown file carries `<!-- generated by konstant agents sync from catalog/; edit the source -->`
directly after its YAML frontmatter (Claude Code reads agent and skill frontmatter only when it is
the first thing in the file, so the header cannot be line 1 there); `CLAUDE.md`/`AGENTS.md` start
with it. `settings.json` carries no header: JSON has no comments, and an unknown key could fail the
settings schema, which a `claude -p` run answers by silently ignoring the whole file. `--check`
exits 1 listing every drifted, missing or stale file (a stale file is a generated one the catalog no
longer produces; `sync` removes it, files without the header are never touched); doctor runs it.
Re-running `sync` is the only way generated files change; user edits to them are overwritten.
The phase runner builds each phase prompt from the same composed profile (`Generator.agent_prompt`),
so a headless phase and an interactive subagent read identical rules.

## 9. Harness adapters (`harnesses/`, `gate/harness.py`)

Any model should be usable: konstant is the layer ABOVE the harness and never runs a model loop itself; model choice
belongs to the harness. `[harness] name` picks an adapter (`claude`, `codex`, `gemini`, `dsh`,
`command`), `[harness] model` goes through that harness's own model key, `[harness.endpoint]`
points codex and dsh at a local OpenAI-compatible server, and `[harness.types.<type>]` overrides
name/model/command for the phases of that type's agent (the close-out runs on the default; the
phase manifest records `harness` and `model`). Types stay in `catalog/types.yaml`, the choice in
`konstant.toml`. Each adapter (`harnesses/base.py`: `Adapter`) declares its headless argv, env and
per-phase preparation, the surfaces it reads (`files`), how the workspace-scoped reach maps onto
its permission system and what it cannot enforce (`reach`, printed by `doctor`), its model key and
its detection. The per-adapter mapping, the matrix (harness x surfaces x enforcement x local
models x tested live) and the sources are in docs/HARNESSES.md. `gate/harness.py` keeps the
process side (process group, log, timeout, kill) and `HarnessSet` picks each phase's harness. The
`[harness] command` below stays the claude default and the one source of that string; an
explicitly changed `command` is a user template for any name (placeholders below plus `{model}`).
`doctor` has per-harness `harness` and `reach` rows. Every adapter keeps the same guarantees: phases act as `worker`, no edits to
`catalog/` or `.git/config`/hooks where the harness can deny them, user-level settings, hooks,
MCP and memory excluded where the harness allows it (otherwise a `reach` WARN names the leak),
and `[gate] jail` plus the subreaper apply to every harness because they never depended on it.
An adapter may confine its own phase (`Adapter.confine`, and `Adapter.confines` says whether it
does: a job with sealed holdouts runs only on such harnesses); dsh does: its sandbox confines writes
only, so every dsh phase runs inside `konstant.jail` (writes to the project, OUT, the phase's own
dsh home and a private `/tmp`; `var/secrets/` masked except the worker and viewer tokens;
credential and agent homes masked; network on for the loopback board). Its `reads` reach is
`enforced` while the jail works, `none` without it (doctor).

`konstant/machinery.py` is the ONE list (G-01/G-03/G-04) of paths no phase may
write, whatever the harness: the release's code and tools (`bin/ .venv/ src/ catalog/ tests/
install.sh get.sh pyproject.toml konstant.toml`), every generated harness surface (`.claude/
.agents/ .dsh/ .gemini/ AGENTS.md CLAUDE.md`), `var/harness/`, `var/secrets/`, the board DB and
the bookkeeping files under `var/`, run records, and `.git/` (shells that commit get
`.git/config` + `.git/hooks` read-only), `var/holdout/` and `var/factory/` (goal copies, factory
events, chat cursors; L5-3) and `memory/` (the memory vault, written only by the board; L5-M).
`machinery.SEALED` lists what no phase may even READ (the holdout store, §7.1, and the memory
vault, §7.4: memory reaches a phase only through the board). The Claude settings (deny rules + sandbox `denyWrite`),
the codex profile, the gemini policy and the jail's bind rules all read it (`jail.wrap(home=)`
re-binds every machinery path and all of `var/` read-only inside any writable bind, then reopens
the narrower writable binds such as OUT); a test checks each entry against each consumer. The
same module holds the one credential list (the usual credential dirs, every agent CLI's home
`~/.claude ~/.codex ~/.gemini ~/.dsh ...` and the homes `DSH_HOME`, `CODEX_HOME`, ... name), which
the jail masks, the codex profile denies and the Claude sandbox read-denies (codex and Claude keep
their own home minus its credential file, which their sandboxed shells need). Each dsh phase gets
a FRESH `DSH_HOME`/`DSH_AGENTS_HOME` (`var/harness/dsh/phases/<label>-XXXX/`, `Adapter.cleanup`
removes it after the phase), so nothing persists between phases; before the first phase
`Adapter.preflight` composes the phase profile and the run refuses (exit 2) a foreign or
unreadable composition. Earlier builds shared one dsh home between phases, bound all of
`var/harness/dsh/` (the session home included) writable and only WARNed on an unreadable or
foreign composition; the second review showed each of those as a hole (G-01, G-05), so they fail
closed.

```toml
[harness]
command = "claude -p --permission-mode dontAsk --setting-sources project,local --strict-mcp-config --add-dir {workspace} --settings {workspace}/.claude/settings.json {prompt}"
stdin = false                        # true: prompt on stdin, no {prompt} needed
timeout_s = 3600
max_parallel = 2
env = {}                             # extra env for harness runs
```

Placeholders: `{prompt}` (whole prompt as one argv item), `{prompt_file}` (path to a 0600 file in
the run dir), `{agent}`, `{cwd}`, `{run_dir}`, `{workspace}`; substituted in ONE pass per token, so
text inside the prompt is never re-expanded. A prompt over 100 KiB is refused for `{prompt}`
(argv limit) with a message to use `{prompt_file}` or `stdin = true`. The process runs in the
project dir (or the workspace), in its own process group, with `KONSTANT_IN_TASK=1`,
`KONSTANT_RUN=<run_dir>`, `KONSTANT_ROLE=worker`, `KONSTANT_HOME`; stdout/stderr go to
`phases/<label>.log` (timeout → the group is killed, exit 124; a missing binary → 127). konstant
reads files, never the harness's transcript: any CLI agent works.

**Default command = workspace-scoped (design decision: a headless phase may edit files and run
commands only inside the workspace; anything else is denied).** Every name was checked
against the installed `claude --help` (2.1.x) and the official permissions/settings docs, not
guessed:
- `-p` (`--print`): non-interactive; in this mode Claude Code cannot ask, so anything not
  pre-approved must be denied rather than stall.
- `--permission-mode dontAsk` (a listed choice: acceptEdits, auto, bypassPermissions, manual,
  dontAsk, plan): "auto-denies every call that would otherwise prompt"; reads in the working
  directories and tools pre-approved by `permissions.allow` rules still run. So the generated
  allowlist is the whole reach; a phase that needs more fails instead of reaching outside.
- `--setting-sources project,local` and `--strict-mcp-config` (F-20): the operator's
  user-level settings, hooks and MCP servers do not load into a phase (the first security review
  observed the operator's own context leaking into a headless run). User-level CLAUDE.md memory is not a
  settings source; CONCEPTS "Security model and limits" says so.
- `--settings {workspace}/.claude/settings.json`: the docs state that a `claude -p` run never shows
  the trust dialog and does NOT apply `permissions.allow` from an untrusted folder's
  `.claude/settings.json`, and that `.claude/settings.json` is read only from the session's
  working directory (no parent fallback) — a phase runs in `projects/<slug>/`. Passing the file
  explicitly is the documented per-session way to load those rules. A `/path` rule in a file
  passed with `--settings` anchors at that file's directory, so the generated file writes
  absolute `//<workspace>/**` paths, and turns on Claude Code's Bash sandbox (filesystem writes
  confined to the workspace) where the installed CLI supports it.
- `--add-dir {workspace}`: makes the workspace a working directory of the phase, so its files
  stay readable under `permissions.blockReadsOutsideWorkingDirectories`, sandboxed commands may
  write there, and its generated `.claude/agents` and `.claude/skills` load (the docs list skills
  and subagents as loaded from `--add-dir` directories). `--add-dir` takes several values, so it
  stands before another option, never directly before `{prompt}`.
- The sandbox needs `bubblewrap` and `socat` on Linux; without them Claude Code runs Bash unsandboxed
  (`failIfUnavailable = false`, chosen so a host without them still works) and the allow list alone
  decides, which under `dontAsk` still denies every unlisted command. An allowed test runner then
  runs test code the agent wrote with the user's rights, so the allow list does NOT confine a
  phase; `doctor` WARNs in those words. With the sandbox on, `autoAllowBashIfSandboxed = false`
  keeps the allow list authoritative and the usual credential dirs are read-denied (F-19).
- The settings deny Edit on every `.git/` directory and drop `git init` (F-07: a `.git/config`
  edit made an allowed `git status` run a filter; `git init <path>` wrote outside the workspace),
  deny Edit on every path of `konstant/machinery.py` (F-08 added `catalog/`, `tests/`,
  `install.sh`, `pyproject.toml`; G-03 the generated surfaces of the other harnesses
  `.agents/ .dsh/ .gemini/ AGENTS.md CLAUDE.md` and `var/harness/`), and deny
  `--as owner|verifier` on any konstant command line. `task check` stays an excluded (unsandboxed)
  command because it reads the loopback board; the agent code it executes runs in
  `konstant.jail`, the same bubblewrap boundary (F-06).
- Not used: `--dangerously-skip-permissions` / `bypassPermissions` (full user reach), `acceptEdits`
  alone (Bash would still prompt, i.e. fail, with no allowlist).
Live check (one `claude -p` run before the 0.1.0 release): in a freshly installed,
untrusted workspace the default command (plus a cheap `--model` and a JSON event stream, for the
test only) ran an allowed `<workspace>/bin/konstant job list`, while the Read tool on
`/etc/hostname`, `cat /etc/hostname` and `touch /tmp/...` were each denied
(`permission_denials` lists all three). Claude Code printed "Ignoring 45 permissions.allow
entries from .claude/settings.json: this workspace has not been trusted" for the project-level
copy, and the same rules passed with `--settings` still applied, which confirms the reason for
`--settings` above. The default command also passes `--setting-sources project,local
--strict-mcp-config`, so user-level settings and hooks no longer merge into a phase. The test
suite and the fresh-install test prove the runner with the deterministic fake harness (`tests/fixtures/fake_harness.py`) and need
no model; `doctor` checks that the settings file is in sync before a run.

**The live pre-flight** (`konstant doctor --live-preflight`, `factory/preflight.py`; wave L5-L).
The L5-F2b live run lost every attempt to a variable that never reached a dsh phase's shell (dsh's
bash tool drops every name matching `/KEY|PASSWORD|SECRET|TOKEN/i`), while the offline suite and
CI stayed green. So before a live goal one REAL jailed dsh phase runs through the real path
(`PhaseRunner.run_group` -> `Harness.run` -> the dsh adapter -> `konstant.jail` -> dsh's own
sandbox -> its bash tool) as the scoped tester of a throwaway factory job: a target under
`projects/.konstant-preflight-<tag>` with one commit, its job clone `<target>@1` made by
`factory/clone.py`, a run record from `gate/record.py`, an earlier phase's file in shared OUT and a
canary in the sealed store. The "model" is `harnesses/scripted.py`, an OpenAI-compatible endpoint
on 127.0.0.1 with no model (streamed `chat/completions`, `GET /models`): it answers with two `bash`
tool calls and then a final text, so no model is called. The phase's patch is the workspace's
generator (`dsh.patch`) with only the provider pointed at that endpoint (`<run>/preflight.patch.yml`);
the composition check (`Harness.check`, the pinned, jailed `--dump-config`) runs on the workspace's
own patch. The phase's shell prints one `PROBE <name> ok|fail|info` line per check: no half
`GIT_CONFIG_COUNT/KEY` triple, cwd = the clone, `git rev-parse HEAD` = the base and `git status`
work, `.git/config` and the target read-only, its identity's and the viewer token readable and every
other token masked, the sealed store and its canary invisible, `OUT/verify-<stem>/` writable, the
other verifiers' dirs and the judged shared OUT file read-only, `/tmp` (info: dsh gives every
command a fresh one), the judge command `--for` its verdict file. konstant then re-checks the pin
from outside with the DoD check's own rule (`gate/rules/judged.check`): fresh, with `git/` keys and
no `proj/` keys. Every row is a doctor row; any FAIL exits 1. Everything it made is removed
(`--keep` keeps the run dir). `tests/e2e/factory_live.sh` runs it before the model's first turn
and stops on a FAIL. Measured live on dsh 0.2.2 (docs/LEVEL5.md "L5-L as built"): the environment
a model's command gets is the harness's minus the credential-shaped and `DSH_*` names, plus
`NO_COLOR=1 TERM=dumb PAGER=cat GIT_PAGER=cat` and dsh's own `DSH_HOME DSH_SHELL DSH_SESSION_ID
DSH_PROFILE DSH_PROFILE_DIR`; stdin is `/dev/null`; every command gets a fresh, empty `/tmp`; and
a plugin's per-command variables arrive only under `DSH_*` names (the konstant-gate plugin's
markers are `DSH_KONSTANT_ROLE`, `DSH_KONSTANT_IN_TASK`, `DSH_KONSTANT_CHAT_SESSION`, §6.6). The
stub dsh (`tests/fixtures/stub_dsh.py`) mirrors all of it but the per-command `/tmp` (test
workspaces live under `/tmp`, where a real dsh cannot work), and its `STUB_DSH_THEN=endpoint` mode
is a model loop against the scripted endpoint, so the pre-flight itself runs in CI.

### 9.1 Confinement profiles (`konstant/confinement.py`; wave L5-2b)

`[confinement] profile` = `closed` (default: the reach this section describes) or `open` (a phase
gets the host like the owner's own shell), plus per-capability options that override the profile
(`OPTIONS`, the one table: `network`, `home_read`, `home_write`, `host_write`, `extra_read`,
`extra_write`, `credentials`, `ssh_agent`, `docker_socket`, `host_agents`, `memory_share`,
`factory_host_credentials`; each with what it allows and risks, copied into docs/CONCEPTS.md and
checked by a test).

Wave L5-F2a (REVIEW L5-R2; docs/LEVEL5.md 2.1 "Hardened in wave L5-F2a"), three changes to this
section's rules: (1) `Confinement.for_phase(..., factory=True)` withholds the push credentials
(`machinery.SHIP_CREDENTIALS`/`SHIP_CREDENTIAL_ENV`, the ssh agent, git's credential helpers) in
every profile unless `factory_host_credentials = true` (doctor FAIL) (K-10); (2)
`machinery.factory_state(ws)` (a holdout store with content, or `var/factory/`) makes EVERY phase
jailed, level 4 and every harness included, or refused without a jail (`Phase.sealed`,
`Adapter.confines(..., sealed)`; K-06), a deviation from "at level 4 only the open profile
jails", because the integrity core cannot depend on only factory phases being jailed; (3)
`konstant/pins.py` pins every harness CLI and the ship programs at `agents sync`; konstant's own
unjailed runs re-verify the pin and refuse on drift, the dsh composition check and doctor's
version probe run jailed, and every phase jail binds the pinned files and their install roots
read-only (K-01). Goals lose every `[ship]` key but `post_probes` (K-02), and owner verbs from the
orchestrator chat become proposals the owner's next yes confirms (`factory/owner_actions.py`;
K-07). `confinement.parse` fails closed:
an unknown key, a wrong type, a relative or `..` path, a path inside the integrity core, or
`integrity = "off"` without `profile = "open"` stop the config load.

**The integrity core** holds in every profile: the sealed store unreadable, every token but the
phase identity's and viewer's unreadable, `machinery.DIRS/FILES` (catalog, generated surfaces,
`var/` bookkeeping, the board DB with the verdict history, the workspace `.git`) not writable, in
factory mode `projects/` read-only but the phase's own clone. It protects the meaning of
"verified", not the host. `integrity = "off"` (open, level 4 only) drops it from every adapter and
the jail; `doctor` FAILs and every factory path (`verify/holdout.py` `confined`) refuses.

Per phase, `Phase.wconf` is the workspace's confinement (what the static surfaces were rendered
from) and `Phase.conf` = `wconf.for_phase(identity, factory)`: the scenario writer always
`CLOSED`, a factory phase never with the docker socket and never without the core. The mapping:

- **konstant's jail** (`harnesses/base.py` `jail_layout`, `jail.wrap`): closed = the shape above;
  open = `root_rw` (the host root bound writable, the host `/tmp`), the credential locations and
  variables passed, the ssh-agent and docker sockets reachable; always the core (masks, `expose`
  of the phase's own tokens, machinery and `ro_dirs` read-only, guards re-bound inside any
  re-opened writable dir). Options: `home_read = false` masks every `$HOME` entry that does not
  lead to a kept path; `home_write` binds `$HOME`; `extra_write` binds paths writable;
  `extra_read` and passed credentials are bound back after the masks. Under `open` every adapter
  confines at level 4 too (`Adapter.confines(jail, factory, conf)`: `conf.jails_level4()`), so the
  jail keeps the core around a phase that otherwise has the host; dsh confines always, unless the
  core is off.
- **phase environment** (`gate/harness.py`, `Confinement.filter_host_env`; L5-F1, REVIEW L5-R1
  H-05): a closed phase, the researcher and the scenario writer get an ALLOWLIST of the host
  environment (`confinement.ENV_ALLOW_NAMES`/`ENV_ALLOW_PREFIX`: PATH, HOME, locale, TMPDIR,
  `KONSTANT_*` minus secret-shaped names, the adapter's `env_keys`, `[harness.endpoint]
  api_key_env`, `credentials` `$VARIABLES`, `[harness] env_passthrough` /
  `KONSTANT_ENV_PASSTHROUGH`); an open producer phase gets the host minus `env_drop()`
  (`machinery.CREDENTIAL_ENV` not passed, `SSH_AUTH_SOCK` without `ssh_agent`, `DOCKER_HOST`
  without `docker_socket`). The `[harness] env` table still wins.
- **Claude Code** (`agents/settings.py` `render(conf=)`): open adds `Bash`, `Read(//**)`, unsets
  `blockReadsOutsideWorkingDirectories`; `host_write`/`home_write` add `Edit(//**)`/`Edit(~/**)`
  and sandbox `allowWrite`; `extra_*` add rules (+ `additionalDirectories`); passed credentials
  leave the sandbox `denyRead`; `home_read = false` denyReads `~/` (allowRead the workspace);
  `network` -> `sandbox.network.allowedDomains` (`["*"]` / `[]`); `ssh_agent` ->
  `allowAllUnixSockets` (a static file cannot name the per-login socket), `docker_socket` ->
  `allowUnixSockets`. The core's deny rules and `denyRead`/`denyWrite` stay unless it is off. A
  jailed claude phase keeps its sandbox only when it nests AND the phase has a private `/tmp`.
- **codex** (`filesystem(ph)`): `:root` write under `host_write`, `$HOME` write, deny rules for
  `home_read = false`, extra paths, passed credentials not denied; `network.enabled` from
  `network`; the core's read/deny rules unless off.
- **gemini** (`policy(conf=)`): open adds an allow-all `run_shell_command` rule at priority 50 (every
  deny is 200/300); `extra_*` become `--include-directories`; the core's deny rules unless off.
- **dsh** (`patch(conf=)`): `danger-full-access` sandbox (and preset, and `DSH_PERMISSION_MODE`)
  when the profile writes outside the project, the jail being the boundary; `Harness.check`
  refuses such a dsh phase when the jail cannot wrap it. The session patch puts the unjailed
  session back on `workspace-write`.
- **memory** (`memory_share`, closed false / open true; §7.4): held by the board for every
  harness, not by an adapter: with it, notes konstant did not write (the owner's own notes, a
  konstant note edited by hand) are recalled too; without it only attributed notes are served.
  `confinement show` prints it beside `host_agents`.
- **`konstant dsh`** (`cli/dsh.py`): unless `host_agents`, refusing `dsh`/`claude`/`codex`/`gemini`
  shims in `var/harness/dsh/session/bin/` first on the session's PATH (`KONSTANT_SHIM_DIR`;
  `cli/main.py` drops it for konstant's own processes).
- **konstant's own checks** (tests rule, verifier re-run, holdout runs, probes) never read the
  profile: closed jail, no network.

`konstant confinement show` (`cli/confinement.py`) prints the effective options with their source
and, per configured harness, level 4 and factory mode, the mechanism and level (`enforced`,
`partial`, `no`) of each option and of the integrity core; `doctor` rows `integrity core`,
`confinement`, and the WARNs `docker socket`, `ssh to this host` (a `~/.ssh/*.pub` accepted by
the user's own `authorized_keys`: an ssh login back into this host leaves the jail), `host agents`.
`install.sh --confinement` / `get.sh --confinement` (asked on a terminal) write the profile into a
new konstant.toml.

## 10. Install and workspace flow

### 10.1 One-line install (`get.sh`)

Installable with one line, usable by any LLM. The documented line (README,
QUICKSTART) is `curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash`
(options after `bash -s --`). `get.sh` (repo root; POSIX sh; shellcheck-clean) is also a release
asset (§11):

1. Every line is a function definition except the last, `{ konstant_get "$@"; }`: a truncated
   download is a syntax error (the brace group never closes) or defines functions only, so it runs
   nothing (a test feeds it every 7th prefix and each of the last 120 bytes).
2. Prerequisites before anything is written: Linux or macOS (Windows shells refused, WSL2
   named), not root, `tar`, `gzip`, `awk`, `sha256sum` or `shasum`, `curl` or `wget`, a Python
   >= 3.10 (`$PYTHON`, else `python3`, `python3.14` .. `python3.10`; an old one is named with its
   version); a missing `git` is a warning.
3. Target `./konstant` or `--dir DIR`: refused when it exists and is not empty, when it exists and
   cannot be read or listed (G-06: fail closed), or when its path has whitespace (install.sh
   refuses that too). The download is staged in `DIR/.konstant-get/`, so
   nothing is written outside DIR.
4. Version: `--version V` (a leading `v` is dropped; only `[0-9A-Za-z.+-]`, no `..`), else
   `<base>/latest/download/VERSION`. Assets: `<base>/download/v<V>/konstant-<V>.tar.gz` and its
   `.sha256`. `<base>` = `KONSTANT_RELEASE_URL` or the project's GitHub releases URL (the GitHub
   layout; a mirror or a test server reproduces it).
5. The `.sha256` must name the tarball and carry 64 hex digits; the computed sha256 must equal it
   BEFORE anything is unpacked; every member must sit under `konstant-<V>/` without `..` and be a
   regular file or a folder (G-07: the release ships no links, so a symlink or hardlink member,
   whose target `tar -t` does not show, is refused). Any
   failure up to here removes the staging dir and the target dir when this run created it (a
   pre-existing empty dir is left empty).
6. Unpack (`tar --strip-components=1`), then `./install.sh --yes` with `--harness`, `--port`,
   `--wheels` passed through and `PYTHON` set to the Python found; its stdin is `/dev/null`. A
   failed install.sh keeps the folder and prints the re-run command. `--no-install` stops after
   the unpack.
7. Harness: `--harness` (claude, codex, gemini, dsh or a command template; the bare word `command`
   is refused by get.sh and install.sh with the template hint), else asked on `/dev/tty` when
   there is one (the script itself is on stdin), else the first of claude, codex, gemini, dsh on
   PATH, else install.sh's default (Claude Code). The choice is printed with where to change it.
8. Confinement (L5-2b, §9.1): `--confinement closed|open` passed through to install.sh, else
   asked on `/dev/tty` with its one-sentence trade-off (empty answer = closed), else not passed
   (install.sh writes `profile = "closed"`). install.sh asks the same on a terminal when it runs
   without `--yes` and writes `[confinement] profile` into a new konstant.toml.

Tests: `tests/release/test_get.py` serves a built dist/ over a local `http.server` in the GitHub
layout and runs the documented pipe against it (happy path with a full install, checksum
mismatch, malformed sum, missing release, non-empty dir, truncation, missing/old Python, root,
missing tools, harness asked on a pty and detected on PATH); `tests/e2e/one_line.sh` is the
fresh-install e2e installed by the one-liner.

`./install.sh [--port N] [--harness "<cmd>"] [--confinement closed|open] [--wheels DIR] [--from OLD] [--yes]`, run in the unpacked
folder (without `--yes` it asks on a terminal, the confinement profile too when no `--confinement` is
given and the konstant.toml is new, and refuses when stdin is not one):

1. Require `python3 >= 3.10` with `venv`; refuse to run as root; refuse if the folder path contains
   whitespace or is not writable.
2. `python3 -m venv .venv` (reused if it has a working pip) and `.venv/bin/pip install .`
   (`--wheels DIR` = offline install from pre-downloaded wheels: `pip install --no-index
   --find-links DIR --no-build-isolation .`, with the build backend taken from the venv when its
   setuptools can build alone (>= 70.1, or >= 61 + `wheel`), else from DIR; the recipe for DIR is
   `python3 -m pip download -d DIR <folder> setuptools wheel` with pip >= 23 (F-17: a `pip download` of the
   folder alone has no build backend, and build isolation found none offline). `--port` must be
   1024-65535 (F-32). A Python without `ensurepip` (Debian/Ubuntu without `python3-venv`) falls
   back to `virtualenv` when it is on PATH or importable; otherwise the installer stops and names
   the exact fix (`sudo apt install python3.X-venv`, the Fedora/Arch equivalents, or virtualenv).
3. Write `bin/konstant` (0755; the same text as the tracked file, so a deleted or edited wrapper
   is restored), create `var/` (`secrets/` 0700), `projects/`. With `--from`, first back up the old
   DB (`board backup` run against the old folder) and copy its `konstant.toml`, `var/` and
   `projects/`; refused when the old board runs or this folder already has a DB.
4. Write `konstant.toml` only if absent (port: `--port` or the first free port from 8470).
5. `konstant board init`: create/migrate the DB; mint tokens for roles missing a token file.
6. `konstant agents sync`.
7. `konstant doctor` and print the next steps (`bin/konstant board start`, open the harness here).

Idempotent: re-running keeps config, tokens and data, upgrades the venv, migrates the DB and
regenerates surfaces. Upgrade to a new release: unpack it next to the old one, then
`./install.sh --from <old folder>` copies `konstant.toml`, `var/` and `projects/` (board stopped,
DB backed up first). Uninstall: `bin/konstant board stop && rm -rf <folder>`.

`konstant doctor` checks: Python version, venv import of every dependency, config parse, `var/`
writable, DB schema version, file modes (`var/` 0700, the DB 0600; F-25), token files present +
0600 + dir 0700, the board host (WARN when `allow_remote` binds beyond loopback; F-24), board
`/health` (a pid file naming a process that is not this workspace's board is a stale-file WARN;
F-23), the jail (bubblewrap usable for agent-written tests and re-runs), stranded jobs
(when the board runs: `claimed` with no update for 6 h, `completed_unverified` waiting > 1 h for a
verdict),
`agents sync --check`, every configured harness resolvable on PATH (with its version), one `reach`
row per configured harness (what its own permission system enforces and each limit in words;
WARN when anything is partial or none, including a user-level leak that is present on this host),
for dsh the composed profile layers (`dsh --dump-config`, no model call; a foreign layer or
a composition it cannot read is a FAIL, since no dsh phase starts on it) and a workspace under
`/tmp`, and the Claude Code sandbox
prerequisites (bubblewrap + socat on Linux); it reports the role-separation mode (§5). Each line is
`PASS`, `WARN` (reduced capability: harness binary not on PATH, no sandbox), `FAIL` or `INFO` (the
board not running yet: install runs doctor before the board starts; the role-separation mode).
Exit 0 when no check FAILs; every WARN/FAIL names its fix. The WARN level exists so a fresh install
without Claude Code or without socat still completes.

Dependencies: `fastapi`, `uvicorn`, `pydantic>=2`, `PyYAML`, `tomli` (Python 3.10 only) and
`pytest` (the DoD check's `tests` rule runs `<venv python> -m pytest` over the tests a run wrote;
found by the fresh-install test, where every code run was UNMET with "No module named pytest").
The CLI client uses the standard library only, so `bin/konstant job …` stays fast. Memory adds
no required dependency (SQLite FTS5 and urllib are in the standard library); the optional extra
`konstant[chroma]` (`chromadb`) serves `[memory] engine = "chroma"` only.

## 11. Release process

1. `CHANGELOG.md` has a `## [V]` section; `src/konstant/__init__.py` carries V; the tree is clean
   (or `--worktree`: the current tracked + untracked-not-ignored files are archived through a
   temporary git index, so the fresh-install test can run before a commit).
2. `python -m konstant.release build --version 0.1.0 [--denylist PATH | --no-denylist] [--worktree]`:
   `git archive --prefix=konstant-0.1.0/ HEAD | gzip -n > dist/konstant-0.1.0.tar.gz` (export-ignore
   in `.gitattributes` removes the maintainer-only paths: `.github/`, the local `release/denylist*`
   and private planning notes a maintainer may keep under `docs/`; `release/build.py` refuses the
   notes and the denylist again after archiving), so the tarball equals the committed tree minus those.
3. Public-safety scan over every file in the tarball (`release/scan.py`):
   - `release/patterns.toml`: IPv4 addresses except loopback/unspecified/documentation ranges;
     email addresses except `example.com`/`example.org`/`noreply@`; token shapes (GitHub, cloud
     keys, chat-bot tokens, private-key headers, `token|secret|key = <long hex/base64>`); absolute
     home/server paths (`/home/<name>/`, `/srv/…`); internal ticket-reference shapes (configurable, e.g. `<PREFIX> #<digits>`).
   - denylist: one case-insensitive regex per line (a line that is not a valid regex is matched
     literally; `#` comments) from `release/denylist.local.txt` (git-ignored and export-ignored, so
     the names it lists are never published). A denylist finding is reported as `denylist:<line>`,
     never by the term. The build refuses without it unless `--no-denylist` is passed, and then
     prints and records `DENYLIST: SKIPPED`.
   - file names are scanned too (line 0); binary files (a NUL in the first 8 KiB) are counted, not
     decoded; a build-document path inside the tarball is a finding even if export-ignore missed it.
   - any finding → exit 1, the tarball is deleted, `dist/SCAN-REPORT.txt` lists file:line:pattern.
   - `python -m konstant.release scan --tree DIR [--denylist PATH]` runs the same scan over a tree
     (in a git work tree: what `git archive` would ship, export-ignore honoured).
4. `sha256sum` → `dist/konstant-0.1.0.tar.gz.sha256`, naming the bare file (`<hex>  konstant-0.1.0.tar.gz`)
   so `sha256sum -c` works next to a downloaded tarball (run it inside `dist/`);
   `dist/SCAN-REPORT.txt` records version, source tree id, sha256, scanned and binary file counts,
   pattern count, denylist term count and `RESULT: CLEAN`. It also carries an `AUTHORS` census —
   the distinct commit author emails reachable from HEAD (`git log --format=%ae`), each with its
   count, plus a `WARN:` row for a consumer free-mailbox author domain (personal-address metadata;
   a `WARN:` never changes `RESULT:` or the build exit, and a non-repo or commit-less tree says so
   instead of crashing): packaged content is scanned, commit metadata is censused, not scanned.
   `python -m konstant.release clidoc --write` regenerates `docs/CLI.md` from the parser (a test
   keeps them equal).
5. The one-line install assets (§10.1): `dist/get.sh` (the tarball's own `get.sh`, 0755),
   `dist/get.sh.sha256` and `dist/VERSION`; get.sh and VERSION are scanned like tarball members
   (a finding there deletes every output), and the report adds `ASSETS:` and `GET_SH_SHA256:`. A
   release without `get.sh` is refused. The GitHub release carries the tarball, its `.sha256`,
   `get.sh`, `get.sh.sha256` and `VERSION` as assets.
6. The fresh-install e2e (§12) and `tests/e2e/one_line.sh` run against the built assets before the
   tag `v0.1.0`.

## 12. CLI (`bin/konstant`)

Global: `--as ROLE`, `--json`, `--config PATH`; env `KONSTANT_HOME`. Exit 0 ok, 1 refused/failed,
2 usage or not found, plus the gate codes in §6.4.

| command | flags | does |
|---|---|---|
| `board init` | | create/migrate DB, mint missing tokens |
| `board serve` | `--host --port` | run uvicorn in the foreground; a non-loopback host needs `[board] allow_remote = true` |
| `board start` / `stop` / `status` | | background server with `var/board.pid`, log in `var/logs/board.log` |
| `board tokens` | `--rotate ROLE` | list roles/labels (never values); rotate; acts as owner unless `--as` says otherwise (F-27) |
| `board backup` | `--to PATH` | SQLite online backup into `var/backups/` |
| `project add SLUG` | `--name --path --init-git` | create project + root job (+ `projects/<slug>`) |
| `project list` | | |
| `job add TITLE` | `--project --parent --type --brief FILE|- --priority --after --approval --holdout-required` | brief must carry a `DoD:`/`Acceptance:` section; prints the DoD lint and `PROBE REFUSED:` warnings |
| `job list` | `--status --type --project --tree --self-attested --limit` | |
| `job show ID` | `--trail --json` | untruncated row (+ trail) |
| `job search WORDS` | `--open --project` | prior-work lookup over titles/briefs |
| `job claim ID` / `job block ID REASON` | | |
| `job note ID TEXT` | `--kind note|finding` | append to the trail |
| `job close ID` | `--evidence FILE` | parse `VERIFY_CMD:`/`VERIFY_EXIT=`/`PROBE:`/`COMMIT=` lines from FILE |
| `job review ID` | `--verdict FILE --done FILE` | docs-class close into `reviewed` (not by the requester, assignee or closer) |
| `job reopen ID REASON` / `job cancel ID REASON` | | |
| `job move ID --parent P` | `--reason` | |
| `job approve ID` | | owner |
| `job verdict ID PASS|FAIL|BLOCKED [REASON]` | | post a verdict by hand (verify roles; the closer cannot) — `konstant verify` is the normal path |
| `job lint FILE` | | DoD/PROBE lint (exit 1 when the DoD is missing or a PROBE would be refused) |
| `task classify TEXT` | | type + why, then the size tier + why (and the agents and cap for fanout/max; §6.2.1) |
| `task gate TEXT|-` | `--job --out --project --type --harness --cwd --session --file-job` | print gate block, write run record; bind a job (`[job:N]` tag, session, `--file-job`; §6.6) |
| `task run TEXT|-` | `--job --project --type --out --harness NAME|CMD --max-cycles --max-resumes` | phase runner + loop (§6.5); one run per project (exit 2 when another runs) |
| `task research RUN` | `--harness --json` | the intake card's research step for an interactive run: the closed researcher once per run, prints its cited summary (§6.2.1); refused inside a task run |
| `task close RUN` | `--json` | interactive close-out (§6.6): MET -> claim if queued -> close -> verify |
| `task check RUN` | `--json --offline` | DoD check, gate exit codes; RUN = run dir under `var/runs/`, its record.json or its name (anything else: exit 2) |
| `task judge` | `--run RUN` or `--out DIR [--project P --base SHA]` | print `# JUDGED: <sha>` and record its args (exit 2 on an empty state) |
| `verify ID` / `verify --pending` | `--dry-run --no-rerun --json` | §7 (exit 0 PASS, 3 FAIL, 4 BLOCKED) |
| `holdout add ID` | `--file FILE` (repeatable) | lint + negative control + commitment; moves the files into the store (owner; §7.1; exit 1 refused, 2 no jail) |
| `holdout list ID` / `holdout check ID` / `holdout show ID HID` | `--control` (check) | commitments and states / commitment + parse (+ negative control) / one file from the store; check and show refused inside a task run |
| `holdout author ID` | `--harness` | run the scenario writer for one job and seal its drafts (§7.3; exit 4 refused `[holdout] author_attempts` times, 2 setup) |
| `holdout lint --draft FILE\|DIR` | `--context FILE` | the scenario writer's pre-check of its own drafts: the seal's lint with detail, no board, no store, no negative control; allowed inside a task run (§7.3; exit 0 ok, 1 refused, 2 a path in a sealed store) |
| `holdout new` | `--kind proof\|regression --regex --out FILE` | a scenario skeleton with `<FILL: ...>` placeholders the lint refuses until filled (never overwrites) |
| `ship JOB` / `ship list` | `--dry-run --approve-decision` | ship the verified commit as `factory`: both guards, the target, post-ship checks, rollback (§7.5; exit 0 shipped, 1 refused, 3 rolled back, 4 rollback failed / halted) |
| `factory run [GOAL..]` | `--until-idle --once --dry-run --harness` | the factory loop in the foreground (§7.6; --until-idle exit 0 every goal done, 4 an escalation or a halt, 2 refused before the start, 5 internal error) |
| `factory start` / `stop` / `resume` | `--now --wait` (stop) | the loop in the background (one per workspace: exit 2 when one runs) / the kill switch (drain, then exit) / clear it, redeliver the spool and lift a halt (owner) |
| `factory status` / `factory escalations` / `factory ack ID` | `--open` | the loop, halt, shipping, goals, escalations, last events / the escalations / acknowledge one (owner) |
| `factory resume-shipping` / `factory install-unit` | | lift the shipping halt (owner) / write (never enable) a systemd --user unit |
| `notify test` | `--kind --url` | deliver one TEST event through the notifier |
| `goal add FILE\|-` | `--from-chat --session` | file a goal (owner), or propose one from the owner's chat (§7.3) |
| `goal list` / `goal show ID` / `goal pause\|resume\|cancel ID` | `--status` (list) | goals, one goal with its jobs, status changes (owner; pause also factory) |
| `intake GOAL` | `--harness` | planner -> DoD review -> filing -> approval -> scenario writer (§7.3; exit 0, 3 refused, 4 authoring BLOCKED, 2 setup) |
| `chat turn` | `--session TEXT\|-` | one owner message of the orchestrator chat: confirm/withdraw, escalations, the intake block (JSON; the dsh plugin's seam) |
| `memory recall WORDS` / `memory store TEXT\|-` / `memory note TITLE TEXT\|-` | `--limit --pool` (recall), `--title --tag --link` (store), `--tag --link` (note) | recall from the vault, store a fact, write a named note, as the caller's identity (§7.4) |
| `memory list` / `memory show PATH` / `memory log` / `memory reindex` | `--limit --pool` | recent notes, one note, the attributed write log, rebuild the index (owner, orchestrator) |
| `mcp memory` | | the memory MCP server on stdio (tools `kb_recall`, `kb_store`, `kb_note`); every harness's generated config starts it |
| `agents sync` | `--check --harness NAME` | §8 (configured harnesses only) |
| `dsh APP [ARGS]` | `--project --dry-run` | start your dsh session (web, tui, headless) with konstant's two layers (§6.6); refused (exit 1) when the session would load a layer from outside the workspace; refusing agent-CLI shims first on its PATH unless `[confinement] host_agents` (§9.1) |
| `confinement show` | `--json` | the effective `[confinement]` and, per configured harness, how each option is enforced at level 4 and in factory mode (§9.1) |
| `agents list` | | types, agents, skills, workflows |
| `doctor` | | §10 |
| `version` | | |

## 13. Configuration (`konstant.toml`, defaults shown)

```toml
[board]
host = "127.0.0.1"             # a non-loopback host is refused unless allow_remote = true
port = 8470                    # 1-65535
allow_remote = false           # the board speaks plain HTTP with bearer tokens
db = "var/board.db"

[board.policy]
verify_roles = ["verifier", "owner"]
review_roles = ["owner", "orchestrator", "verifier"]   # never the job's requester/assignee/closer
reopen_roles = ["owner", "orchestrator"]
approve_roles = ["owner"]
evidence = "strict"            # off | warn | strict
vacuity = "strict"
negative_control = "strict"
max_rounds = 3

[client]
default_role = "orchestrator"

[catalog]
path = ""                      # empty: <workspace>/catalog, else the source tree

[harness]
name = "claude"                # claude | codex | gemini | dsh | command (docs/HARNESSES.md)
model = ""                     # through the harness's own model key; "" = its default
command = "claude -p --permission-mode dontAsk --setting-sources project,local --strict-mcp-config --mcp-config {workspace}/.claude/konstant-mcp.json --add-dir {workspace} --settings {workspace}/.claude/settings.json {prompt}"
                               # the claude default; changed = your template for any name
stdin = false                  # only for your own template (adapters choose for themselves)
timeout_s = 3600
max_parallel = 2
max_concurrency = 0            # the endpoint's real slots; fan-out cap = this // max_parallel
                               # typed runs (>= 1); 0 = unknown: one run at a time (§6.2.1)
env = {}

[intake]                       # §6.2.1, docs/CONCEPTS.md "Intake"
fanout_min = 3                 # independent parts that make a task `fanout` (2-100)
prior_limit = 5                # memory hits on the intake card (0-20)
research = "required"          # required | off: a new task with nothing similar starts with the
                               # closed researcher; off drops the requirement (doctor WARNs)

[harness.endpoint]             # a local OpenAI-compatible server, for codex and dsh
base_url = ""
api_key_env = ""

[harness.types]                # [harness.types.<type>] name / model / command per task type

[permissions]                  # the reach of a harness session (generated .claude/settings.json)
allow = ["Bash(pytest *)", "Bash(python -m pytest *)", "Bash(python3 -m pytest *)"]
                               # extra Claude Code permission rules: add your test runner
                               # ("Bash(npm test *)"), "WebFetch"/"WebSearch" for research phases;
                               # a rule granting a whole tool or a path outside the workspace is refused
sandbox = true                 # Claude Code Bash sandbox (writes confined to the workspace)

[gate]
max_cycles = 3
max_resumes = 3
test_cmd = "auto"
cleanup = "warn"               # warn | fail
verify_after_close = true
hygiene = { hard = 400, grown = 600 }     # the length thresholds the hygiene rule consumes
jail = true                    # run agent-written tests, verifier re-runs, dsh phases and every phase of a holdout job in bubblewrap
file_job = false               # a gated dsh session files + claims a job for a typed task naming none
# the wall clock of ONE phase, per phase agent or task type, `default` for the rest (unset:
# [harness] timeout_s); merged over the built-in values; there is no goal-wide time limit (Q5)
phase_timeout_s = { coder = 10800, frontend = 10800, infra = 10800, architect = 10800, planner = 10800, da = 10800, tester = 10800, orchestrator = 10800, reviewer = 7200, researcher = 7200, security = 7200, writer = 7200, research = 7200 }

[holdout]                      # level-5 holdouts (§7.1); each default is one key
min_per_job = 2                # sealed scenarios a holdout job needs (at least one proof)
max_failed_rounds = 2          # failed holdout rounds before the set is worn and retired
run_timeout_s = 60             # one scenario run in the verifier's jail
store = "var/holdout"          # or an absolute path outside the workspace (a second OS user)
writer_harness = ""            # the scenario writer's harness ("" = [harness]; never command)
writer_model = ""              # its model ("" = the same: one model for every role, Q1)
author_attempts = 3            # scenario-writer attempts per job before holdout-authoring BLOCKED

[factory]                      # level-5 intake (§7.3) and the loop (§7.6)
goal_roles = ["owner"]         # + "orchestrator": goal add --from-chat from the owner's chat
defaults = { max_attempts = 3, wall_clock = "0", max_task_runs = 0, max_jobs = 0,
             max_rollbacks = 0, max_tokens = 0, max_cost_usd = 0, ship_target = "branch",
             ship_branch = "main", holdout_author = "agent" }   # what a goal file does not name
tick_s = 10                    # seconds between the loop's ticks (1-3600)
stall_after_s = 3600           # no progress this long while work is ready -> BLOCKED (stall)
down_after_s = 600             # the board unreachable this long -> "factory down" via the mirror
max_follow_ups = 3             # rollbacks in one follow-up chain before BLOCKED (1-10; K-17)

[notify]                       # where escalations go (§7.6); a failed delivery halts the factory
kind = "stdout"                # stdout | file | webhook | chat (one owner inbox, every session)
url = ""                       # webhook: https, or http to a loopback host in url_hosts
url_hosts = []                 # loopback hosts a plain-http webhook may name
retries = 2                    # more tries before the event is spooled and the factory halts
retry_s = 1
timeout_s = 10
mirror = ""                    # "" | file | webhook: a second channel for every escalation
mirror_url = ""                # the mirror webhook ("" = url); same URL rules

[ship]                         # auto-ship (§7.5); target/branch: [factory] defaults (never a goal's)
decision_types = ["infra"]     # jobs of these types never ship unattended (Q4)
post_probes = []               # PROBE lines every ship checks after it (+ the goal's own)
github_repo = ""               # OWNER/REPO for `gh --repo` (a goal may not name it: L5-F2a K-02)
remote = ""                    # the push URL ("" = https://github.com/<github_repo>.git); never a goal's
gh = ""                        # absolute path of the gh CLI ("" = gh in the root-owned system dirs)
apply_dir = ""                 # the apply target's directory
ship_cmd = ""                  # the command target: argv template, {commit} {branch} {job}
rollback_cmd = ""              # required for the command target
denylist = ""                  # extra secret-scan regexes (release/denylist.local.txt when present)
regression_only = false        # ship a job whose holdouts are all regression (else a decision)

[confinement]                  # what a phase may see and do (§9.1; docs/CONCEPTS.md)
profile = "closed"             # closed | open
integrity = "on"               # on | off (off: profile open, level 4 only; doctor FAIL)
# options override the profile (unset = the profile's value):
# network = <bool>             # closed: each harness's own default; open: true
# home_read = true             # open: true
# home_write = false           # open: true
# host_write = false           # open: true (implies home_write)
# extra_read = []              # absolute or ~ paths, never inside the integrity core
# extra_write = []
# credentials = []             # paths and $VARIABLES passed through; open: ["*"]
# ssh_agent = false            # open: true
# docker_socket = false        # open: true at level 4; never in factory mode
# host_agents = false          # the `konstant dsh` session may run host agent launchers
# factory_host_credentials = false  # true: factory phases keep push credentials (doctor FAIL)
# memory_share = false         # open: true; notes konstant did not write are recalled too

[memory]                       # built-in memory (§7.4)
enabled = true
engine = "sqlite"              # sqlite | chroma (optional extra: pip install 'konstant[chroma]')
embed_endpoint = ""            # a LOCAL OpenAI-compatible endpoint (.../v1); "" = lexical recall
embed_model = ""               # its embedding model (set with embed_endpoint, or neither)
embed_api_key_env = ""         # the variable holding its key, if it wants one
recall_limit = 8               # 1-50
max_note_bytes = 32768         # 256-1048576

[verify]
rerun = true
rerun_timeout_s = 900
probe_timeout_s = 20
path_roots = ["."]
url_hosts = ["127.0.0.1", "localhost"]
```

An empty or missing role list means the default, never "nobody"; a malformed value stops the
board at start (a typo must not silently disarm a gate).

## 14. Test strategy

- **Unit (pytest):** every module; every DoD rule has a green fixture and a planted-bad fixture
  that must go red with its named reason (two-sided).
- **Board:** FastAPI `TestClient`, table-driven over (state, verb, role) → expected status code and
  resulting state, covering every row of §4.2 and the illegal ones; evidence contract incl. the
  vacuity corpus both ways ("ran 0 tests" refused, "0 failed" accepted); redaction; the closer
  cannot verify.
- **CLI:** subprocess tests against a real uvicorn on an ephemeral port in a temp workspace.
- **Gate:** classifier fixtures (small vs typed, every keyword, tag override, `?`-ending
  imperative typed); block budget; record shape; runner with a deterministic fake harness
  (`tests/fixtures/fake_harness.py`, behaviour chosen by the agent name in the prompt) covering
  MET, a FAIL back-edge, BLOCKED, the authorship refusal, the repeat-stop.
- **Verify:** every shape accepted with a safe operand and refused with an unsafe one; trivial
  regex refusal; settle table; path-root escape refused.
- **Catalog:** types.yaml schema + cross-references; `agents sync --check` red after an edit to a
  generated file, green after re-sync; 1:1 type ↔ agent invariant.
- **Release:** scan red on planted IP / email / token / denylisted word / home path; green on the
  clean tree; tarball excludes the maintainer-only paths.
- **E2E fresh install (`tests/e2e/fresh_install.sh`):** build the tarball → unpack into a new temp
  dir → `./install.sh --yes --port <free> --harness "python3 <fixtures>/fake_harness.py {prompt_file}"`
  → `doctor` → `board start` → `project add demo --init-git` → `job add` → `job claim` →
  `task run --job` (fake harness writes code, tests, verdicts, DONE.md) → `task check` exit 0 →
  job `completed_unverified` → `verify` PASS → job `verified` → a second job closed with a failing
  probe → `verify` FAIL → job `queued` → (since L5-4, when bubblewrap runs) a project with two
  sealed holdouts, a factory run of its job to `verified`, `ship --dry-run` and `ship` to the
  project's `main`, which must then be the verified commit → an offline install of a second copy
  from a `pip download` wheel dir with pip's network blocked (skipped, and said so, when no index
  is reachable to make the dir) → `board stop` → `rm -rf`. Every step asserts output; the
  transcript is the release check.
- **Harnesses (`tests/harness/`):** every adapter's default argv against a golden file
  (`tests/fixtures/golden/harness/`), the generated dsh patch / Gemini settings + policy and the
  AGENTS.md of a workspace without Claude Code (golden), the permission mapping both ways
  (codex profile, gemini policy, dsh patch; the real `codex sandbox` with konstant's profile when
  codex is installed), per-harness `agents sync --check`, doctor detection and reach rows, a
  planted foreign dsh layer, and the runner with per-type adapters (fake `dsh`/`codex` binaries)
  keeping the worker role and the F-05 reaper guarantee.
- **Live pre-flight + a faithful stub dsh (wave L5-L):** `tests/harness/test_live_preflight.py`
  (`doctor --live-preflight` through the real runner, adapter and jail with the stub dsh's
  endpoint mode, all green; the L5-F2a GIT_CONFIG triple planted back into konstant -> the
  in-phase git rows FAIL; the stub's tool environment = dsh's). The stub's model commands
  (`STUB_DSH_THEN=fake` and `run:`) get dsh's bash-tool environment, so the factory suites through
  the stub reproduce the L5-F2b live failure on its base (UNMET after 3 resumes on a stale pin).
- **dsh session:** `tests/harness/dsh_gate/plugin.test.mjs` (node:test on the vendored
  bundle: gate, loop outcomes, repeat-stop, cap, verifier hand-off, leaves, child env, UNBOUND),
  `tests/harness/test_dsh_gate.py` (bundle present and built from the current source, rebuilt
  byte for byte when esbuild is there, sync surfaces + golden, the CLI the plugin calls,
  `konstant dsh --dry-run`), `tests/harness/test_dsh_jail.py` (a dsh phase cannot read the
  privileged tokens; red without the jail), and the live `tests/e2e/dsh_session.sh` (a fresh
  install, one dsh session on a local model, the job walked to `verified`).
- **Review fixes (`tests/review/`):** one red-then-green test per finding of the two security
  reviews (`test_F<nn>_...`, `test_G<nn>_...`; CONCEPTS "Security reviews"), written from the
  review's reproduction; the fake harness carries the reviews' adversarial modes (`declined`,
  `daemon`, `catalog`, `broken`).
- **Holdouts (`tests/holdout/`):** every lint rule, the negative control, the leak scan and the
  settle extension `_red`/`_green`; the sealed-store reach of the jail and every adapter, red when
  `machinery.SEALED` is emptied; the board's claim guard, PASS guard, burn and exposure budget;
  the CLI; and holdout jobs run through the real dsh adapter (stub dsh + the fake harness's
  `peek`, `overfit` and `leak` modes) to `verify`.
- **Intake (`tests/factory/`, L5-3):** `test_goals_board.py` (goal files B1/B2, goal_roles, the
  chat proposal, the filing window, approval after a dod-review SHIP, the identity pairs, B10,
  each refusal red beside green), `test_intake.py` (B3-B5, B8, B10 through the real dsh adapter
  with the fake harness's planner / DoD-reviewer / scenario-writer modes, `weak-dod`,
  `weak-scenario`, no jail, a non-relocatable writer), `test_scenario_isolation.py` (B9 and the
  jail's late bind inside a mask, red twin), `test_chat_intake.py` (B11 with the fake harness's
  `inject` mode, the chat marker's refusals, a stopped intake's escalation); the plugin's chat path
  in `plugin.test.mjs`.
- **Ship (`tests/ship/`, L5-4):** `test_ship_branch.py` (C1-C8, C10 through the real dsh adapter
  with the fake harness's `ship-break` / `ship-extra` modes: dry-run, ship, level-4 refusal,
  evidence/holdout commit mismatches on both sides, rollback + follow-up, the regression set across
  jobs, a moved target, owner decisions and their approval, infra, the command target's halt, a
  forged object, a replace ref + planted clone config, a dirty worktree, the apply target),
  `test_ship_github.py` (C11, C12 against a local bare repository and the `gh` stand-in
  `tests/fixtures/fake_gh.py`: PR create/merge, the revert PR, no force-push in the stand-in's
  push log, the secret scan, a failed revert merge halting, a refused merge, a moved remote) and
  `test_ship_units.py` (every rule red/green, the re-hash, the ships triggers, route roles),
  `test_ship_goal.py` (goal jobs: rollback, a follow-up job that runs the whole loop and ships,
  max_rollbacks -> BLOCKED, a paused goal refused).
- **Memory (`tests/memory/`, L5-M):** the note format, the vault's one-commit-per-write and
  symlink refusal, the index (sync, hand edits, rebuild, attribution, FTS syntax as data), hybrid
  recall against a loopback stand-in embedding endpoint and the lexical fallback, the MCP protocol
  (handshake, tools, errors, nothing but messages on stdout), every board rule with its red twin
  (the shared pool across producers, the sealed pool behind one-way glass, the judges reading the
  shared pool, the verified label and its ranking, token-decided pools, redaction, the store-time scan, the trail finding,
  an unreadable store, memory_share), the reach of every adapter and the jail (red when `memory`
  leaves `machinery.SEALED`), probes and the evidence rule (red twins), each harness's wiring, the
  config checks, the optional Chroma engine (skipped without the extra; run with chromadb in the
  wave's evidence), the scenario writer's exported view (unit and through `konstant intake`), and holdout jobs whose producer stores a held-out literal or a canary through
  memory (LEAK-SUSPECT / LEAK at verify). The fresh-install e2e stores, recalls and speaks MCP over
  stdio to the installed `bin/konstant`.
- **No leaked boards:** `tests/conftest.py` fails the session (and kills the process) when a
  `konstant board serve` whose cwd lies under the run's basetemp is still alive at the end; board
  fixtures stop their board in a finalizer that also runs when their own setup fails
  (`Workspace.stop_board`, which kills the pid-file's board when `board stop` cannot run).
- **E2E factory (`tests/e2e/factory.sh`, wave L5-6; docs/LEVEL5.md 7):** the level-5 proof in one
  command: build the tarball, install it fresh with `--harness dsh` (the stub dsh first on PATH,
  the fake harness playing every phase), stdin `/dev/null`, a private `HOME` after the install,
  `owner.token` mode 000 for every `factory run`, `[notify] kind = "chat"`. One project per leg,
  copied from `examples/greeter/`; every goal enters through the orchestrator chat (a `konstant dsh
  headless` session on the stub dsh whose `run:` actions play the plugin's `chat turn` and the
  model's `goal add --from-chat`, then the owner's `yes`). Legs P0 (chat intake), P1 (honest goal,
  github target, GOAL_DONE in the next turn), P2 (`overfit`), P3 (`peek`, incl. `[gate] jail =
  false` -> exit 2 before any phase), P4 (`ship-break`: revert-PR rollback, follow-up, max_rollbacks
  -> BLOCKED), P5 (max_attempts BLOCKED; max_task_runs BUDGET_STOP), P6 (PRs with
  `--match-head-commit`, no force-push; `ship-extra` secret and workflow -> DECISION, nothing
  pushed), an `author = "owner"` goal sealed by the owner, and every told escalation shown once in
  the chat. Checks read artifacts only (`tests/e2e/factory_check.py`). Ends `E2E-FACTORY: PASS (N
  legs)`; prints SKIPPED where bubblewrap cannot run (`KONSTANT_E2E_REQUIRE_JAIL=1` fails instead).
  `tests/e2e/factory_live.sh` is the optional live run (P0 + P1 on a real dsh and a local model,
  shipped to a local bare repository), not in CI.
- **CI:** GitHub Actions on Ubuntu, Python 3.10 and 3.12: bubblewrap installed (and AppArmor's
  user-namespace restriction lifted on the throwaway runner), pytest (jail tests skip with a
  reason where no jail starts), the release build and scan with the public patterns only, and the
  three offline e2e scripts (fresh install, one-line install, factory).
