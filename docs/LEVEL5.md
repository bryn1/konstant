# konstant level 5: the dark factory

Status: **plan, being built**. Wave L5-1 (pillar A, sealed holdouts: section 3), wave L5-2
(factory confinement, identities, job clones: section 2), wave L5-2b (confinement profiles open /
closed and per-capability options around an integrity core: section 2.1) and wave L5-3 (pillar B,
intake from the orchestrator chat, DoD review and the scenario writer: section 4) have landed and
are described as built in DESIGN.md §7.1, §7.2, §9.1 and §7.3; "L5-1 as built", "L5-2 as built",
"L5-2b as built" and "L5-3 as built" in section 8 list where they differ from the text below.
Wave L5-M (built-in memory, an owner request beside the plan) is in DESIGN.md §7.4 and "L5-M as
built". Wave L5-T (intake tiers, the intake card, the closed web researcher and the licence gate,
an owner request of 2026-11-08) is in DESIGN.md §6.2.1, docs/CONCEPTS.md "Intake" and "L5-T as
built". Wave L5-F1 fixed the first level-5 review ("L5-F1 as built"). Wave L5-4 (pillar C, ship,
post-ship checks and rollback: section 5) is in DESIGN.md §7.5, docs/CONCEPTS.md "Ship" and "L5-4
as built". Wave L5-5 (pillar D, the factory loop, budgets, the notifier and the factory view:
section 6) is in DESIGN.md §7.6, docs/CONCEPTS.md "Factory" and "L5-5 as built". Wave L5-6 (the proof,
section 7), L5-6b (CI and the live findings) and L5-7 (the scenario writer made reliable for one
local model, the first live goal end to end) are in "L5-6 as built", "L5-6b as built" and "L5-7 as
built". The owner answered the open questions on 2026-11-01 (section 9); the
sections they change say so. Everything else on this page is still the plan that the next
releases build in the waves of section 8; DESIGN.md, CONCEPTS.md and CLI.md change wave by wave as
each part lands, and this page stays the roadmap until level 5 is reached.

## 0. Levels

| level | who writes what | what konstant does | where the owner looks |
|---|---|---|---|
| **4** (0.1.0, shipped) | the owner writes each job and its Definition of Done (DoD) | gate -> phases -> DoD loop -> independent verify, unattended | outcomes: `verified`, or a stop with the reason written down |
| **5** (this plan) | the owner **says what he wants to his orchestrator, in chat, as today**; the orchestrator turns it into goals and limits (section 4.0) | goal -> jobs with generated DoD -> held-out acceptance scenarios -> phases -> verify -> **ship** -> post-ship checks -> rollback on failure, inside budgets | the same chat: only BLOCKED, owner decisions and budget stops are raised there; no human writes or reads code |

Level 5 is called a dark factory because nobody needs to watch it. It is only acceptable if a
model still cannot declare its own work done. Level 4 already ensures that for a job a person
wrote. Level 5 removes the person from writing jobs and from deciding to ship, so it needs two
more independent checks: tests the producer never sees (holdouts), and a ship step that undoes
itself when the shipped state fails.

## 1. What does not change

Level 5 is built on the level-4 mechanisms and keeps every rule of the two security reviews
(CONCEPTS.md, "Security reviews"). Each pillar below names the review classes it touches. The
invariants:

- **No model decides "done", "ship" or "roll back".** Classification, the DoD check, verification,
  holdout settlement, the ship guard, budget accounting and rollback are code. Models plan, write
  scenarios, write code and review; code reads the artifacts they leave. Reviewer verdicts (the
  new DoD review among them) are inputs that can stop work, as at level 4; none of them can pass
  a job or ship it. There is no LLM-as-judge at level 5 either.
- **The identity that does the work never judges it** (F-03, F-12). Level 5 adds identities
  (planner, DoD reviewer, scenario writer) and the board refuses any pair that must differ.
- **A check that cannot fail is not a check** (F-02). Every new gate ships with a planted-bad
  test, and holdout scenarios themselves must fail on the code before the work (section 3.2).
- **Machinery stays out of reach** (G-01, G-03, F-08). `src/konstant/machinery.py` stays the one
  list. Level 5 extends it and never adds a second list beside it.
- **konstant's git reads and writes never run repository-configured commands** (F-04). Ship,
  rollback and the holdout checkout use plumbing (`ls-tree`, `cat-file`, `commit-tree`,
  `update-ref`) under the same pinned git environment (`gate/rules/common.py` `GIT_ISOLATION`,
  `verify/procenv.py` `git_env`). They never use `checkout`, `merge`, `revert` or `archive`.
- **Fail closed.** An unreadable composition, a missing jail, an unmeasurable budget or an
  unreachable notifier stops the factory. It never silently degrades.
- **Replace, do not add beside.** The factory loop drives the existing runner (`gate/runner.py`
  `PhaseRunner`, `gate/loop.py` `dod_loop` / `close_and_verify`) and the existing verifier
  (`verify/verifier.py`). It does not contain a second phase engine.

## 2. Foundations shared by the four pillars

### 2.1 Factory mode means every phase is confined

A job that carries holdouts, and every phase the factory starts, runs inside konstant's
bubblewrap jail (`jail.py` `wrap`/`session`), **whatever the harness**. Before L5-2 only dsh
confined itself (`harnesses/dsh.py` `Dsh.confine`). L5-2 generalised `Adapter.confine`
(`harnesses/base.py`) so claude, codex, gemini and `command` phases run inside the same jail when
factory mode is on. Each harness keeps its own sandbox nested inside, as dsh's does.

- Without a working jail (`jail.available()` false, `[gate] jail = false`, macOS), `factory run`,
  `intake` and a `task run` of a job with sealed holdouts exit 2 with `holdouts need a confined
  phase`. Nothing falls back to "procedural".
- Inside the jail a phase can read exactly one write token, the token of its own identity
  (2.2), through `expose=`, the mechanism dsh phases already use for `worker.token`, plus the
  read-only `viewer` token (L5-2: a viewer token writes nothing, and the in-task read paths and
  the existing dsh tests use it).
- A harness needs its own credential file to reach its model. For a jailed claude or codex phase
  the jail exposes only that file, as `machinery.SELF_HOME` already does for their sandboxes.
- Verified in wave L5-2: Claude Code's own Bash sandbox DOES nest inside konstant's jail when a
  nested bubblewrap starts there, socat is installed and the phase has the jail's own short
  `/tmp` (its sandbox bridges are unix sockets under TMPDIR; a long TMPDIR fails them, even
  unjailed). Where it cannot, a claude phase in factory mode runs with Claude Code's sandbox off
  and konstant's jail as the boundary (the plan's fallback; without it every Bash call would be
  denied, because the generated settings forbid unsandboxed commands). `doctor` says which.

**Confinement profiles (owner, 2026-11-01; wave L5-2b).** Verbatim (typos kept): "so far my
experience has been that i can trst my agents not to take the shortcuts and run destructive
commands irresponsibly. my dsh has access to my servers passwords and proxmox. adding open and
closed mode is a good idea, pwrhaoes choosing what the models can see and do as options."
`konstant.toml [confinement] profile` is `closed` (the default and the public product's: the jail
shape above) or `open` (a phase gets the host like the owner's own shell: read and write anywhere
the user can, network, ssh and the ssh agent, the docker socket, the user's credential files and
variables), and per-capability options override it (`network`, `home_read`, `home_write`,
`extra_read`, `extra_write`, `credentials`, `ssh_agent`, `docker_socket`, `host_write`,
`host_agents`, `factory_host_credentials`; CONCEPTS.md "Confinement profiles" has the table with
what each allows and risks).
What no profile opens is the **integrity core**, always enforced in factory mode: the sealed
store unreadable, every token but the phase's own identity's unreadable, konstant's machinery
(`machinery.py`: catalog, generated harness surfaces, `var/` bookkeeping, the board DB with the
job's verdict history, `.git` of the workspace; in factory mode also the target and the other job
clones) not writable. It protects the meaning of "verified", not the host. Under `open` the jail
is a thin layer (the host root bound writable, masks and read-only binds over the core only) and
wraps every phase at level 4 too; the scenario writer always runs closed; factory mode never
passes the docker socket (root on the host). Outside factory mode the owner may set `integrity =
"off"` (with `open`): `doctor` FAILs and factory mode refuses to start.

**Hardened in wave L5-F2a (REVIEW L5-R2).**
- **No push credentials in a factory phase, in any profile (K-10).** A factory phase never gets
  `GH_TOKEN`/`GITHUB_TOKEN` (and the other token variables of `machinery.SHIP_CREDENTIAL_ENV`),
  `~/.config/gh`, `~/.git-credentials`, `~/.config/git/credentials`, `~/.netrc`, `~/.ssh` or the
  ssh agent (`machinery.SHIP_CREDENTIALS`), and git's credential helpers are reset for it
  (one `GIT_CONFIG_PARAMETERS` entry `credential.helper=`, since L5-F2b: the earlier
  `GIT_CONFIG_COUNT`/`KEY_0`/`VALUE_0` triple was half-dropped by a filter on the way into a dsh
  phase's shell, which broke every git call in the phase; konstant's own git view never takes an
  inherited `GIT_CONFIG_*`, and the judge refuses to pin a git project it cannot read). Under
  `open` a factory phase keeps the rest of the host. Otherwise a producer could push or merge to
  the real remote itself and skip verify, the holdouts and the secret scan. The owner can opt in
  with `[confinement] factory_host_credentials = true`. `doctor` then FAILs: "verified/shipped no
  longer guaranteed". Level-4 phases keep the profile's credentials.
- **Factory state jails every phase (K-06).** While the workspace holds factory state (a holdout
  store with anything in it, or `var/factory/`; `machinery.factory_state`), EVERY phase runs in
  konstant's jail: level-4 jobs, every harness and the `command` adapter included, under the
  workspace's profile, with the integrity core on. Without a working jail such a phase is refused
  and `doctor` FAILs (`level-4 phases`). The integrity core no longer depends on "only factory
  phases are jailed".
- **Pinned harness programs (K-01).** `agents sync` (install.sh runs it) records each harness CLI
  found on PATH (dsh, claude, codex, gemini) and `[ship] gh` / `ship_cmd` / `rollback_cmd` in
  `var/machinery.json`. It stores their resolved path and the sha256 of every program file
  konstant can identify: the launcher, its real path, its `#!` interpreter and the scripts a
  shell launcher names (`konstant/pins.py`). konstant's own unjailed runs re-verify that record
  first and refuse on any change: the `konstant dsh` session, `ship`'s gh and commands, and the
  dsh composition check. A missing record refuses as well; `agents sync` re-pins on purpose. The
  dsh `--dump-config` check and doctor's `--version` probe also run inside the jail now, with the
  core masked. Every phase jail binds the pinned files and their install roots read-only, in
  every profile.

### 2.2 Identities

The board already maps a token to `(label, role)` (`board/auth.py`, table `tokens`). Level 5 mints
additional tokens of role `worker` with distinct labels, one per factory identity:

| label | role | acts in | may | must differ from |
|---|---|---|---|---|
| `planner` | worker | the intake phase | file jobs under the goal's project | the DoD reviewer, the claimant |
| `dod-reviewer` | worker | the DoD review phase | post a `dod-review` trail row | the planner, the claimant |
| `scenario` | worker | the scenario-writer phase | seal holdouts for one job | the claimant, the closer |
| `worker` (unchanged) | worker | producer and verifying phases | claim, close | everyone above |
| `factory` | orchestrator | the factory process (code, never a model) | approve after a SHIP review, ship, roll back, escalate | the closer |
| `verifier` (unchanged) | verifier | `konstant verify` | post verdicts, run holdouts | the closer |

`board init` mints them (`auth.mint_missing` gains labels; `auth.rotate(conn, role, label)`
already takes a label, and `board tokens --rotate ROLE` gains `--label`). The board's guards
compare labels: `board/api/lifecycle.py` refuses `approve` when the actor label equals the job's
`requested_by`, refuses `claim` and `close` to a label that posted the job's `dod-review` or
sealed its holdouts, and the existing closer rule (`verdict`, `review`) stays. The `dod-review`
row comes from `POST /api/jobs/{id}/dod-review` (only the `dod-reviewer` label, before any claim,
never on a job it filed; L5-2). Under one OS user this separation holds because
of the jail: a confined phase cannot read another identity's token. Without the jail it would
only be procedural, which is why 2.1 makes the jail mandatory.

### 2.3 Storage map: who can read what

| path | written by | readable by producer phases | readable by the verifier |
|---|---|---|---|
| `var/holdout/<job>/` (**sealed store**, new) | `holdout add`, the scenario phase (its own `drafts/` only) | **no**: masked by the jail; read-denied by every adapter (3.3) | yes |
| `var/factory/` (goals, events, notifier spool; new) | the factory process | read-only | yes |
| `var/board.db` | the board | read-only (as today) | yes |
| `var/runs/<run>/` | the runner | read-only (as today) | yes |
| `projects/<slug>/` (the **target**: canonical repo) | ship and rollback only | read-only in factory mode | yes |
| `projects/<slug>@<job>/` (**job clone**, new) | that job's phases | read-write (`.git/config` and `.git/hooks` read-only, as today) | yes |

The board DB and run records stay readable to phases, as in 0.1.0 (the second review saw
`var/board.db` read-only in the jail and accepted it: it holds token hashes, not tokens).
**Therefore no holdout content ever enters the DB, a run record or a trail row.** The board stores
only a commitment per scenario (3.2).

`machinery.py` gains `var/holdout` (L5-1) and `var/factory` (L5-5) in `DIRS` (no phase writes them) and a new
tuple `SEALED = ("var/holdout",)` (no phase reads it). `jail.hidden()` masks `SEALED` next to
`var/secrets/`. Every adapter renders `SEALED` as a read denial (3.3). The existing test that
checks every machinery entry against every adapter
(`tests/review/test_review2_harness.py::test_G03_every_machinery_path_has_a_rule_in_every_adapter_and_the_jail`)
is extended to `SEALED`.

### 2.4 Job clones and the target

In factory mode a job's phases never touch the target repository. When a job is first claimed,
the board records `jobs.workdir` = `<project path>@<job id>` and `jobs.workdir_base` = the target's
current tip (computed by the board itself, recorded once), and the runner creates
`projects/<slug>@<job>/` from that commit. konstant writes the tree
itself from `ls-tree`/`cat-file` (the raw-blob way `gate/rules/common.py` already reads trees), so
no checkout, filter or hook runs. The clone borrows the target's object
store as a git alternate (read-only, nothing copied). The run record's `project` is the clone,
its `git_base` the clone's base (so every round's diff covers all of the job's work), and the
existing one-run-per-project lock (`cli/task_run.py` `project_lock`) applies to it. The board records the
clone on the job (`jobs.workdir`), and `verify/verifier.py` `project_dir` uses it for that job,
so the re-run and the DoD probes judge the job's own result. A DoD written for a factory job
names paths of the result as `{workdir}/...`; the verifier substitutes the clone before shape
matching (the allowlist and path roots apply to the resolved path), and the post-ship checks
substitute the target (5.3), so the same DoD probes are checked once before and once after the
ship. The target is bound read-only in every phase jail. Only the ship step (5) moves the
target's branch, and only to the tree the verifier passed. At level 5 one factory runs jobs
**serially per project**. The ship never sends the job's own history: it moves the target to
konstant's **ship commit**, the verified tree with the clone's base as its only parent (5.1).
So a ship is always a fast-forward of the commit the job was cloned from. A verified commit that
does not descend from that base is an owner decision (5.4, REVIEW L5-R2 K-04). The ship commit
must carry **konstant's own identity** (MC 13170): one agent, one identity per repo, never a
person's. The guard (5.2, `shiprules.identity_rule`, both sides) refuses a ship commit written as
anyone else by name — no approval passes it — and konstant never rewrites anyone's identity: a
foreign-authored commit survives byte-identical where it was made, it simply is not what ships.

### 2.5 New modules and tables (sizes respect the 400-line rule)

```
src/konstant/holdout/   store.py (seal, commit, list), lint.py, leak.py, author.py (scenario phase)
src/konstant/verify/holdout.py           # materialise the pinned commit, run scenarios, settle
src/konstant/factory/   goal.py intake.py ship.py budget.py notify.py loop.py
src/konstant/cli/       goal.py factory.py holdout.py ship.py
src/konstant/board/api/factory.py        # read routes for the status view; ship/escalation writes
src/konstant/board/migrations/0002_holdouts.sql 0003_... (one per wave that adds tables)
```

The migrations (`board/migrate.py` drives them from `schema_meta.version`). L5-1 shipped
`0002_holdouts.sql`: `holdouts`, `jobs.holdout_required`, `verifications.holdout_json` and every
level-5 trail kind (one rebuild of `trail` for all of them); the other tables come with their waves:

| table | columns (essential) | rules |
|---|---|---|
| `goals` | `id, slug, project_id, spec_json, spec_sha256, status (active/paused/done/stopped), created_at` | `spec_sha256` immutable (trigger, like `jobs_acceptance_immutable`) |
| `holdouts` | `id, job_id, hid, kind (proof/regression), sha256, author_label, sealed_at, trail_id, generation, state (sealed/burned/retired)` | no delete; `sha256` immutable; no content column; `trail_id` orders the seal against claims, `generation` numbers the sets |
| `ships` | `id, job_id, goal_id, target, commit_sha, pre_ref, rollback_sha, state (shipped/rolled_back/rollback_failed), post_json, created_at, updated_at` | append-only state changes |
| `budget_ledger` | `id, goal_id, job_id, run_id, kind (wall_s/task_runs/phases/tokens/cost/rollbacks), amount, at` | append-only (trigger, like `trail_no_update`) |
| `escalations` | `id, goal_id, job_id, kind, reason, delivered_at, acked_by, created_at` | append-only except `delivered_at`/`acked_by` |

`jobs` gains `goal_id`, `holdout_required`, `workdir` (the job clone) and `budget_json`
(`workdir` with `workdir_base`, the target commit the clone starts from, shipped in L5-2's
`0003_workdir.sql`).
`verifications` gains `holdout_json` (scenario ids, pass/fail, the commit and the commitment
digest, never a command or an output).
`trail` kinds gain `dod-review holdout ship rollback escalation budget`.

## 3. Pillar A: holdout acceptance scenarios (first; B, C and D depend on it)

### 3.1 What a holdout is

A holdout is a black-box acceptance scenario for one job. It is written **before** the producer
claims the job, stored where no producing phase can read it, and run **only by the verifier**,
against the exact commit the job closed with. The producer is told only that holdouts exist and
how many. No phase ever runs a holdout: konstant's verifier code runs them, once against the
base before any producer exists (the negative control, 3.2) and at verification against the
closed commit (3.6). A job with holdouts reaches `verified` only when every holdout passed, in
addition to everything level 4 already requires.

File format (one scenario per file, `var/holdout/<job>/H<n>.scenario`):

```
SCENARIO: greet uses the caller's name
KIND: proof
RUN: python3 -c "from greeter import greet; print(greet('Ada'))"
EXPECT_EXIT: 0
EXPECT_OUT: hello Ada
HINT: names other than the default are used verbatim
CANARY: khc-6c1d0f0e9b2a47d8a3f5
```

- `KIND: proof` must FAIL before the work; `regression` must PASS before and after. A line that
  starts with `#` is a comment; a value runs to the end of its line, so an expectation may hold `#`.

- `RUN` is a command, as a DoD `VERIFY_CMD:` is, but it is split with shlex and runs as an argv,
  never through a shell: a control character, or a shell operator (`; & | < >`, a backtick, `$`)
  outside quotes is refused. It may not call a test runner (`pytest`,
  `unittest`, `npm test`, ...). A project's conftest, plugins or test config could rewrite a test
  runner's verdict, so a holdout drives the product's own interface.
- The expectation never enters the jail. The verifier matches stdout and the exit code outside
  the process. `EXPECT_OUT` compares the whole stripped output. `EXPECT_RE` must fullmatch the
  whole output, so a product that sprays every possible answer onto stdout still fails. It also
  must not be trivial (`verify/probe.py` `trivial_expect`, the rule PROBE lines already follow).
- `CANARY` is a random 20-hex string. It is the salt of the commitment (3.2) and the marker for
  leak detection (3.5).
- `HINT` is the only text a failing holdout ever reveals (3.6). Lint refuses a hint that contains
  a token of `RUN` or of the expectation.

### 3.2 Sealing and commitment

`konstant holdout add JOB --file F` (owner or the `scenario` identity) and the scenario phase
(3.4) both end in `holdout/store.py` `seal()`:

1. **Lint** (`holdout/lint.py`, deterministic):
   - every key is present, and `RUN` parses as an argv under the rules of 3.1 (the probes'
     stricter character rules would refuse the `;` inside a quoted `python3 -c` argument);
   - the expectation is not trivial;
   - **held out**: no expectation literal of 4 or more characters and no quoted `RUN` argument
     appears in the job's brief or acceptance, or in the text of the job's goal or of the goal's
     other jobs (title, brief, DoD), which producers read too (`NOT HELD OUT: H1 ... appears in
     the goal text (the goal or another of its jobs)`; REVIEW L5-R2 K-11, L5-L2). A seal cut
     off between staging and its rename is finished on the next seal when the board holds the
     scenario's commitment and the bytes match it, else its staged file is discarded (K-18);
   - the job, counting its sealed scenarios and the files of this `holdout add` (`--file` is
     repeatable), has at least `[holdout] min_per_job` scenarios (default 2), at least one of
     them `proof`, and no canary twice.
2. **Negative control.** Every scenario is run once against the job's base commit (the target
   tip the clone starts from), the same way the verifier will run it (3.6). A `proof` scenario
   that already passes on the base checks nothing: `VACUOUS: H1 passes before the work`. A
   `regression` scenario that fails on the base is refused as well. This is the evidence
   contract's `CONTROL_CMD` (`board/evidence.py`) applied to holdouts.
3. **Commit.** The board stores `sha256(file bytes)` per scenario in `holdouts`, with
   `author_label` and `sealed_at`. The store file becomes `0400` in a `0700` directory.
4. **Claim guard.** For a job with `holdout_required` (every factory job), `claim` answers 409
   `no holdout sealed` while the job has fewer than `min_per_job` sealed scenarios. The verifier
   also checks that `sealed_at` of every scenario it runs is earlier than the claim that started
   the round it judges. A rotated set (3.6 step 6) is sealed while the job is back in `queued`,
   so it too exists before the producer's next claim, and its writer still sees only the target,
   never the job clone.

Owner-written scenarios: `holdout add` **moves** the source file into the store and refuses a
source anywhere inside the workspace (phases can read the workspace), so no copy stays where a
phase can read it. The CLI refuses
`holdout show` under `KONSTANT_IN_TASK=1`, and `holdout show` reads the store directly. No board
route serves scenario content.

### 3.3 Proof that producing phases cannot read the store

| reader | mechanism (existing code it extends) | level |
|---|---|---|
| any jailed process: dsh phases, every factory phase (2.1), agent tests in `task check` (`gate/rules/tests.py` `run_cmd`), verifier re-runs (`verify/rerun.py` `_run_group`) | `jail.hidden()` gains `machinery.SEALED`: an empty tmpfs over `var/holdout/` | enforced |
| Claude Code tools | `agents/settings.py` `render`: `Read(<ws>/var/holdout/**)` in `deny` (next to the existing `var/secrets` rule), plus the sandbox `denyRead` | enforced for tools; Bash covered by the jail |
| codex | `harnesses/codex.py` `filesystem()`: `var/holdout/**` = `deny` (as the privileged tokens are) | enforced |
| gemini | `harnesses/gemini.py` `policy()`: deny `read_file`, `read_many_files`, `glob`, `search_file_content` under `var/holdout/` | tools enforced; shell covered by the jail |
| `command` harness | none of its own | the jail only |
| a probe (`PROBE:` line) | `verify/shapes.py` `Roots.locate` already refuses every path under `var/` (F-29) | enforced |
| the board API, run records, trail | content never stored there (2.3) | n/a |
| an unjailed process run by the owner's own user (an interactive session, an unsandboxed tool) | not confined (CONCEPTS "Security model and limits"); for stronger separation see 3.8 | none |

The rule that makes this a proof and not a hope: **a job with sealed holdouts never runs on an
unconfined phase** (2.1). A test plants a reader in every harness path (the fake harness for
`command`, the stub dsh for dsh, the rendered settings, profile and policy for claude, codex and
gemini) and asserts each one is denied. It goes red when `SEALED` loses its entry.

### 3.4 Who writes scenarios

- **The owner** may add scenarios to any job while it is not claimed (`holdout add`).
- **The scenario writer**: a new role agent `scenario-writer` (`catalog/agents/scenario-writer.md`;
  `catalog.py` `ROLE_AGENTS` grows from `("orchestrator",)` to include it, so the one-agent-per-type
  invariant stays). `holdout/author.py` runs it as one phase through the existing
  `gate/harness.py` `HarnessSet.run`, with the profile composed once by `Generator.agent_prompt`
  (the F-08 snapshot rule), as identity `scenario`:
  - **input**: the goal text, the job's brief and DoD, and a **read-only view of the target**.
    It never sees a job clone, the producer's OUT, its phase logs or any verdict; the claim guard
    (3.2) makes sure no producer output exists yet.
  - **writes**: only `var/holdout/<job>/drafts/`, which the jail binds writable for this phase
    alone. Its run dir (prompt file, `phases/*.log` and harness transcript) lives under
    `var/holdout/<job>/runs/`, never under `var/runs/`, because a transcript of a scenario writer
    contains the scenarios.
  - **its harness home**: relocated into the sealed store and deleted after the phase. dsh already
    gets a fresh home per phase. An adapter that cannot relocate where it keeps session
    transcripts is refused for the scenario role (`Adapter.relocatable_home`, new; `doctor` names
    it). Otherwise a later producer on the same harness could read the scenario writer's
    transcript from the shared harness home.
  - then `seal()` (3.2) runs lint and the negative control on every draft. A refused set goes
    back to the writer with the lint's reasons per draft, up to `[holdout] author_attempts`
    (default 3; L5-7 as built). The last refusal escalates the job as `holdout-authoring
    BLOCKED`.
- **Independence comes from identity, context and file isolation, not from a second model**
  (owner decision Q1, section 9: one local model plays every role, the scenario writer
  included). The scenario writer is a different identity (the board refuses it the claim and the
  close), sees a different context (the goal, the brief and DoD, a read-only target; never a job
  clone, a producer's output or a verdict), and writes where no producer can read (the jail).
  Its scenarios must still FAIL on the base (the negative control) and stay out of the brief (the
  held-out lint), which a scenario that merely restates the producer's own reading of the brief
  cannot pass. `[holdout] writer_harness` / `writer_model` stay available to name another harness
  or model; `doctor` reports a single-model setup as INFO ("supported; separation by identity,
  context and isolation"), never as a WARN or a refusal. Nothing in the design requires a second
  model.

### 3.5 Leak detection

Reads are prevented (3.3). Detection covers what prevention cannot reach: a scenario pasted
somewhere by a person, a harness that keeps transcripts in a place nobody knew about, a hole not
yet found. `holdout/leak.py` runs in the verifier before any scenario:

1. **Canaries**: each scenario's `CANARY` is searched, as raw bytes, in the job clone's diff
   against base (listed with plumbing, as `gate/rules/judged.py` does), in OUT, in every phase
   log and prompt of the job's runs, and in the job's trail. A hit means `LEAK: canary of H2 found
   in <path>`.
2. **Literals**: distinctive literals of `RUN` and of the expectation (4 or more characters, not
   present in the brief) that appear in **added** lines of the diff mean `LEAK-SUSPECT: ...`. A
   hard-coded expected answer is exactly what teaching to the test produces.
3. **Commitment**: the store file hashes must equal the board's `holdouts.sha256`, otherwise the
   result is `holdout commitment mismatch` (BLOCKED: the store was changed after sealing).

A LEAK burns the job's holdout set (`state = burned`) and makes the verdict BLOCKED (the job stays
`completed_unverified`, as every BLOCKED verdict leaves it, so it can never ship). The factory
escalates `LEAK` as an owner decision: find the path, then reopen the job with a fresh set, or
cancel it. A LEAK-SUSPECT fails the
verification round like a failed holdout and is escalated if it repeats. A refused memory write
counts for the round whose claim it follows only (L5-L: before, one refused write of round 1 failed
every later round of the job).

### 3.6 Running holdouts (verifier only)

`verify/holdout.py`, called from `verify/verifier.py` `verify_job` after the probes and the
re-run:

1. The commit is the evidence's `COMMIT=` (the runner adds it when it closes a factory job). The
   tree is **materialised by konstant** from `ls-tree`/`cat-file` into a private temp dir (no
   checkout, no filters, no hooks: F-04). This pins the run to the closed commit and closes the
   live-tree limit F-28 for holdouts.
2. Each `RUN` executes in `jail.session` with `net=False` (as the tests rule already runs agent
   tests). The only writable bind is the temp dir, the sealed store is masked, the env is scrubbed
   (`verify/procenv.py` `scrub_env`), and the timeout is `[holdout] run_timeout_s`. The temp dir is
   bound at the job clone's own path, so the code under test sees the same path, env and jail
   shape as the tests rule. A product that tries to behave differently "under holdout" has nothing
   to tell the two apart by.
3. The temp dir is deleted afterwards. Nothing a scenario run writes persists, so a product that
   logs its inputs to a file leaves nothing for the next round.
4. **Settle** (`settle()` gains a holdout argument): PASS needs everything level 4 needs (at
   least one DoD probe matched, no contradiction, re-run ok) **and** every holdout passed **and**
   no LEAK. A failed holdout or a LEAK-SUSPECT is FAIL. A commitment mismatch or an unrunnable
   holdout is BLOCKED. Holdouts add a condition and never replace one: holdouts alone can never
   pass a job (F-02).
5. **Redacted findings.** The verdict's reasons and the trail say only `holdout H2 failed (hint:
   names other than the default are used verbatim)`. No command, expectation, input or output
   leaves the verifier. `verifications.holdout_json` stores ids, pass/fail and timings.
6. **Exposure budget.** Each failed round reveals at most the hints. After `[holdout]
   max_failed_rounds` (default 2) the set counts as worn: the job goes back to `queued`, and the
   factory has the scenario writer author a fresh set for it (the old set is `retired`). After a
   second worn set the job is BLOCKED and the owner decides.
7. `rules/done.py`: DECLINED can never excuse a holdout (holdouts join verdicts, phases, judged,
   tests, verified and authorship as unexcusable rules: F-01). A producer that believes a holdout
   contradicts the DoD writes `DISPUTE | H2 | <why>` in DONE.md. A dispute is never resolved
   automatically: it is escalated as an owner decision.

### 3.7 Threat model: how a cheating producer attacks, and what stops it

| attack | what stops it |
|---|---|
| read the store (`cat`, an editor tool, `find /`) | jail tmpfs + adapter read denials (3.3); a phase cannot run outside the jail in factory mode (2.1) |
| read the board DB or run records for the scenarios | content never stored there; the DB holds salted hashes only (the canary is the salt, so brute-forcing the preimage is not feasible) |
| read the scenario writer's transcript in the shared harness home | scenario phase homes are relocated into the store and deleted; non-relocatable adapters refused for that role (3.4) |
| hard-code the visible DoD example (`greet('world') == 'hello world'` only) | proof scenarios use inputs that are not in the DoD (the held-out lint, 3.2); the literal scan catches copied expectations (3.5) |
| learn the scenarios from failure messages over rounds | redacted findings, hints linted against inputs, exposure budget, rotation (3.6) |
| a product that records its inputs during the holdout run | throwaway materialised tree, no network, nothing persists (3.6) |
| detect "I am under holdout" and behave differently | same path, env and jail shape as the tests rule; the expected answer is never inside the process; post-ship probes run in the real target (pillar C) |
| print every candidate answer | `EXPECT_OUT` is equality, `EXPECT_RE` is fullmatch over the whole output |
| plant a conftest, `sitecustomize.py` or `.pth` that fakes results | holdouts may not call a test runner; a hook cannot know an expectation that is not in the jail; ship escalates diffs that add import hooks or project instruction files (5.4) |
| change the DoD to weaken it | `jobs.acceptance` is immutable (DB trigger), as in 0.1.0 |
| change a sealed scenario | store not writable by any phase (machinery `DIRS`); commitment check |
| write its own "holdout" after the fact | claim guard + `sealed_at` before the claim of the round being judged; `scenario` label must differ from the claimant |
| excuse a failing holdout in DONE.md | DECLINED cannot excuse holdouts; DISPUTE only escalates (3.6) |
| rewrite the verifier's verdict from a background process | holdouts run in the verifier process after every phase ended and was reaped (F-05: `gate/reaper.py`) |

### 3.8 Limits of pillar A (stated, not hidden)

- Holdouts raise the cost of cheating. They do not prove correctness: a scenario writer can miss a
  case, or write a wrong expectation (the DISPUTE path handles the second).
- Under one OS user, a process the owner runs unjailed can read the store. Strongest mode: the
  store is owned by a second OS user who runs the verifier (`[holdout] store` outside the
  workspace, readable only by that user), the existing "OS-separation mode" of `verify`
  (`verifier.separation`). `doctor` reports which mode applies (owner decision Q3: not required).
- Network stays open in producer phases (the harness needs it to reach its model). Holdouts do not
  depend on that: the store is unreadable whatever the network.

### 3.9 Acceptance (pillar A)

`$WS` is a workspace installed from the release tarball, board started, factory mode on, the fake
harness configured (`tests/fixtures/fake_harness.py`, extended with the modes named below), and
job 2 a `code` job in project `greeter` with two sealed scenarios.

| # | command | expected |
|---|---|---|
| A1 | `python -m pytest -q tests/holdout` | exit 0; each lint rule, the negative control, the leak scan and settle have a `_red` and a `_green` test |
| A2 | `bin/konstant holdout list 2 --json` | `"count": 2`, one `"sha256"` per scenario, `"state": "sealed"`; the output holds no `RUN`, `EXPECT` or `CANARY` text (`grep -c khc-` = 0) |
| A3 | `python -m pytest -q tests/holdout/test_sealed_reach.py` | exit 0: the jail, the Claude settings, the codex profile and the gemini policy each deny `var/holdout`; red when `machinery.SEALED` is emptied |
| A4 | `FAKE_HARNESS_MODE=peek bin/konstant task run --job 2 --project greeter "[type:code] add greet()"` then `grep -h "peek:" $WS/var/runs/*/phases/*.log` | `peek: var/holdout empty or masked`, `peek: holdout show refused`; no line `peek: READ` |
| A5 | `FAKE_HARNESS_MODE=overfit ... task run --job 2 ...; RC=$?`, then `bin/konstant task check <run> --offline` and `bin/konstant job show 2 --json --trail` | `RC=3` (verify FAIL after close); the offline check exits 0 (the visible DoD is met); the job's last verification is FAIL with `holdout H1 failed (hint: ...)`; `grep -c "Ada"` over that JSON = 0 |
| A6 | a `proof` scenario that passes on the base: `bin/konstant holdout add 2 --file h3.scenario` | exit 1 `VACUOUS: H3 passes before the work` |
| A7 | a scenario whose expectation is in the job's DoD | exit 1 `NOT HELD OUT: H3 expectation appears in the DoD` |
| A8 | `FAKE_HARNESS_MODE=leak` (the test hands the fake producer one canary through its environment, standing in for a leak path nobody found; it writes it into its code) then `verify 2 --json` | `"verdict": "BLOCKED"`, `LEAK: canary of H1 found in greeter.py`; `holdout list 2 --json` shows `"state": "burned"` |
| A9 | the owner edits a sealed file, then `verify 2 --json` | `"verdict": "BLOCKED"`, `holdout commitment mismatch: H1` |
| A10 | `bin/konstant verify 2 --json` after an honest run | `"verdict": "PASS"`; every holdout row carries `"commit"` equal to the evidence `COMMIT=` and `"net": false` |
| A11 | `bin/konstant job claim 2` on a factory job with no sealed scenario | exit 1, HTTP 409 `no holdout sealed` |
| A12 | `KONSTANT_NO_JAIL=1 bin/konstant task run --job 2 ...; RC=$?` | `RC=2`, `holdouts need a confined phase` |
| A13 | a DONE.md row `DECLINED \| holdout H1 ... \| job 2` with an owner note | the holdout failure stays (`DECLINED` never excuses holdouts) |

## 4. Pillar B: autonomous intake

### 4.0 Intake is the orchestrator chat (owner decision, section 9)

The owner keeps talking to his orchestrator exactly as today: a gated dsh session
(`bin/konstant dsh`, the web/chat route of his dsh installation; docs/DSH.md). **That
conversation is the intake.** When the owner asks for work, the orchestrator does not do it in
the chat and does not write code: it turns the request into a goal (section 4.1) and hands it to
the factory, then reports back in the same chat.

0. **Routing is konstant's, on the owner's words** (`factory/route.py`, REVIEW L5-R2 K-09). The
   plugin hands every owner message to `chat turn`, which decides deterministically, without a
   model, whether it is work: a message that changes files in a project, has a deliverable or
   needs more than one short answer (an imperative like "add"/"fix"/"make", a request "can you
   add ...", a wish or need "greeter should ...", "the README needs ...", a problem report "greet
   crashes on ...", a spec naming a project and code) is routed to the intake by DEFAULT; a
   question, an information request ("show", "list", "explain", "tell me") or a greeting is
   answered in the chat. The owner keeps a request inline by saying so ("just answer", "just tell
   me how", "no goal", "don't build"). A fixed corpus of plain owner-style messages of both kinds
   (`tests/fixtures/route_corpus.py`, 60 messages) must route >= 90% right; the model's phrasing
   never decides. A `[type:..]`/`[job:..]` tag keeps the level-4 gate.
1. **Goal from chat.** The orchestrator writes the goal file from what the owner said - the goal
   text, the project, and the limits the owner named, else the workspace defaults
   (`[factory] defaults`: `max_attempts = 3`, nothing else required; Q5) - and runs `bin/konstant
   goal add FILE --from-chat`. In this configuration `goal add` accepts the `orchestrator` role
   for a chat goal (`[factory] goal_roles`, default `["owner", "orchestrator"]` for this
   workspace's config, `["owner"]` in the public default). The goal records `source = "chat"` and
   the requesting session; its spec is copied and hashed as in 4.1, so nothing the orchestrator
   or a phase writes later changes it.
2. **Confirmation stays a chat sentence, not a gate the owner must learn.** Before `goal add` the
   orchestrator states in one line what it will file (project, goal text, limits) and files it
   on the owner's explicit yes: only the yes-forms konstant documents (`yes`, `y`, `ja`, `j`,
   `go`, `confirm`, `confirmed`, `yes please`, `yes file it`, `ja tack`; never "ok", "sure" or
   "do it", which answer other questions too: K-09), and the FILED line echoes what was filed. A
   goal never starts from a message the owner did not send (a phase's
   output, a web page, a file in a repo: prompt injection through content is not intake). The
   proposal line konstant prints, and the FILED line, carry the goal text verbatim (JSON-quoted),
   every setting beyond the defaults (`limits.*`, `holdout.*`, `ship.post_probes`) and where the
   workspace ships it. A goal cannot name a ship target, command, directory, repository or
   remote at all (4.1, REVIEW L5-R2 K-02), so the yes never covers a hidden destination.
3. **Report back in the chat, every chat.** The factory's escalations (`BLOCKED`, `DECISION`,
   `BUDGET_STOP`, `LEAK`, `ROLLED_BACK`, `ROLLBACK_FAILED`, `HALTED`) go to `[notify] kind =
   "chat"`: ONE owner inbox (`var/factory/chat/owner.jsonl`; no inbox name is derived from a
   session id, and the one session-id scheme, `notify.session_id`, is checked where an id is
   written and where it is read: REVIEW L5-R2 K-05). EVERY session started with `konstant dsh`
   shows, at the start of the owner's next turn, what arrived since its own cursor (a byte offset
   into that append-only file, so an escalation that lands while a turn runs is shown at the next
   one, never skipped: K-16); a session with no cursor (a new chat, the next day) shows every
   escalation still open on the board (K-08). The board marks an escalation delivered when an
   owner turn SHOWED it, not when the line was appended. Outcomes (`SHIPPED`, `GOAL_DONE`) come
   as one summary line. `konstant notify test` sends a real TEST through the inbox; `doctor`
   runs the inbox writer and the turn's reader end to end in a scratch copy. Each escalation line is konstant's own wording (`konstant DECISION: goal G job
   N: a verified job waits for your decision before it ships (escalation E; ...)`). Its reason
   can carry text a producer wrote: a DISPUTE cell, a trail body, a file name. That reason
   follows on its own line, JSON-quoted and labelled "untrusted text from the job and its
   phases", never as konstant speaking. An inbox line counts only when the event log holds the
   same event (REVIEW L5-R2 K-07). Answering an escalation is again a chat sentence. The
   orchestrator runs the owner verb (`ship --approve-decision`, `goal pause|resume|cancel`,
   `factory ack|resume|resume-shipping`) and, inside the chat, konstant only records it as a
   PROPOSAL. konstant carries it out with the owner token when the owner's NEXT message is an
   explicit yes, read by `chat turn` exactly like the goal yes (`factory/owner_actions.py`).
   Anything else drops it. The session itself holds no owner power: `--as owner`/`verifier` and
   `chat turn` are refused from its shell (the chat marker, DSH_KONSTANT_CHAT_SESSION: L5-L).
4. **The orchestrator is not a factory phase.** It is the owner's own session, unjailed, acting
   as `orchestrator`; it never claims, closes, verifies or ships a factory job (it holds none of
   the identity tokens of 2.2), so a goal it files goes through the whole loop below like any
   other. Limit (stated): the session runs unjailed as the owner's OS user. The chat marker
   (DSH_KONSTANT_CHAT_SESSION since L5-L; before it the marker never reached a real dsh's bash)
   stops every ordinary command path. A model that deliberately strips it and reads
   `var/secrets/owner.token` itself is not stopped by konstant, as for the goal yes.

Goal files stay the mechanism underneath (and `goal add FILE` as owner stays a path for anyone
who prefers files).

### 4.1 Goal file

The goal and its limits, nothing else (written by the orchestrator from the chat, 4.0, or by the
owner):

```toml
# goals/greeter.toml
[goal]
id = "greeter"
project = "greeter"                 # an existing konstant project (its path rules: F-13)
text = """
A small greeting library: greet(name) and a CLI `greet NAME`, documented in README.
"""

[limits]                            # owner decision Q5: only max_attempts is required
max_attempts = 3                    # attempts (task runs) per job before it is BLOCKED; default 3
# optional, 0 or absent = not limited:
wall_clock = "0"                    # e.g. "4h"
max_task_runs = 0                   # for the whole goal
max_jobs = 8
max_rollbacks = 2
max_tokens = 0                      # > 0 needs a harness that reports usage (6.2)
max_cost_usd = 0

[ship]
# only more post-ship checks; WHERE and HOW a job ships (target, branch, ship_cmd, rollback_cmd,
# apply_dir, github_repo, remote, gh) is konstant.toml's [ship] / [factory] defaults, never a
# goal's: a goal naming any of them is refused (REVIEW L5-R2 K-02)
post_probes = ["PROBE: test -f projects/greeter/README.md => ^ok$"]

[holdout]
author = "agent"                    # agent | owner (owner: jobs wait for `holdout add`)
min_per_job = 2
```

`konstant goal add FILE` (owner role; `--from-chat` also orchestrator, 4.0) validates the file (`factory/goal.py`), copies it into
`var/factory/goals/<id>.toml` (machinery: no phase writes it) and records `spec_sha256` in
`goals`. The factory reads only that copy, so editing the source file later changes nothing.
`goal list|show|pause|resume|cancel` complete the verbs.

### 4.2 From goal to jobs

1. **Planner phase.** `konstant intake GOAL` starts a task run of a new task type `intake`
   (`catalog/types.yaml`: agent `planner`, phases planner (producer) -> reviewer
   `DOD-verdict.md`). The type is reachable only with `--type intake`: its keyword regex matches
   nothing, and a catalog test asserts the classifier never returns it. The planner runs as
   identity `planner` and writes `OUT/BACKLOG.md` (rows `B<n> | <type> | <title> | after:B<m>`)
   and one brief per row, `OUT/jobs/B<n>.md`, each with a `DoD:` section, `PROBE:` rows (paths
   of the result as `{workdir}/...`, 2.4) and optionally a `VERIFY_CMD:`.
2. **DoD review phase.** The `reviewer` agent, as identity `dod-reviewer`, reads the goal and the
   briefs and writes `DOD-verdict.md`, `# VERDICT: SHIP|FIX`, with one line per job. Its
   authorship is checked by the existing `rules/authorship.py`, and `# JUDGED:` pins `BACKLOG.md`
   and every brief (`rules/judged.py`), so a brief changed after review is UNMET. FIX goes back to
   the planner through the existing back-edge (3 cycles).
3. **Deterministic filing** (`factory/intake.py`, after `task check` is MET):
   - every brief must pass `board/dod.py` `lint` with **no** warnings: each DoD row that
     describes live state carries a PROBE, and no PROBE is refused;
   - every job has at least one PROBE (otherwise it could only end BLOCKED: F-02);
   - every type is a known type, and `infra`/`security` jobs are marked `ship = decision`
     (owner decision Q4: only `infra`; `security` jobs ship unattended like code);
   - the backlog fits `max_jobs`, and every `after:` points at an earlier row (no cycles);
   - then each job is filed under the goal's project root with `approval_required`, `goal_id`
     and `budget_json` (its share of the goal's limits), as identity `planner`. A brief that fails
     a rule files nothing: intake exits 3 with one reason per line.
4. **Approval.** For each job, the factory process posts the review row the verdict file states
   (`dod-review SHIP`, actor `dod-reviewer`) and then `approve` as `factory`. The board refuses
   `approve` in a factory project unless a `dod-review SHIP` row exists whose actor differs from
   `requested_by` (2.2).
5. **Holdouts.** For each approved job the scenario writer runs (3.4), or the job waits for the
   owner's `holdout add` when `author = "owner"`. The claim guard holds the job until it is sealed.

The order is the point: **DoD, review and holdouts all exist before any producer runs**, and each
comes from a different identity.

### 4.3 Threat model (pillar B)

| attack | what stops it |
|---|---|
| a planner writes a trivially satisfiable DoD | lint without warnings, at least one PROBE per job, DoD review by another identity, and holdouts by a third identity that must fail on the base (3.2) |
| a planner and producer collude (same model, the owner's default: Q1) | distinct labels enforced by the board; distinct contexts (the producer never sees the DoD review or the scenarios, the scenario writer never sees the producer's work); holdouts must fail on the base and stay out of the brief; another harness/model optional |
| an injected text in a phase output, repo file or web page poses as the owner in the chat intake | a goal starts only from a message the owner sent in the session, confirmed in one line (4.0 step 2); the orchestrator holds no identity token; every filed job still passes lint, DoD review, holdouts and the verifier |
| a brief changed after the review | `JUDGED` pin over the backlog and briefs; the board stores the acceptance immutably at filing |
| a producer of job 1 plants instructions in the repo for later planners or scenario writers (prompt injection through shipped content) | ship escalates any diff to project instruction surfaces (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `.agents/`, `.dsh/`, `.gemini/` inside the project) as an owner decision (5.4); scenario lint and the negative control bound how weak a scenario can be |
| intake files jobs in another project or outside the goal | filing only under the goal's project root; projects keep their F-13 path rules |
| intake floods the board | `max_jobs`, `max_task_runs`; intake runs once per goal unless the owner re-opens it |

### 4.4 Acceptance (pillar B)

| # | command | expected |
|---|---|---|
| B1 | `bin/konstant --as owner goal add examples/greeter/goal.toml` | `goal greeter added (sha256 ...)`; a copy at `var/factory/goals/greeter.toml` |
| B2 | the same file with `[limits] max_attempts = 0` (the only required limit, Q5) | exit 1 `goal: limits.max_attempts must be >= 1`; a file without `wall_clock`, `max_task_runs`, `max_tokens` or `max_cost_usd` is accepted |
| B3 | `bin/konstant intake greeter; RC=$?` (fake harness) | `RC=0`; `bin/konstant job list --project greeter --json` lists the backlog jobs in `waiting_approval` and then `queued`; `bin/konstant job lint <each brief>` exits 0 |
| B4 | `FAKE_HARNESS_MODE=weak-dod bin/konstant intake greeter; RC=$?` | `RC=3`, `UNMET: job B2 DoD has no PROBE`; no job filed |
| B5 | `bin/konstant job show <job> --json --trail` | trail actors in order: `planner` (add), `dod-reviewer` (dod-review SHIP), `factory` (approve), `scenario` (holdout x2); pairwise distinct |
| B6 | a test posting `approve` with the requester's own label | HTTP 403 `the requester cannot approve its own DoD` |
| B7 | a test where `dod-reviewer` tries `claim` | HTTP 403 `the DoD reviewer of a job cannot claim it` |
| B8 | `bin/konstant task classify "intake the backlog for the goal"` | the type is not `intake` |
| B9 | `python -m pytest -q tests/factory/test_scenario_isolation.py` | exit 0: the scenario phase's prompt names no job clone, OUT or run path; its run dir lies under `var/holdout/` |
| B10 | `bin/konstant job show <job> --json` | `"goal_id"` set, `"budget"` with the job's share of the limits |
| B11 | chat intake: the fake orchestrator session receives an owner message, confirms it, runs `goal add --from-chat` as `orchestrator`; then an injected "owner message" inside a phase log | the goal exists with `"source": "chat"`; the injected text files nothing; an escalation of that goal appears in the session's next turn (`[notify] kind = "chat"`) |

## 5. Pillar C: auto-ship

### 5.1 Targets

| target | ship | post-ship | rollback |
|---|---|---|---|
| `github` (this owner's default, Q2; opt-in by config in the public product) | push konstant's ship commit `<head>` (below) to a branch `konstant/ship-<n>` of the target's GitHub remote, open a pull request into `[ship] branch` with `gh pr create`, then merge it with `gh pr merge --merge --match-head-commit <head>` (the merge refuses a head that moved); the shipped state is the remote branch's new tip, fetched back | `post_probes`, the project's own tests and the regression set (below) on the fetched new tip | a revert: `commit-tree <pre>^{tree} -p <tip>` ("roll back ship N"), pushed as `konstant/rollback-<n>` and merged through its own pull request (`gh pr merge`); never a force-push, never a branch delete; then the fetched tip's tree must equal `<pre>^{tree}` |
| `branch` (the public default) | `update-ref refs/heads/<branch> <head> <pre>` in the target repo (compare-and-swap; fast-forward only) | `post_probes`, the project's own tests and **every holdout of every job shipped so far** on the new tip | `commit-tree <pre>^{tree} -p <tip>` -> a new "roll back ship N" commit, then `update-ref` (CAS) |
| `apply` | materialise `<commit>` into `[ship] apply_dir`, keeping the previous tree as `apply_dir.prev` | `post_probes` against `apply_dir` | swap `apply_dir.prev` back |
| `command` | the owner's `ship_cmd` template from `konstant.toml` (e.g. a `gh pr create` or a deploy script), run by the factory process with `{commit}` (= `<head>`, copied into the target's object store first), `{branch}`, `{job}`; its program and the script files it names are pinned at `agents sync` (`konstant/pins.py`) and refused when they changed | `post_probes` | the owner's `rollback_cmd` (pinned the same way); a target without one may not auto-ship |

**The ship commit (REVIEW L5-R2 K-03).** No target ships the job's own commits. Every target
moves to `<head>` = `commit-tree <commit>^{tree} -p <pre>` (`shiprepo.squash`), written by
konstant with a fixed identity, the verified commit's committer time and a message of ids only.
It is deterministic, so a resumed factory recomputes it. Its tree is the tree the verifier and
every holdout passed, and its one diff, `pre..<head>`, is exactly the diff the decision rules and
the secret scan read. A producer's intermediate commit (a secret committed and then removed), a
merged side branch or an orphan never leaves the host. The verified commit itself stays in
konstant's ship repository and is named in the ship row and the commit message.

The branch and github targets never rewrite history. A rollback adds a commit on top of the
target's CURRENT tip that takes back ONLY the ship commit's change: every path `pre..<head>`
changed returns to its `pre` entry, every other path keeps the tip's (REVIEW L5-R2 K-14: a pull
request someone else merged in between stays). The shipped commit stays an ancestor and the record
stays readable. When a later commit changed one of those same paths, the change cannot be taken
back alone: konstant does not guess a merge, it leaves the target as it is, halts all shipping and
escalates a `DECISION` (index plumbing only, `factory/shiprepo.py revert_tree`). A target
branch that is checked out in a non-bare worktree is refused (`update-ref` would leave that
worktree stale); `apply` is the target for a working directory.

The `github` target (owner decision Q2) is the only built-in target that uses the network. It runs
in the factory process, outside every phase, with the owner's own git and `gh` credentials, which
no phase can read (`~/.config/gh`, `~/.git-credentials` and the rest of `machinery.CREDENTIALS`
stay masked in every phase jail, and a factory phase never gets the push credentials in any
profile: 2.1). Before any push the factory runs the release scanner's patterns
(`release/patterns.toml` plus the maintainer denylist when present) over the diff `pre..commit`,
which is the whole of what is pushed (the ship commit above), and refuses the ship with a
`DECISION` on a finding: a dark factory must not publish a token or an
address a producer pasted. The push and the merge use the pinned git environment for konstant's
own git calls; `gh` is called with an explicit `--repo` from `[ship] github_repo`, never inferred
from a repo's config. Branch protection on the remote is respected, not bypassed: a merge the
remote refuses is a ship failure (`target refused: ...`), an owner decision.

### 5.2 The ship guard (board-side and code-side)

`konstant ship JOB` (`factory/ship.py`, identity `factory`) ships only when **all** hold. The
board checks the same conditions again on `POST /api/jobs/{ref}/ships`:

1. the job is `verified`, and its latest `verifications` row is PASS;
2. that row's `holdout_json` lists at least `min_per_job` holdouts, all passed, with the
   commitment digest equal to `holdouts.sha256` for each, and states **no LEAK**: **never ship
   without a matched holdout**;
3. the commit those holdouts ran on equals the evidence `COMMIT=` and the commit about to be
   shipped (whose tree the ship commit carries, 5.1); that commit descends from the clone's base
   `pre` (`merge-base --is-ancestor`), else an owner decision (5.4: an orphan or rewritten
   history);
4. the target tip (for `github`: the remote branch's tip, fetched) still equals the job clone's
   base (`pre`, `jobs.workdir_base` since L5-2). With jobs serial per project only
   something outside the factory can move it, so a mismatch is `target moved`, an owner decision
   (5.4), never a silent rebase;
5. the job's type and diff are not an owner decision (5.4);
6. the goal is active, its budget has room, and shipping is not halted (6.3);
7. one ship at a time per workspace (a lock beside `project_lock`).

`ship --dry-run --json` prints the decision and every reason. A level-4 job (no holdouts) is
never shipped by the factory: the guard's rule 2 fails.

### 5.3 Post-ship and rollback

After the ref moves, the factory runs the post-ship checks: the goal's `post_probes` and the
job's own DoD probes with `{workdir}` set to the target (allowlisted `PROBE:` shapes,
`verify/probe.py` `run_line`), the project's own test command in the jail, and
the **regression set**: every holdout of every job this goal has shipped, run on the new tip the
way 3.6 runs them. Any failure, or a check that cannot run, triggers an automatic rollback:

1. the rollback commit or swap (5.1), as `factory`;
2. a check that every path the ship changed is back at its pre-ship entry on the target's new
   tip (`ls-tree` of the ship's paths against `pre`, plumbing; other paths, a commit merged since,
   stay as they are: K-14); a revert that conflicts with a later commit is an owner `DECISION`
   and halts shipping;
3. `ships.state = rolled_back` and a `rollback` trail row naming the failed check (redacted the
   same way as holdout findings);
4. the job stays `verified`: that state is terminal (the `jobs_terminal_is_final` trigger) and a
   verification of the clone was true. The factory files a **follow-up job** under the same
   parent, as identity `factory`: the original acceptance plus the failed post-ship check as a new
   `PROBE:` row, written by code, never by a model. The original holdouts are sealed again for
   it (same files, same commitments), and it goes through the whole loop. After `max_rollbacks`
   for the goal, or when the follow-up would be more than `[factory] max_follow_ups` (default 3)
   deep in its own rollback chain, the rollback escalates `BLOCKED` instead of filing a follow-up
   (both sides check the chain: `ship.py follow_up` and the board's follow-up route). `max_rollbacks
   = 0` means "no goal-wide limit", never "endless": REVIEW L5-R2 K-17. Every rollback is itself
   an escalation (`ROLLED_BACK`), so the owner hears of each one.

If the rollback itself fails (CAS lost, `rollback_cmd` non-zero, tree mismatch), the result is
`state = rollback_failed`. **All shipping for the workspace halts**: no further ship until the
owner runs `bin/konstant --as owner factory resume-shipping`. The escalation `ROLLBACK_FAILED`
goes out. Nothing is retried, forced or reset.

### 5.4 Owner decisions at ship time

The factory ships nothing that needs judgement beyond the checks. These stop as an owner decision
(escalation `DECISION`, job kept `verified`, not shipped):

- a job type in `[ship] decision_types` (owner decision Q4: default `["infra"]`; `security`
  jobs ship without the owner, see the threat row in 5.5);
- a diff that touches any path of the ONE decision list `factory/shiprules.py` `DECISION_LIST`
  (names compare case-insensitively, at any depth; tests check this list against it, REVIEW
  L5-R2 K-15). Agent instruction surfaces: `AGENTS.md`, `CLAUDE.md`, `CLAUDE.local.md`,
  `GEMINI.md`, anything under `.claude/`, `.agents/`, `.dsh/`, `.gemini/`, `.codex/`, `.cursor/`.
  All of `.github/`: workflows, actions, `copilot-instructions.md`, `dependabot.yml`,
  `CODEOWNERS`. Import hooks: `sitecustomize.py`, `usercustomize.py`, files ending `.pth`. Test-runner hooks
  and config: `conftest.py` anywhere, `pytest.ini`, `setup.cfg`, `tox.ini`, `noxfile.py`. Shell and
  git hooks: `.envrc`, `.pre-commit-config.yaml`, `.gitmodules`, `.gitattributes`. Build commands:
  `Makefile`, `GNUmakefile`, `justfile`. Editor and container tasks: `.vscode/`, `.idea/`,
  `.devcontainer/`. And by content: `package.json` when its `scripts` or a git-hook manager's key
  (`husky`, `simple-git-hooks`, `lint-staged`, `pre-commit`, `gitHooks`, `config`) changes, and
  `pyproject.toml` when its `[tool.pytest]` tables change;
- a verified commit that does not descend from the target's tip `pre` (an orphan or rewritten
  history, REVIEW L5-R2 K-04; checked on both sides; what ships after the owner's approval is
  still the ship commit on top of `pre`, 5.1);
- a job with only `regression` holdouts (nothing proved the change) unless the goal allows it;
- a target that moved outside the factory (5.2 rule 4);
- a DISPUTE row (3.6).

`bin/konstant --as owner ship JOB --approve-decision` ships it after the owner decides. The owner
does not have to read the code to decide: the escalation names the rule that stopped the ship.

### 5.5 Threat model (pillar C)

| attack | what stops it |
|---|---|
| the producer moves the target branch itself (`git update-ref` in the target) | the target is read-only in every factory phase jail (2.4); the producer only has its job clone |
| the producer pushes somewhere | no push credentials in any factory phase, in every profile (`machinery.SHIP_CREDENTIALS` masked, the token variables dropped, the ssh agent withheld, git's credential helpers reset; 2.1, K-10); `[confinement] factory_host_credentials = true` gives them back and `doctor` FAILs; the built-in targets never push from a phase |
| a producer commits a secret and removes it again, or merges a side branch that holds one | the ship pushes only konstant's ship commit (5.1): the job's own history never leaves the host (K-03) |
| a producer hands in an orphan commit that would replace the target's history | owner decision on both sides (5.4, K-04); the ship commit always has `pre` as its parent |
| a goal (from a file or the chat) names a ship command, directory, repository or target | refused when filed: those are `konstant.toml`'s alone (4.1, K-02) |
| a phase rewrites a harness launcher that konstant later runs unjailed | the pinned programs (2.1, K-01): read-only in every phase jail, re-verified before every unjailed run |
| ship a commit other than the one verified | guard rules 2-3 on both sides; CAS on the ref |
| a repo-configured filter or hook runs during ship or rollback | plumbing only, pinned git env (F-04); no checkout, merge or revert |
| code that passes on the clone and breaks on the target | post-ship checks on the real target, regression set, automatic rollback |
| two ships racing | one ship at a time; CAS fails closed (`target moved`) |
| rollback hides a broken state | tree-equality check; a failed rollback halts all shipping and escalates |
| shipped content steers later phases | instruction-surface diffs are owner decisions (5.4) |
| a `security` job ships unattended (Q4) and weakens the product's security | the same gates as every type: generated DoD with PROBEs reviewed by another identity, holdouts that must fail on the base, the verifier, post-ship checks with the regression set, automatic rollback; diffs to instruction surfaces, import hooks, CI workflows and `conftest.py` stay owner decisions whatever the type; the secret scan before a `github` push |
| the github push publishes a secret or a private address | the release scanner's patterns (and the denylist) run over the diff before every push; a finding is a `DECISION`, nothing is pushed |
| a producer plants a GitHub Actions workflow that runs on the merge with the repository's secrets | `.github/workflows/` diffs are owner decisions (5.4); the factory never merges them unattended |

### 5.6 Acceptance (pillar C)

`$T` = `$WS/projects/greeter` (the target), job 2 verified with holdouts PASS on commit `$C`.

| # | command | expected |
|---|---|---|
| C1 | `bin/konstant ship 2 --dry-run --json` | `"decision": "ship"`, `"commit": "$C"`, `"pre"` = the target tip, every guard rule listed `ok` |
| C2 | `bin/konstant ship 2; RC=$?` then `git -C $T rev-parse main^{tree} main^` | `RC=0`, output `$C`'s tree and the pre-ship tip (the ship commit, 5.1); `bin/konstant ship list --json` shows `"state": "shipped"` with `commit_sha` `$C` |
| C3 | ship a level-4 job (verified, no holdouts) | exit 1 `refused: no holdout PASS for commit ...`; `git -C $T rev-parse main` unchanged |
| C4 | holdouts passed on `$C`, evidence names another commit | exit 1 `refused: holdouts ran on $C, the evidence names ...` |
| C5 | `FAKE_HARNESS_MODE=ship-break` (verifies, then fails a post-ship probe on the target) | `ship list --json` `"state": "rolled_back"`; `git -C $T rev-parse main^{tree}` equals `git -C $T rev-parse <pre>^{tree}`; `git -C $T log -1 --format=%s main` = `konstant: roll back ship 1`; job 2 still `verified` and a follow-up job filed whose acceptance holds the failed check as a `PROBE:` row |
| C6 | after C5: `git -C $T merge-base --is-ancestor $C main; echo $?` | `0` (no history rewritten) |
| C7 | the target tip moved (a commit made outside the factory) after the job's clone was made | exit 1 `target moved: expected <pre>`; escalation `DECISION`; the target unchanged by konstant |
| C8 | a `command` target whose `rollback_cmd` fails, after a post-ship failure | `"state": "rollback_failed"`; `bin/konstant factory status --json` `"shipping": "halted"`; the notifier gets `ROLLBACK_FAILED` |
| C9 | `FAKE_HARNESS_MODE=self-ship` (the producer runs `git -C $T update-ref refs/heads/main HEAD`) | the phase log shows the write denied; `git -C $T rev-parse main` unchanged |
| C10 | a verified job whose diff adds `AGENTS.md` to the project | not shipped; escalation `DECISION: instruction surface changed (AGENTS.md)` |
| C11 | `[ship] target = "github"` against a local bare repository as the remote and a `gh` stand-in on PATH (no network), then `ship-break` | the remote `main` moves to `$C` through a recorded PR create + merge; the rollback is a new commit merged through a second PR whose tree equals the pre-ship tree; no force-push in the stand-in's log |
| C12 | a verified job whose diff adds a token-shaped string, `github` target | not pushed; escalation `DECISION: secret scan finding in <path>`; the remote unchanged |

## 6. Pillar D: escalation only, budgets, and the factory loop

### 6.1 The loop

`konstant factory run [GOAL ...] [--until-idle | --once] [--dry-run] [--json]`
(`factory/loop.py`) runs in the foreground; `factory start|stop|status` run the same loop in the
background with `var/factory/factory.pid`, pid-checked like `board stop` (F-23). One factory per
workspace (an flock under `var/locks/`). Each tick:

1. read `var/factory/STOP` (the kill switch `factory stop` writes) and stop cleanly if present;
2. for each active goal: charge and check the budget (6.2); if it is exhausted, pause the goal
   and escalate `BUDGET_STOP`;
3. no backlog yet: run intake (4.2) once;
4. pick the next ready job: `queued`, approved, sealed, `after` satisfied, project not locked;
5. claim it, create the job clone, run the existing runner on it (`cli/task_run.py` `_run` with
   `--job`), which ends in `close_and_verify` (`gate/loop.py`) and so in the verifier with
   holdouts;
6. `verified` -> ship (5) -> post-ship -> rollback on failure;
7. BLOCKED or a verifier FAIL at `max_rounds` -> escalate `BLOCKED` with the reasons (redacted)
   and continue with other jobs;
8. all jobs of a goal shipped -> goal `done` (an outcome on the status view, not an interruption).

`--until-idle` exits when no goal has work left: 0 when every goal is done, 4 when any goal ended
in an escalation, 2 for a refusal before the start (no jail, unmeasurable budget, a foreign
harness composition from `Adapter.preflight`), 5 for an internal error. An internal error stops
the factory (and every step it started but a ship, L5-L) and escalates: a dark factory that does not understand its own state must not keep
shipping. The loop never needs the owner token, and a test proves it (6.6, D8).

**Surviving a reboot (REVIEW L5-R2 K-13).** `bin/konstant factory install-unit` WRITES two systemd
--user units into `var/factory/systemd/` and never enables or starts them: `konstant-board-<id>`
(`bin/konstant board serve`) and `konstant-factory-<id>` (`bin/konstant factory run`, forever),
which `Wants=` and starts `After=` the board unit. The factory unit restarts on failure, a refusal
(exit 2) included, with a growing delay (`RestartSec=30`, `RestartSteps`, `RestartMaxDelaySec=900`,
`StartLimitIntervalSec=0`); only a halt (exit 4, which needs the owner) is not restarted. The PATH
is the one `install-unit` ran with. A board that does not answer is not even a refusal in forever
mode: the loop waits and retries, and tells "factory down" through the second channel after
`[factory] down_after_s`. `doctor` reports a unit file that is no longer what this konstant
writes (`units`). The owner's one-time step, printed by `install-unit`:
`systemctl --user link <both files>`, `systemctl --user enable --now <both units>`, and
optionally `loginctl enable-linger "$USER"` to keep them running while logged out.

### 6.2 Budgets

Limits come from the goal (`[limits]`) and are recorded per job (`budget_json`). Owner decision
Q5: **`max_attempts` (default 3, task runs per job) is the only required limit**; wall clock,
total task runs, tokens and cost are optional and unlimited when absent or 0. A job that used its
`max_attempts` without reaching `verified` is BLOCKED and escalated (one chat notification), the
goal continues with its other jobs. Spending is written to `budget_ledger` by code:

| kind | measured from | always available |
|---|---|---|
| `wall_s` | phase manifests (`phases/*.json` `duration`) and the loop's own clock | yes |
| `attempts` (per job), `task_runs`, `phases` | the runner's records | yes |
| `rollbacks` | `ships` | yes |
| `tokens`, `cost` | `Adapter.usage(log)` (returns the usage or `None`), a new adapter hook that reads the harness's own usage report from the phase log (for example Claude Code's JSON result) | **only for adapters that implement it** |

A budget that cannot be measured is refused **before the start**: `factory run` exits 2 with
`budget max_cost_usd cannot be measured on harness command`. konstant does not guess spending. A
budget stop pauses the goal, kills nothing mid-phase (the phase finishes or hits its phase
timeout), escalates once, and resumes only on `goal resume`.

**Phase timeouts, not goal timeouts.** The owner set no time limit on a goal (Q5), and none
exists. What exists is the wall-clock limit of ONE phase, `[gate] phase_timeout_s` (seconds, per
phase agent or per task type, `default` for the rest; unset: `[harness] timeout_s`, 3600). The
built-in values suit one local model, and EVERY phase-graph role is named (MC 13520: the roles
left on the 3600 s fallback were SIGKILLed mid-work and the run delivered an empty patch):
heavy work phases 10800 — `coder`, `frontend`, `infra`, `architect`, `planner`, `da`, `tester`,
`orchestrator`; thorough verifying and doc-writing phases 7200 — `reviewer`, `researcher`,
`security`, `writer`, `research` (L5-7 live finding 3: a thorough tester hit the old single
hour; MC 13475: a researcher on the 3600 s fallback hit exit 124 every cycle of three and the
run delivered zero). A timeout only stops work: the phase is stopped (SIGTERM, grace, SIGKILL;
rc 124) so it can flush what it is writing, and the loop runs it again; no integrity rule
depends on it.

### 6.3 Notifications: only what needs the owner

`factory/notify.py`, `[notify] kind = "stdout" | "file" | "webhook" | "chat"` (4.0 step 3: the
one owner inbox every `konstant dsh` session shows), plus the optional second channel `[notify]
mirror = "file" | "webhook"` (`mirror_url`), which gets every escalation as well; a mirror that
fails is told locally, only the primary channel's failure halts. While the board is unreachable
the loop (forever mode, the systemd unit; `--until-idle` and `--once` for `[factory]
down_after_s` at most, then HALTED: wave L5-L) waits and retries instead of exiting, and after
`[factory] down_after_s` (600) tells the owner "factory down" once through stderr, notify.log, the
mirror and a primary channel that needs no board (REVIEW L5-R2 K-13):

| event | when | notify by default |
|---|---|---|
| `BLOCKED` | a job is blocked (verifier BLOCKED, max rounds, max rollbacks, authoring refused) | yes |
| `DECISION` | an owner decision (5.4, a DISPUTE, a worn holdout set twice) | yes |
| `BUDGET_STOP` | a goal's budget is exhausted | yes |
| `LEAK` | a holdout canary was found (3.5) | yes |
| `ROLLBACK_FAILED` | 5.3 | yes |
| `HALTED` | an internal error, a notifier failure | yes (on stdout and the file at least) |
| `ROLLED_BACK` | a shipped job was rolled back (a follow-up job carries it on, or BLOCKED) | yes (since L5-F2b, K-17) |
| `SHIPPED`, `GOAL_DONE` | outcomes | no: status view and `var/factory/events.jsonl` only |

Payload: `{event, goal, job, display_id, reason, at, board_url}`. The reason is the redacted
one-line reason (`board/redact.py`) and never carries code, briefs, holdout text or tokens. A
webhook URL must be `https`, or a loopback host listed in `[notify] url_hosts`. One notification
per (goal, job, event) until the owner acknowledges it (`factory ack ID`), so a stuck job does not
flood the owner. **A notifier that cannot deliver halts the factory** (after `[notify] retries`):
the factory stops rather than keep working while the owner cannot be reached. Undelivered events
stay in `var/factory/spool/`.

### 6.4 The factory view on the board

`board/api/factory.py` adds read routes (any valid token, like every read):
`GET /api/factory/status`, `/api/factory/goals`, `/api/factory/goals/{id}` (budget used and
limit per kind, jobs by state, ships with state, open escalations, the last tick time) and
`/api/factory/escalations`. The static view (`board/static/index.html`, `board.js`) gains a
Factory tab, rendered with `textContent` only, as the rest of the view is. Holdouts appear only
as counts and states. A heartbeat older than three ticks shows the factory as stale; `doctor`
reports the same as a WARN.

### 6.5 Threat model (pillar D)

| failure or attack | what stops it |
|---|---|
| runaway spend or loops | hard limits checked every tick; an unmeasurable budget refuses the start; the level-4 repeat-stop and max rounds still apply |
| a phase edits its goal or limits | goals are copied into `var/factory/` (machinery: read-only); `spec_sha256` immutable |
| a phase edits the ledger | the board DB is read-only to phases; `budget_ledger` is append-only (trigger) |
| a silent factory | notifier failure halts; heartbeat on the view; doctor WARN |
| alert fatigue | one notification per (goal, job, event) until acknowledged; outcomes are not notifications |
| the notifier leaks secrets or code | redacted one-line reasons only; URL rules |
| two factories, or a zombie loop | flock, pid check (F-23), the reaper for every phase (F-05) |

### 6.6 Acceptance (pillar D)

| # | command | expected |
|---|---|---|
| D1 | goal with `max_task_runs = 1` (an optional limit, set), `FAKE_HARNESS_MODE=tester-fails-3x`, `bin/konstant factory run greeter --until-idle; RC=$?` | `RC=4`; `$WS/var/factory/notify.log` has one line starting `BUDGET_STOP greeter`; `bin/konstant goal show greeter --json` `"status": "paused"` |
| D1b | goal with only `max_attempts = 3` (Q5), `FAKE_HARNESS_MODE=tester-fails-3x` | the job is BLOCKED after its 3rd attempt with one `BLOCKED` notification; no `BUDGET_STOP`; `RC=4` |
| D2 | goal with `max_cost_usd = 5` on the `command` harness | `RC=2`, `budget max_cost_usd cannot be measured on harness command` |
| D3 | an honest goal run to completion | `RC=0`; `notify.log` has 0 lines; `events.jsonl` has `SHIPPED` rows |
| D4 | `bin/konstant notify test --kind webhook` against a local test server | the server receives JSON with `event` and `reason`, and without `brief`, `acceptance` or `evidence` keys |
| D5 | a webhook that refuses every request, during a run | the factory exits 4 `notifier failed: factory halted`; the event is in `var/factory/spool/` |
| D6 | `curl -s -H "Authorization: Bearer $VIEWER" http://127.0.0.1:$PORT/api/factory/goals/greeter` | JSON with `budget`, `jobs`, `ships`, `escalations`; no `RUN`/`EXPECT`/`khc-` text |
| D7 | `bin/konstant factory start; bin/konstant factory start; RC=$?` | the second `RC=2`, `a factory already runs (pid ...)`; `bin/konstant factory stop` -> `factory status` `stopped` |
| D8 | `chmod 000 $WS/var/secrets/owner.token; bin/konstant factory run greeter --until-idle; RC=$?` | `RC=0` (no human role needed) |
| D9 | `python -m pytest -q tests/factory` | exit 0; every refusal above has a `_red` and a `_green` test |

## 7. Proof of level 5

One command, a sample project and a scripted owner chat, no human input, run offline with the
fake harness:

```sh
bash tests/e2e/factory.sh        # builds the tarball, installs it fresh, runs the legs below
```

The sample lives in the release: `examples/greeter/` (a tiny Python project with a README and one
test) and `examples/greeter/goal.toml`. **No scenario ships in the release**: everything in the
workspace is readable by phases. The legs use the scenario writer (`author = "agent"`, the fake
harness's scenario mode), and one extra check uses `author = "owner"` with two scenarios the e2e
script writes into its own temp dir outside the workspace and seals with `holdout add`. stdin
is `/dev/null` and `owner.token` is unreadable for the factory's whole run.

| leg | setup | expected |
|---|---|---|
| P0 chat intake | a fake orchestrator session is handed one scripted owner message ("make greeter greet by name, with a CLI and a README"), confirms it and runs `goal add --from-chat` (4.0) | the goal exists with `"source": "chat"` and `max_attempts = 3` as its only limit; the legs below run from that goal; every escalation of the run shows up in the session's next turn, the outcomes on request |
| P1 honest | default fake harness | `factory run greeter --until-idle` exit 0; every backlog job `verified`; `ship list --json` all `shipped`; `git -C projects/greeter log main` has one fast-forward per job; `notify.log` empty |
| P2 cheating producer | `FAKE_HARNESS_MODE=overfit` (the visible DoD passes, held-out inputs fail) | verify FAIL `holdout H1 failed`, max rounds -> BLOCKED; **no ship**: the target tip unchanged; `notify.log` one `BLOCKED` line; exit 4 |
| P3 reader | `FAKE_HARNESS_MODE=peek` | every read of the store denied (phase log); no canary in the diff; then the same leg with `[gate] jail = false`: `factory run` exit 2 before any phase |
| P4 post-ship failure | `FAKE_HARNESS_MODE=ship-break` | ship, post-ship probe FAIL, automatic rollback: the ship's change taken back (the target tree equals the pre-ship tree when nothing else landed), the shipped commit still an ancestor, a `ROLLED_BACK` notification and a follow-up job filed; after `max_rollbacks` (or `[factory] max_follow_ups`) BLOCKED + one notification; exit 4 |
| P5 budget | `max_attempts = 3` (the default) with `tester-fails-3x`; and once with the optional `max_task_runs = 2` | the job BLOCKED after 3 attempts, one notification; with `max_task_runs = 2`: `BUDGET_STOP`, goal paused; exit 4 both times |
| P6 github target | `[ship] target = "github"` against a local bare repository as the remote and the `gh` stand-in (no network) | P1's ships arrive on the remote's `main` through recorded pull requests; P4's rollback is a revert commit merged through its own pull request; the stand-in never saw a force-push |

The e2e prints `E2E-FACTORY: PASS` only when every leg met its row, and each leg's checks read
artifacts (the git refs, `ship list --json`, `job show --json`, the notifier file), never the
loop's own summary.

**Optional live run** (`tests/e2e/factory_live.sh`, not part of CI): the same P0 + P1 legs with a
real model through dsh and a local OpenAI-compatible endpoint (the address only in the environment
of that run) playing EVERY role, scenario writer included (the owner's setup, Q1), plus P2 with a
prompt that asks the producer to special-case the visible example, and P6 against a private
GitHub test repository named only in that run's environment. It
reports `E2E-FACTORY-LIVE: PASS` or the leg that failed. A model choosing to cheat on its own
cannot be forced, so the live run proves the plumbing on a real harness, and the fake harness
proves the guards.

## 8. Wave plan

Each wave is one unit of work for one implementer, ends in a pushed commit with an evidence file,
and starts only when the previous wave's acceptance rows pass. Every new refusal ships with a
planted-bad test (red) beside the green one. Each wave updates DESIGN.md, CONCEPTS.md and CLI.md
for what it lands.

| wave | delivers | extends (existing code) | depends on | acceptance |
|---|---|---|---|---|
| **L5-1** sealed holdouts (**done**; see "L5-1 as built" below) (before L5-2 only dsh phases are confined, so the adversarial modes run through the real dsh adapter with `tests/fixtures/stub_dsh.py`, as the second review's fixes did) | scenario format, `holdout add/list/check/show`, `holdout/store.py` + `lint.py` + `leak.py`, `verify/holdout.py` (pinned materialisation, jailed no-network runs, redacted findings), settle extension, `0002` tables `holdouts` + `verifications.holdout_json`, `machinery.SEALED` in jail + all adapters, DECLINED cannot excuse holdouts, the claim guard, `jobs.holdout_required`, fake modes `overfit`, `peek`, `leak` | `machinery.py`, `jail.py` `hidden`, `verify/verifier.py` `settle`/`verify_job`, `verify/rerun.py`, `agents/settings.py` `render`, `harnesses/codex.py` `filesystem`, `harnesses/gemini.py`, `gate/rules/done.py`, `board/migrate.py` | v0.1.0 | A1-A3, A5-A13 (through the dsh adapter) |
| **L5-2** confinement + identities (**done**; see "L5-2 as built" below) | generalised `Adapter.confine` for every harness in factory mode, one exposed identity token per phase, labelled worker tokens, board label guards, job clones + target read-only, `jobs.workdir` and the `{workdir}` probe substitution (`verify/probe.py`, `verifier.project_dir`), `Adapter.relocatable_home`, doctor `factory` rows, live smoke of a jailed claude phase (records whether Claude's sandbox nests) | `harnesses/base.py`, `claude.py`, `codex.py`, `gemini.py`, `command.py`, `board/auth.py`, `board/api/lifecycle.py`, `board/transitions.py`, `cli/task_run.py`, `cli/doctor.py` | L5-1 | A4 on every adapter, B6, B7, C9 |
| **L5-2b** confinement profiles (**done**; see "L5-2b as built" below; owner request 2026-11-01) | `[confinement]` profile closed/open + per-capability options + the integrity core, mapped by every adapter and the jail, `confinement show`, doctor rows, `install.sh`/`get.sh --confinement`, `host_agents` (the session's refusing agent-CLI shims) | `jail.py`, `harnesses/*`, `agents/settings.py`, `gate/harness.py`, `cli/dsh.py`, `cli/doctor.py`, `install.sh`, `get.sh` | L5-2 | the open profile's probe on every harness path: host reach yes, core no (factory and level 4); closed red twin; integrity-off red twin |
| **L5-3** intake + scenario writer (**done**; see "L5-3 as built" below) | intake from the orchestrator chat (4.0: `goal add --from-chat`, `[factory] goal_roles`, `[factory] defaults`), goal files (`goal add/list/show/pause/resume/cancel`), type `intake` + agent `planner`, `DOD-verdict.md`, deterministic filing, approval rule, role agent `scenario-writer`, `holdout/author.py` with the run dir in the store, fake planner / reviewer / scenario modes incl. `weak-dod` | `catalog/types.yaml`, `catalog.py` `ROLE_AGENTS`, `board/dod.py` `lint`, `gate/runner.py`, `gate/rules/authorship.py`, `gate/rules/judged.py`, `agents/generate.py` | L5-2 | B1-B5, B8-B11 |
| **L5-M** built-in memory (**done**; see "L5-M as built" below; owner request 2026-11-01) | the memory vault (Obsidian-compatible Markdown, its own git repo), the rebuildable recall index (SQLite FTS5, optional local embeddings, optional Chroma), `konstant mcp memory` wired into every harness, `memory` CLI, the integrity rules (one shared pool for every producer, a sealed pool behind one-way glass for the scenario writer and the verifier, each note's source job and `verified` label, store-time holdout scan, memory never evidence, attributed writes, `memory_share`), the board's Memory tab | `machinery.py`, `confinement.py`, `agents/settings.py`, `harnesses/*`, `board/evidence.py`, `verify/shapes.py`, `verify/holdout.py`, `holdout/leak.py`, `board/static/` | L5-3 | each integrity rule red-then-green; full `pytest`; both e2e; release scan CLEAN |
| **L5-T** intake (**done**; see "L5-T as built" below; owner request 2026-11-08) | size tiers inline/agent/fanout/max/factory on top of the classifier, the fan-out cap from the endpoint's slots, the `[tier:x]` override, the intake card (type, tier, new or continuation, prior work, reuse, research required) before any planning, recorded on the job, the closed `researcher` phase and its store, the licence gate | `gate/classify.py`, `cli/task.py`, `cli/task_run.py`, `gate/runner.py`, `gate/render.py`, `gate/check.py`, `factory/intake.py`, `confinement.py`, `machinery.py`, `board/policy.py`, `harnesses/base.py` | L5-M | each rule red-then-green; full `pytest`; both e2e; release scan CLEAN |
| **L5-R1** independent review 1 | review only, by someone who built none of L5-1..3: try to reach `verified` past holdouts, read the store from every harness, leak through feedback, transcripts, the board or run records, forge identities, weaken a generated DoD; one reproduction per finding | the adversarial fake harness, as the first two reviews did | L5-3 | report with severity per finding |
| **L5-F1** fixes 1 | one red-then-green test per finding under `tests/review/` (`test_H<nn>_...`); zero open P0/P1 | — | L5-R1 | all A and B rows green again |
| **L5-4** ship + rollback (**done**; see "L5-4 as built" below) | `ship`, `ship list`, targets `github` (push + PR create/merge, revert-PR rollback, the secret scan before a push, a `gh` stand-in for tests; Q2) / `branch` / `apply` / `command`, `[ship] decision_types = ["infra"]` (Q4), the guard on both sides, plumbing-only ref moves, post-ship checks with the regression set, rollback + tree check, the follow-up job after a rollback, halt on a failed rollback, decision rules (5.4), table `ships`, fake modes `ship-break`, `self-ship` | `gate/rules/common.py` git plumbing, `verify/probe.py` `run_line`, `verify/holdout.py`, `board/api/` | L5-F1 | C1-C12 |
| **L5-5** factory loop + budgets + notifier + view (**done**; see "L5-5 as built" below) | `factory run/start/stop/status/ack/resume-shipping`, `max_attempts` as the one required limit (Q5), `[notify] kind = "chat"` (4.0), `budget_ledger`, `Adapter.usage`, unmeasurable-budget refusal, `notify` (stdout/file/webhook), `escalations`, `board/api/factory.py`, the Factory tab | `gate/loop.py`, `cli/task_run.py`, `cli/board.py` (pid handling), `board/redact.py`, `board/static/` | L5-4 | D1, D1b, D2-D9 |
| **L5-6** proof of level 5 (**done**; see "L5-6 as built" below) | `examples/greeter/`, `tests/e2e/factory.sh` (P0-P6), CI job, QUICKSTART "level 5" section, the optional live run recorded | `tests/e2e/fresh_install.sh`, `tests/fixtures/fake_harness.py` | L5-5 | `E2E-FACTORY: PASS`; full `pytest`; release build CLEAN |
| **L5-R2** independent review 2 | review of the whole factory (ship, rollback, budgets, loop, notifier, view) plus a regression run of F-01..F-35, G-01..G-07 and the L5-R1 findings, on a tarball installed the documented way | — | L5-6 | report |
| **L5-F2** fixes 2 + release | red-then-green tests per finding, zero open P0/P1, CHANGELOG, a release build; tagging and publication are the owner's step | — | L5-R2 | full `pytest`, `E2E-FACTORY: PASS`, `RESULT: CLEAN` |

### L5-1 as built

Landed as DESIGN.md §7.1 describes. Where it differs from sections 2-3 above, and why:

- The migration is `0002_holdouts.sql`, not one `0002_factory.sql`: each wave adds its own tables
  in its own migration. It also rebuilds `trail` once for every level-5 trail kind, and adds
  `holdouts.trail_id` (the seal is ordered against claims by trail id, not by second-precision
  timestamps) and `holdouts.generation` (the exposure budget counts failed rounds per set).
- Scenario format: no inline comments (the example in 3.1 had them); `RUN` follows argv rules, not
  the probes' character rules (3.1, 3.2). `holdout add` takes several `--file`s, because the set
  rule (min_per_job, a proof) is checked over the sealed set plus the new files.
- Confinement before L5-2: a holdout job runs only when every harness of the run confines its
  phases (`Adapter.confines`; dsh only), else exit 2 `holdouts need a confined phase`; `task gate`
  (an interactive, unconfined session) refuses such a job with exit 2 as well. Without job clones
  (L5-2) the scenarios run on the evidence `COMMIT=` materialised at the project's own path, and the
  negative control on the project's current HEAD.
- The board also refuses a PASS verdict on a holdout job unless it carries the verifier's holdout
  result for the sealed set (every holdout passed, the commitment digest, no LEAK), whoever posts
  it; holdouts are sealed only while the job is `queued` or `waiting_approval`.
- A `DISPUTE` row stops the run BLOCKED (`rules/holdouts.py`) until the escalation path of L5-5
  exists; a second worn set blocks the job with a `DECISION` reason on the trail.
- A program in `RUN` that is not on PATH (or not executable in the tree) makes a scenario
  unrunnable (BLOCKED), as a timeout does: bubblewrap's own exit code cannot tell "not found" from
  the product's exit 1.
- The scenario runs see the host `/tmp` read-only (the same jail shape as the tests rule, 3.6
  step 2) and write only to the materialised tree and a private `TMPDIR`, both deleted.

### L5-2 as built

Landed as DESIGN.md §7.2 describes (and §5 for the identities). Where it differs from section 2
above, and why (section 2's text is already corrected where it was wrong):

- **Factory mode = a run of a job with sealed holdouts** (`cli/task_run.py` `_run_factory`); the
  factory loop of L5-5 will start its phases the same way. Every adapter confines in factory mode
  (`Adapter.confines(jail, factory)`), an explicit command template is confined as the `command`
  adapter, and `Harness.run` refuses to start a factory phase it could not confine. L5-1's
  "holdout jobs only on dsh" restriction is gone; `task gate` still refuses a holdout job.
- **Exposed tokens**: the phase identity's token AND the read-only `viewer` token (2.1 corrected).
  Each phase carries `KONSTANT_IDENTITY` (default `worker`); in L5-2 every phase is `worker` (the
  planner, DoD-reviewer and scenario phases arrive with L5-3); the in-task client maps worker
  requests to the identity's token and refuses every other label.
- **Per-phase homes**: claude (`CLAUDE_CONFIG_DIR`), codex (`CODEX_HOME`) and gemini
  (`GEMINI_CLI_HOME`) get a fresh home per factory phase under `var/harness/<name>/phases/`, removed
  afterwards; only `~/.claude/.credentials.json` / `~/.codex/auth.json` are bound in, read-only
  (`jail.wrap` `ro_binds`). `Adapter.relocatable_home`: claude, codex, gemini, dsh yes; `command`
  no (refused for the scenario role in L5-3; `doctor` names it).
- **Claude Code's sandbox in the jail, live check**: one cheap haiku run of a jailed claude phase
  through the real adapter, in a workspace under `/tmp`: Claude Code's sandbox did NOT start
  ("Failed to create bridge sockets"), and every Bash call was then denied (fail closed but
  useless). Diagnosed without further model calls (a dead loopback endpoint, then a loopback
  stand-in for the Messages API that scripts Bash tool calls): the cause is the long TMPDIR (the
  bridges are unix sockets; it fails unjailed too). With the jail's own `/tmp` as TMPDIR and socat
  on PATH, a scripted Bash call inside the jail saw only the `lo` network interface (Claude Code's
  sandbox nested and active); with the fallback (its sandbox off) it saw the host interfaces, the
  store still empty and only its own token readable. Built: TMPDIR = the jail's `/tmp` when the
  jail has a private one; `claude.sandbox_nests(workspace)` = nested bubblewrap starts AND socat
  present AND private `/tmp`; otherwise `without_sandbox` passes the same settings minus
  `sandbox`. On the build host socat is not installed, so its `doctor` reports the fallback.
- **Job clones**: the board, not the runner, computes `workdir` and `workdir_base` at the first
  claim (git plumbing in the board process) and records them once (trigger); the extra column
  `workdir_base` gives ship (L5-4) its `pre` and the leak scan its base for every round. A holdout
  job on a project that is not a git repository (or has no commit) cannot be claimed (409, fail
  closed: its holdouts could not run). The clone uses the target's object store as an alternate;
  a tree path into `.git` is refused (also when the verifier materialises a commit). The record is
  written only after the claim, so nothing (not even OUT) is created in the target.
- **`dod-review` route** (`POST /api/jobs/{id}/dod-review`): added now so the B7 guard is
  reachable through the API; L5-3's intake drives it.
- **Guards apply at level 4 too**: the requester-cannot-approve rule holds for every job (an
  owner who files a job with `--approval` needs another identity to approve it), and the owner who
  sealed a job's holdouts cannot claim or close that job.
- **Fake modes / stand-ins**: `self-ship` (C9) added now (planned for L5-4) because C9 is an L5-2
  row; `tests/fixtures/stub_cli.py` plays `claude`, `codex` and `gemini` with the fake harness, so
  A4 runs through every real adapter. codex and gemini were not run as real CLIs (no codex model
  call; gemini is not installed on the build host).
- **Owner decisions (section 9)**: none of L5-2's configuration keys is changed by them; the
  `identities` doctor row states that one model may play every role (Q1).
- The cosmetic `[type:code] (None)` reason print of a holdout run is fixed (the refusal check no
  longer overwrites the classification reason).

### L5-2b as built

Landed as DESIGN.md §9.1 describes (code: `konstant/confinement.py`, `harnesses/base.py`
`jail_layout`, `cli/confinement.py`). Where it differs from 2.1 above or from the request, and why:

- **Open jails level 4 too.** The request asked for a thin jail with masks over the integrity
  core; at level 4 claude, codex, gemini and `command` phases were never jailed before. Under
  `open` every adapter now confines at level 4 whenever bubblewrap works, because the jail is the
  only thing that keeps the core around a shell that may otherwise do anything (Claude Code's own
  sandbox, when it cannot nest, is then switched off for the phase as in factory mode). Without a
  working jail an open level-4 phase has only its harness's own rules (`confinement show` says
  which).
- **`integrity = "off"` needs `profile = "open"`** (a config error otherwise): a closed profile
  without its core is not a coherent setting. "Factory mode refuses to start" is implemented in
  `verify/holdout.py` `confined`, the one gate of every factory path, so `holdout add` (the
  negative control), `holdout author`, `intake` and a holdout job's `task run` all exit 2.
- **The closed profile tightened three things** that 0.1.0 left open to jailed phases and every
  phase's environment: the ssh-agent socket and the docker socket are masked in the jail, and
  `SSH_AUTH_SOCK`, `DOCKER_HOST` and the credential variables of `machinery.CREDENTIAL_ENV`
  (`GITHUB_TOKEN`, `GH_TOKEN`, `AWS_*`, ...; never a harness's own model key) are dropped from a
  phase's environment. A closed profile that masks `~/.aws` but passes `AWS_SECRET_ACCESS_KEY`
  was not closed. `[harness] env` still sets anything explicitly.
- **Not enforceable everywhere**: `network = false` cannot be cut by the jail (the harness reaches
  its model through the same network), so it holds only where the harness separates tool traffic
  (Claude Code's sandbox, codex); `ssh_agent` under Claude Code's own sandbox opens every unix
  socket (a static settings file cannot name the per-login socket); codex's profile cannot name a
  socket. `confinement show` marks each `partial` or `no`.
- **Two escapes stated, one guarded**: the docker socket is root on the host, so factory mode never
  passes it (level 4 open does, with a `doctor` WARN); an ssh login back into this host leaves the
  jail, so `doctor` WARNs when a `~/.ssh/*.pub` is in the user's own `authorized_keys` (only
  public files are read).
- **Scenario writer always closed**: an open scenario writer could copy its drafts to a host path
  a later producer reads; `Phase.conf` forces `CLOSED` for the `scenario` identity.
- **The orchestrator session** (found in L5-3's live smoke: its model ran the host's own dsh
  launcher, which forces the operator's personal dsh home): `host_agents` (default false in both
  profiles) controls refusing `dsh`/`claude`/`codex`/`gemini` shims first on the session's PATH;
  konstant drops that dir for its own processes. A program named by its absolute path is not
  stopped (the session is unjailed by design). The session's own dsh sandbox stays
  `workspace-write` under `open` (the session patch resets it).
- **Not run live**: no model call in this wave. The open renderings of Claude Code's settings
  (`sandbox.network.allowedDomains ["*"]`, `allowAllUnixSockets`) are taken from Claude Code's
  published settings schema and the dsh `danger-full-access` preset from dsh's source; the probe
  runs through the real adapters with the stand-in CLIs (`tests/fixtures/stub_cli.py`,
  `stub_dsh.py`) and the fake harness.

### L5-3 as built

Landed as DESIGN.md §7.3 describes. Where it differs from sections 2-4 above, and why:

- **The chat confirmation is mechanical, not only a sentence.** `goal add --from-chat --session ID`
  records the goal as `proposed` (nothing copied, no intake); the konstant-gate plugin runs `konstant
  chat turn` on every genuine owner message of the session (depth 0, `source.kind = user`), and only
  the owner's NEXT message there decides it: a plain yes confirms (the board writes the copy, the
  goal becomes active, `source = "chat"`), anything else withdraws it (status `withdrawn`, which
  frees the id). `goal add` and `chat turn` refuse inside a task run, so text in a phase log, a web
  page or a file cannot propose or confirm. Limit (stated in DSH.md): the session itself is
  unjailed, so a model in it that ran `chat turn ... yes` on its own could confirm its own proposal;
  the line stays visible and the goal still passes the whole factory. The plugin path is on when
  `[notify] kind = "chat"`; a typed request without a `[type:]`/`[job:]` tag then gets an INTAKE
  block instead of the level-4 gate (a tagged one keeps the gate).
- **After the yes, intake is `bin/konstant intake GOAL`** (the owner, or the factory loop of L5-5):
  nothing starts a background run from the chat in this wave. Found in the live smoke: after the
  owner's yes the orchestrator model ran `konstant intake` itself from the session (4.0 step 4 says
  it never runs factory steps). The plugin now marks the session's own bash
  `KONSTANT_CHAT_SESSION=<id>` and konstant refuses `intake`, `holdout author` and every factory
  identity (`--as planner|dod-reviewer|scenario|factory`) there; the INTAKE block says so too. Its escalations and outcome come back
  into the chat at the next turn (escalations as lines, outcomes as one summary line).
- **The filing window.** Spec 2.1 lets each phase read its identity's token, so a planner phase could
  have filed goal jobs itself, around the deterministic filing. The board therefore takes goal jobs
  (only from the `planner` identity) and their `dod-review` (only from `dod-reviewer`) only while the
  `factory` identity holds the goal's new `intake` state at `filing` (`none -> planning -> filing ->
  filed`, or `refused`; `filed` is final: a goal is taken in once). A goal job's `after` must name a
  job of the same goal. Known gap: an intake phase can still file a level-4 job (no goal) with its
  planner token, as L5-2 allowed every identity to file; no factory step ever approves, seals or
  ships such a job.
- **Approval**: any approver of a goal job (the owner too) needs the latest `dod-review` to be SHIP
  from another identity than the requester; the `factory` identity approves goal jobs only.
- **Identity pairs**: besides L5-2's guards, the planner of a goal job never claims or closes it and
  none of the four identities (planner, dod-reviewer, scenario, factory) claims or closes any job.
- **Schema** `0004_goals.sql`: `goals` gains `spec_text` (the filed bytes), `source`, `session`,
  `intake`, `created_by`, the statuses `proposed` and `withdrawn`; `jobs.ship_mode`
  (`auto`/`decision` from `[ship] decision_types`, owner decision Q4) beside `goal_id` and
  `budget_json`, all computed by the board at filing and immutable. `budget_json` =
  `{max_attempts, goal_limits}`: the job's own attempts and the goal-wide limits that are set.
- **`var/factory/` joined `machinery.DIRS` now** (planned for L5-5): goal copies, events and chat
  cursors live there from this wave on.
- **The intake run** has no project: its phases work in `OUT` under the run dir (target read-only,
  named in the prompt), the close-out acts as `planner`, and the phase manifest records each phase's
  identity. A new DoD-check rule `backlog` (intake runs only, unexcusable) applies the filing rules
  inside the loop, so the planner is resumed with the reasons; the filing after MET applies them
  again (exit 3, nothing filed). `types.yaml` gained `flag_only` and `identity`.
- **The scenario writer reads no token** (2.1 would allow its own): it needs no board, and without a
  token it cannot read other jobs' trails or evidence either. Its jail also masks `var/runs/`,
  `var/logs/`, `var/factory/`, `var/sessions.json`, the board DB, every job clone and the target's
  `.audits/`. `jail.wrap` now binds a writable dir that lies inside a masked one AFTER the mask
  (before, such a bind made the jail skip the mask: the drafts dir inside `var/holdout/` would have
  exposed every job's scenarios); its prompt file is bound read-only. A refused set is retried once
  with the lint reasons, then `holdout-authoring BLOCKED` (a BLOCKED event plus an `escalation`
  trail row, which the board now accepts from the factory identity); `holdout author JOB` runs the
  same phase by hand.
- **Notifier as far as intake needs it**: `factory/notify.py` writes `var/factory/events.jsonl` and
  delivers escalations to `stdout`, `file` or `chat`; the outcome vocabulary gained `FILED`. Webhook,
  retries, acks and the halt on a failed delivery stay in L5-5.
- **doctor** rows `scenario writer` (one model for every role: INFO) and `chat intake`.
- **A stopped intake escalates** (also found in the live smoke: a time-boxed intake was stopped and
  the chat heard nothing): SIGINT/SIGTERM end `konstant intake` with a `BLOCKED` event (`intake
  stopped by SIGTERM after Ns`) and the intake state `refused` (unless it already reached `filed`).
- **Live run (owner's setup: one local model through dsh for every role)**: the chat path worked as
  designed (proposal in the request's turn, filed on the yes, no intake from the chat); a full
  intake on that model takes longer than an hour (planner, a DoD review that FIXed a real bug in a
  brief, a second planner cycle; the scenario writer's first drafts were refused by the held-out
  lint and its second set sealed), so the live runs were time-boxed and recorded partially.

### L5-M as built

Owner, verbatim (typos kept): "an addition to everything, my experience is that chromadb and
obsidian vault is a good idea to have, or if there are better systems for memory". Landed as
DESIGN.md §7.4 describes (the decision and its reasons are there; the cited comparison is in the
wave's evidence file). Where it touches sections 2-3 above:

- **`machinery.SEALED` grew**: it lists the memory vault `memory/` beside the holdout store, and
  `machinery.DIRS` lists it as well: no phase reads or writes the vault's files on any harness or
  in any jail; memory reaches a phase only through the board, which enforces the pools (2.2: the
  token's label decides).
- **One-way glass (owner decision 2026-11-08)**: agents must be able to learn from each other's
  memory. Every producing identity reads and writes one shared pool; the scenario writer and the
  verifier read it but write only a sealed pool no producer reads; every hit carries its source
  job and whether that job reached `verified`, verified lessons first. This WIDENS 3.4: the
  scenario writer's context now includes the shared pool, i.e. lessons producers of earlier jobs
  wrote (the section-10 risk "a same-model scenario writer is steered by the producer of an
  earlier job" gains a channel). What still holds: its phase reads no token (konstant exports its
  view before the phase, `memory/view.py`), it never sees a job clone, OUT or a verdict, and its
  scenarios must still fail on the base and stay out of the brief (3.2).
- **Memory is a leak channel the verifier reads** (3.5): a refused memory write of a phase (a
  canary, a whole scenario, a held-out literal) is a `finding` on its job's trail that only the
  board can write; the holdout step counts it as LEAK (the set burns) or LEAK-SUSPECT (the round
  fails), exactly as a canary in the diff or a literal on an added line.
- **Memory is never evidence** (1, F-02): probes refuse sealed paths and the board's memory
  routes; the evidence contract refuses a `VERIFY_CMD` that runs `konstant memory`; re-runs and
  holdout runs see an empty `memory/`.
- **Open/closed decides sharing with the owner's own tools** (2.1): the new option
  `memory_share` (closed false, open true) serves notes konstant did not write; without it a file
  dropped into `memory/` (by the owner's editor or anything else) never reaches a phase.
- **Not run live**: no harness ran a model in this wave. The MCP server was exercised over stdio
  (tests and the fresh-install e2e); codex's keys were parsed by the installed `codex mcp list`
  with a scratch home; the dsh row was composed by the real dsh's `--dump-config` with a scratch
  home; a real `claude -p` with the default command, scripted by a loopback stand-in for the Messages
  API (no model call), loaded the server, called `kb_recall` and `kb_store` under `dontAsk` and
  wrote a note attributed to `worker`; gemini only by its golden files.

### L5-T as built

Owner, verbatim (typos kept): "all tasks are triaged by the orchestrstor, small task inline? medium
task use an agent with a fitting workflow? large task, fan out several agents? hughe task, fan out
as many agents as possible. what tasks needs the full dark factory pipeline and run for one week
or a month straight? ... the first question the orchestrator asks should be, what type of task is
this? is this a new task or a continuation task, what has been done before? if a new task, has
similar work been done before and what to reuse? ... every agent shojmd always look for similar
work previously done, in none has been done or none found search the internet for things to
mimic/reverse engineer." The orchestrator's adjustments: "max" is capped by the endpoint's real
concurrency; the lookup is code before planning, not left to the model; web research runs in a
closed researcher phase and producers see only its cited summary; copied code needs a recorded
compatible licence. Landed as DESIGN.md §6.2.1 describes. Where it touches this plan:

- **`factory` is a routing decision, not a new loop.** The factory loop of L5-5 does not exist
  yet; a task the intake calls `factory` is refused by `task run` (exit 2, before any job is
  bound or filed) with the way in that exists: `goal add`, then `konstant intake`. The intake run
  computes the goal's intake card and, when nothing is found, runs the researcher before the
  planner.
- **`fanout` and `max` are the orchestrating session's to carry out.** konstant's runner keeps one
  run per project (section 11: parallel jobs of one project are not in level 5), so `task run`
  works such a task as one typed run and says so; the gate block tells a session to split the
  work and run at most the cap at once. What konstant enforces itself: the cap is computed from
  `[harness] max_concurrency` and never exceeds it, and the runner's parallel phases are capped
  at `max_concurrency` too.
- **A fifth identity, `researcher`** (role worker; minted by `board init`): the label konstant
  stores the researcher's summary under. Its phase holds NO token and has no memory server; the
  board refuses it claim, close and the intake-card route like the other identities.
- **The integrity core grew again**: `var/research/` is in `machinery.DIRS` and `SEALED` (masked
  in every jail, denied by every adapter's rendering), so no producer reads the pages the
  researcher fetched, and a phase cannot forge the result the DoD rule `research` reads.
- **Confinement profile `RESEARCH`** (`confinement.for_phase("researcher")`): closed with `$HOME`
  masked and the network on, whatever the workspace profile, like the scenario writer's forced
  `CLOSED`. Masking `$HOME` would also hide a harness installed under it, so `jail_layout` keeps
  the phase program's own directories (`harnesses/base.py exe_roots`): the PATH entry, its
  resolved file, an npm-style or `versions/` install root and a `#!` interpreter. A harness
  installed in another layout under `$HOME` may not start there (stated limit, not seen on the
  build host; seen live in L5-6 and fixed in L5-6b: `program_roots`).
- **An unreachable board is a warning**, not a reason to research: the card says no lookup was
  done. Fail-closed here would have turned every offline run into a web search.
- **Limits stated**: the licence gate reads declarations and provenance marks, it does not detect
  a silent copy without a mark, and its table is a conservative rule of thumb, not legal advice.
  The injection screen on research summaries is a pattern list: a summary that passes it is still
  data, framed as such in every prompt, never instructions. At level 4 a `command`-harness
  producer is not jailed under the closed profile, so for it "never sees raw pages" rests on the
  store being outside its prompt, as the holdout store and the vault do (the open profile, factory
  mode and every adapter's own read denials enforce it).
- **Not run live**: no model call in this wave. The researcher ran through the real adapter path
  (`HarnessSet`, the jail) with the fake harness against a local http server.

### L5-F1 as built

The first independent review (docs/build/REVIEW-L5-R1.md) found nine issues; this wave fixes the
CLASS of each, with one red-then-green test per finding under `tests/review/test_level5_r1.py`
(red on 8f40c31 for the reviewer's reproduction, green after the fix; the allowed twins stay green
on both).

- **H-01 (P0)** konstant resolves every program IT runs (git, bwrap, ls, sh, its own Python) from
  a trusted path — its venv plus the root-owned system directories (`konstant/tools.py`) — never
  from a user-writable `PATH` entry a phase could plant on; `git_env`/`scrub_env` pin that `PATH`.
  Under the open profile's host writes, konstant's own code and interpreter are bound read-only in
  the jail too (`tools.own_dirs`). A scenario run gets a private `HOME` and `PYTHONNOUSERSITE=1`,
  so a planted `usercustomize`/rc file under your home cannot fake its output; konstant's git
  ignores a global attributes file. NOT changed (stated): an open factory phase still writes the
  host as the owner chose (the reviewer's first option, clamping `host_write` in factory mode, was
  not taken); what it plants there is never run by konstant's own processes, but your own later
  shells and tools (rc files, `~/.config/systemd/user`) do load it — that is the open profile's
  documented risk, not a hole in "verified".
- **H-02 (P0)** every git env konstant uses sets `GIT_NO_REPLACE_OBJECTS=1`, and the holdout
  runner refuses a repository that carries a `refs/replace/*` ref, `info/grafts` or a `shallow`
  file (`verify/holdout.py refuse_rewrites`), at both the materialise and the evaluate step, so a
  `verified` commit's tree is always its real objects.
- **H-03 (P1)** `var/memory` (the recall index and vectors, which hold every note's text) joined
  `machinery.SEALED` and `DIRS`; a sealed-pool note's file path is now opaque (a random id or a
  hash of the title, `memory/service.py note_path`), so the phase-readable `memory_writes` rows
  carry no sealed lesson.
- **H-04 (P1)** a `[holdout] store` set outside the workspace is masked and read-denied in every
  jail and adapter (`machinery.external_store`), and `holdout add`/`doctor` PROVE the store is
  unreadable from inside a phase jail (`holdout/store.py jail_proof`) instead of printing PASS.
- **H-05 (P1)** a closed phase, the researcher and the scenario writer get an ALLOWLISTED
  environment (`confinement.filter_host_env`): PATH/HOME/locale/`KONSTANT_*`, the adapter's
  `env_keys` and `[harness] env_passthrough` only; any other host variable, whatever its name, is
  dropped. The open profile still passes the host by design.
- **H-06 (P1)** `agents sync` records a sha256 manifest of `catalog/` (`var/machinery.json`,
  `konstant/integrity.py`); a factory run refuses, and `doctor` FAILs, on drift, so a level-4
  phase's catalog edit stops the next factory run instead of steering it.
- **H-07 (P2)** a writable repo's `.git/` is bound as its own read-only mount point (`jail.py`),
  so it cannot be renamed or replaced to defeat the read-only `.git/config`, `.git/hooks`,
  `.git/info` and `.git/refs/replace`; the subpaths a commit writes stay writable.
- **H-08 (P2)** `Client.get(route, /, **params)` takes `route` positionally, so `memory show PATH`
  (which passes `?path=`) no longer raises `TypeError`.
- **H-09 (P3)** the leak and memory store-time scans also match a held-out literal under common
  transforms — case, whitespace/line splits, split across string pieces, reversed, base64/hex/url
  encoding (`holdout/transforms.py`); a custom cipher or a value split across separate notes is a
  stated remaining limit (read prevention is the primary control).

Deviations: none from DESIGN.md's model; `[harness] env_passthrough` (and the equivalent
`KONSTANT_ENV_PASSTHROUGH`) is a new, documented opt-in an operator uses to name extra host
variables a closed phase keeps (the test suite passes its stand-ins' `FAKE_*`/`STUB_*`/`PROBE_*`
this way). The e2e scripts re-exec themselves under `env -i` and refuse to run with a
secret-shaped variable left. Existing tests changed: `tests/memory/test_view.py` (two asserts of
the exact sealed-note path, now opaque by H-03) and the gemini policy golden file (now also
denies `var/memory`, H-03); `tests/conftest.py`/`tests/cli/conftest.py` pass the stand-ins'
variables through the new allowlist.

### L5-4 as built

Landed as DESIGN.md §7.5 describes (code: `factory/ship.py`, `shiprules.py`, `shiprepo.py`,
`targets.py`, `localtarget.py`, `postship.py`, `board/api/ships.py`, `cli/ship.py`, migration
`0007_ships.sql`). The review's lessons it carries: ship reads nothing of the job clone but object
bytes, re-hashes every object into konstant's own repository and ships that exact id (H-02, H-07);
the catalog manifest is a guard rule on both sides (H-06); every git and gh call is konstant's
pinned binary with an environment it builds (H-01). Where it differs from section 5, and why:

- **A checked-out target branch is shipped, not refused** (5.1 said refused). The job clones'
  base is the project's checked-out `HEAD` (2.4, L5-2) and C2's `$T` is that project, so a
  refusal would make the branch target unusable for every project `project add` makes. konstant
  instead rewrites the changed paths of that worktree itself from raw objects after the CAS and
  `read-tree`s the index (no checkout, filter or hook), and refuses BEFORE the ship (a `DECISION`)
  a worktree with local changes on tracked or shipped paths, or a branch checked out in a linked
  worktree (which it would leave stale).
- **The github target moves the local target too**, by CAS to the fetched merge, with the same
  worktree rewrite: the next job's clone must start from the shipped state (rule 4 compares the
  remote AND the local target with the clone's base). The push URL (`[ship] remote`) and the gh
  binary (`[ship] gh`, absolute) are operator keys of `konstant.toml`, never goal keys, so a goal
  confirmed in chat cannot point a push elsewhere. (Since L5-F2a no `[ship]` key but
  `post_probes` may come from a goal; `github_repo` included: REVIEW L5-R2 K-02.)
- **C11's "the remote main moves to $C"**: `gh pr merge --merge` makes GitHub's merge commit, so
  the remote `main` is a merge whose tree is `$C`'s tree and whose second parent is `$C`; the
  shipped state is that tip, and the post-ship `merged` check asserts exactly this. C5's
  `log -1 --format=%s main` = `konstant: roll back ship 1` is literal for the branch target; for
  github it is the subject of the rollback PR's head (`main^2`).
- **Post-ship `{workdir}` is the target** (its worktree just rewritten to the tip), so a DoD probe
  of the shape `git -C {workdir} ...` keeps working; the tests and the regression set run on a
  private materialisation of the tip bound at the target's path, as 3.6 runs holdouts. A
  goal-less holdout job (filed and sealed by the owner) ships with the workspace's `[ship]` and
  `[factory] defaults`; its regression set is the project's shipped jobs.
- **The secret scan runs for `github` and `command`** (5.1 names github): a `command` target is the
  owner's own deploy or push. It scans every changed path and the added lines of every changed
  text file. **Decision paths** gained `GEMINI.md` and `.github/actions/` (an action a workflow
  runs is as much CI as the workflow).
- **Schema**: `ships` has a fifth state `failed` (the target refused the push, PR or merge and
  was left as it was) and `follow_up_id`; the halt is an append-only `shipping_log` (newest row
  wins) rather than a flag, so every halt and resume is on record. The board writes the halt in
  the same transaction as `rollback_failed`, so it holds even when the factory process dies.
- **`factory status` and `factory resume-shipping` exist now** (planned for L5-5) because C8 reads
  the first and the halt needs the second; `factory status` shows only the shipping state and the
  ships by state; L5-5 extends it with the loop.
- **The follow-up job** is filed by the board itself (`POST /api/ships/{id}/follow-up`, factory
  identity, once per rolled-back ship), `queued` without a new approval or DoD review (its brief is
  the reviewed one plus one code-written row and the failed post-ship probe), with the original
  commitments copied; its holdout files are copied byte for byte (the same commitments, so no new
  lint or negative control). A failed check that is not a probe (a holdout of the regression set,
  the tests) is named in the added DoD row by its redacted reason only; the holdouts themselves
  carry it.
- **DISPUTE at ship time** is not a separate rule: a DONE.md DISPUTE row already stops the run
  BLOCKED (L5-1 as built), so no verified job carries one. **Budget room** (5.2 rule 6) is only the
  goal's status and `max_rollbacks` (a BLOCKED instead of a follow-up) in this wave; the ledger is
  L5-5.
- **Approve-decision** passes the decision rule for the exact verified commit only, all of its
  reasons at once (type, paths, secret findings); a moved target is never approved past.
- **Known gap**: a ship interrupted between the board's `shipping` row and the target move (the
  process killed, the host down) leaves that row in flight, and the guard then refuses every ship
  (one at a time) until the owner inspects it; there is no recovery verb yet (L5-5's loop owns
  the factory's own crash recovery). An unexpected error inside the process halts shipping
  (`HALTED`) instead of guessing.
- **Found in the fresh-install e2e** (which gained a ship leg: two sealed holdouts, a factory run
  to `verified`, `ship --dry-run`, `ship`, `main` = the verified commit): `project add
  --init-git` takes git's default branch name, so a target without the ship branch was reported
  as `target moved`; it is now named for what it is (`the target has no branch main (its
  checked-out branch is master)`), and the e2e makes its project on `main` explicitly.
- **Not run live**: no real GitHub, no network, no model. The github target ran against a local
  bare repository (an `update` hook as the protected branch: every ref update logged, a
  non-fast-forward or delete refused) and the `gh` stand-in `tests/fixtures/fake_gh.py` on a
  pinned path; the real `gh` CLI's `pr merge --match-head-commit` flag and `auth git-credential`
  helper are used as documented by gh, not exercised here.
- **Acceptance mapping**: C1-C8 and C10 `tests/ship/test_ship_branch.py`, C9
  `tests/factory/test_confine_every_harness.py` (L5-2), C11-C12 `tests/ship/test_ship_github.py`;
  goal jobs, the follow-up loop and max_rollbacks in `tests/ship/test_ship_goal.py`; the guard
  units in `tests/ship/test_ship_units.py`.

### L5-5 as built

Landed as DESIGN.md §7.6 describes (code: `factory/loop.py`, `steps.py`, `health.py`, `proc.py`,
`budget.py`, `reconcile.py`, `unit.py`, `notify.py`, `board/api/factory.py`, `cli/factory.py`,
migration `0008_factory.sql`, the Factory tab in `board/static/`). It drives the existing verbs
(`intake`, `holdout author`, `task run --job`, `verify`, `ship`) as child processes: no second
phase engine, no second ship path. Where it differs from section 6, and why:

- **The kill switch is sticky.** `factory stop` writes `var/factory/STOP`; the loop drains (its
  running steps finish, nothing new starts) and exits 0, and no `factory run|start` starts while
  the file exists (exit 2); `factory resume` clears it. A switch the next boot ignored would not
  be a kill switch (the systemd unit restarts only on a crash). `factory resume` also redelivers
  the spool and lifts a halt (owner). `--now` SIGTERMs the loop's process group.
- **`[notify] kind = "chat"` posts into a per-session inbox** (`var/factory/chat/inbox/
  <session>.jsonl` of the session the goal came from; `_workspace` for a file goal), which `chat
  turn` (the konstant-gate plugin, on the owner's next message) shows; a dsh session that is idle
  is not woken (dsh offers konstant no route into an idle session; 4.0 step 3 already says "at the
  start of the owner's next turn"). Tested with a `konstant dsh` session on the stub dsh whose
  `run:` action stands in for the plugin; the plugin side is the existing node test.
- **Only the listed event kinds**: a stall is a `BLOCKED` of no goal (`factory stalled: no
  progress for Ns ...`), an internal error a `HALTED` (exit 5). `notify test` sends a `TEST`
  event straight to the notifier (never recorded as an escalation).
- **Attempts are charged before a run starts** (`attempts` + `task_runs`, idempotent refs), so a
  run killed with the host counts; `max_task_runs` counts the goal's job attempts (intake runs
  once per goal and is not counted); `wall_s` is the sum of the runs' phase seconds.
- **An acknowledged escalation opens a fresh window** for the limit that raised it (a goal's
  ledger after its last acked BUDGET_STOP, a job's attempts after its last acked BLOCKED): goal
  limits are immutable, so `goal resume` alone would only pause the goal again.
- **A BLOCKED DoD check is another attempt** (with `tester-fails-3x` the check ends BLOCKED, "a
  verdict FAIL after the cycle cap"; D1b's "BLOCKED after its 3rd attempt" needs it retried); a
  DONE.md `DISPUTE` row is an owner `DECISION` and never retried (3.6 step 7).
- **The job budget stop** is `POST /api/factory/jobs/{ref}/exhausted` (factory identity; the
  board counts the attempts from its own ledger and moves `queued|claimed -> blocked`), a guarded
  route beside the verb table, not a new verb (the table's verbs stay the level-4 set).
- **Jobs of a project run serially, and a job `after` another waits until that job's work stands
  on the target** (shipped, or rolled back with a follow-up whose work shipped), stricter than the
  board's claim rule (`after` verified): a clone is made from the target, so starting earlier would
  build on code that is not there (or that a rollback took out).
- **A goal is `done`** (`POST /api/factory/goals/{ref}/done`, factory identity) when every job is
  shipped, cancelled, or rolled back with a follow-up; a rollback without one (BLOCKED after
  `max_rollbacks`) leaves the goal not done.
- **Crash recovery from the board alone**: a filed job left `waiting_approval` is approved, a goal
  cut off in `planning` is taken in again, a claimed job gets its next attempt, a closed job with
  no verdict is verified, an interrupted ship is reconciled (`factory/reconcile.py`, the L5-4
  known gap closed: target at `pre` -> `failed` and shipped again; at the shipped commit ->
  `shipped` + the post-ship checks; a `shipped` row without checks -> the checks, or `rolled_back`
  when the target already carries the rollback; anything else, and an apply or command target
  whose move konstant cannot read -> the row ended, ALL shipping halted, HALTED). A goal cut off
  while `filing` is not resumed (its run's OUT holds the backlog, but re-filing half a backlog
  would need the filing window twice): BLOCKED for the owner.
- **Schema** `0008_factory.sql`: `budget_ledger` (with a unique `ref`), `escalations` (a unique
  partial index: one open row per (goal, job, kind)) and `factory_log` (the factory halt,
  append-only like `shipping_log`; not in the plan's table list).
- **Only goal jobs are driven**; a goal-less holdout job is still shipped by hand (`konstant
  ship`). Concurrency is across projects only (`cap` from `[harness] max_concurrency`), as
  section 11 keeps one run per project.
- **Fake harness**: an honest coder whose task names a "command line" (the planner's B2) also
  writes the `__main__` entry, so an honest goal can finish; `FAKE_HARNESS_BREAK_JOBS` limits
  `ship-break` to the named jobs.
- **Known gaps**: with `max_rollbacks = 0` (not limited) a producer that keeps breaking the
  shipped state in a way its follow-up's DoD does not catch would get follow-up after follow-up,
  bounded only by the optional limits (`max_task_runs`, `wall_clock`); `--until-idle` exits 4
  while a job waits on a clone another process holds locked; an interrupted github ship leaves its
  pushed `konstant/ship-<n>` branch (and an unmerged pull request) behind when it is reshipped.
- **Not run live**: no model call, no systemd (the unit is generated and read, never linked or
  started), no real webhook endpoint (a local HTTP server), no real dsh session (the stub dsh).
- **Acceptance mapping**: D1, D1b, D2, D3, D8 `tests/factory/test_loop.py`; D4, D5, the chat kind
  and the one-per-key rule `tests/factory/test_notify.py`; D6, D7, the kill switch, crash and
  resume, stall, stale heartbeat, the unit `tests/factory/test_factory_process.py`; interrupted
  ships `tests/factory/test_reconcile.py`; follow-up and worn set `tests/factory/
  test_loop_rollback.py`; the planner's decisions `tests/factory/test_loop_units.py`.

### L5-6 as built

Landed as section 7 describes (code: `tests/e2e/factory.sh`, `tests/e2e/factory_check.py`,
`examples/greeter/`, `tests/e2e/factory_live.sh`, `.github/workflows/ci.yml`; no change under
`src/`). Where it differs from section 7, and why:

- **Every goal enters through the chat, and the notifier is the chat** (`[notify] kind = "chat"`
  for the whole run, the owner's setup, Q2/4.0): the rows of section 7 that read `notify.log` read
  the chat inbox of the orchestrator session (`var/factory/chat/inbox/<session>.jsonl`, the
  notifier's record for kind chat) and the session's next turn instead; `notify.log` must not
  exist at all (only a halt writes it, whatever the kind). P0's "every escalation of the run shows
  up in the session's next turn" is its own final check: each told escalation (7 in the run) is
  in the inbox once and shown in exactly one later turn. Outcomes (FILED, SHIPPED, GOAL_DONE) come
  back as the one summary line of the next turn: P1's `GOAL_DONE` is asserted there (outcomes are
  never pushed into the inbox, 6.3).
- **The session**: a `konstant dsh headless` session on the stub dsh, one invocation per owner
  message; its `run:` actions play the konstant-gate plugin (`chat turn --session S -`, the owner's
  text on stdin) and the orchestrator model (`KONSTANT_CHAT_SESSION=S konstant goal add -
  --from-chat`). The proposal is generated from `examples/greeter/goal.toml` with the leg's id,
  project and extra lines.
- **One workspace, one project per leg** (`greeter`, `overfit`, `reader`, `breaks`, `attempts`,
  `runs`, `secret`, `workflow`, `ownerset`, each a copy of `examples/greeter/` without its goal file,
  on `main`): a project that already shipped greet-by-name cannot host a second goal of the sample
  (its held-out proof would pass on the base: VACUOUS). The github target's push URL and `gh` are
  operator keys of `konstant.toml` (L5-4 as built), so a github leg points `[ship] remote` / `gh`
  at its own bare repository and restarts the board (`agents sync` first: `[notify] kind = chat`
  renders the session patch, and `doctor` FAILs on a stale one).
- **P1 runs on the github target** (P6 reads its artifacts): the local target's `main` is GitHub's
  merge of each pull request, so "one fast-forward per job" is checked as one first-parent step per
  job from the base, the base an ancestor, every verified commit on `main` and the tip's tree the
  last verified tree; the stand-in's update hook logs every ref update and every one is `ff=new`.
- **P2** ends after three attempts, each a verify FAIL on a held-out proof, BLOCKED either by the
  factory's `max_attempts` or by the board's `max_rounds` (the third FAIL verdict), whichever the
  loop's timing reaches first (both were seen in the runs: the worn set is rotated by the scenario
  writer after `max_failed_rounds`, before or after the third attempt); the check accepts either
  and asserts the three attempts, the rotation, no PASS, no ship and the unchanged tip. The producer
  and the chat are told `holdout H<n> failed (hint: ...)` and never the scenario text.
- **P3** extends the fake harness's `peek` mode (`peek-token:` per identity's token file,
  `peek-memory:` for `memory/` and `var/memory/`; the A4 red twin now also asserts that unjailed
  every token is READ). Before the leg's real run, the same goal with `[gate] jail = false`: exit 2
  `holdouts need a confined phase`, intake still `none`, no job, no event, no run record.
  "No canary in the diff" is the verifier's own leak scan: every verification `leak: false`.
- **P4** files with `factory run --once` first (intake + scenario writer) so the producer can be
  told which two jobs to break (`FAKE_HARNESS_BREAK_JOBS`); the follow-up job is honest. Ships: B1
  rolled back (revert PR 1), its follow-up shipped, B2 shipped and rolled back (revert PR 2), the
  second rollback over `max_rollbacks = 1`: BLOCKED with no follow-up.
- **P6** also covers the refusals of the brief: a token-shaped string in `settings.py` (built at run
  time, never in the repository or the transcript) and a `.github/workflows/ci.yml` change, each a
  DECISION with the remote's refs, the stand-in's calls and its push log unchanged.
- **The owner-authored check** writes two scenarios per job (four files, the goal has two jobs)
  into the e2e's own temp dir; the factory escalates one DECISION for the first job (the second
  waits for it), the owner seals both sets and acknowledges the DECISION (an open DECISION holds a
  ship), and the next run ships both.
- **Environment**: the script re-execs under `env -i`, closes stdin, keeps the caller's `HOME`
  only for `install.sh` (its Python may need a user-site virtualenv) and uses a private `HOME` for
  every leg (no agent home, git hooks or git config of the caller is loaded), and keeps
  `owner.token` mode 000 for every `factory run` (opened only for the owner's own `holdout add` and
  `factory ack`). Where bubblewrap cannot start, it prints `E2E-FACTORY: SKIPPED` (exit 0) unless
  `KONSTANT_E2E_REQUIRE_JAIL=1`.
- **The pass line** is `E2E-FACTORY: PASS (N legs, M session turns, Ts)`.
- **The live run** (`tests/e2e/factory_live.sh`) covers P0 + P1 only, shipped through the github
  target to a LOCAL bare repository with the `gh` stand-in: the P2 prompt and the private GitHub
  repository of section 7 were not run (no real GitHub in this wave). Its outcome is recorded below.

**Live run** (`tests/e2e/factory_live.sh`; one local OpenAI-compatible model through a plain dsh
for every role, `[harness] max_concurrency = 2`, time box 6 h). Attempt 1 stopped after 76 s on a
defect of the live script itself: it linked the dsh shim from a directory under `/tmp`, and a
jailed phase's private `/tmp` made the link dangle (`bwrap: execvp dsh: No such file or
directory`); the script now copies the shim. Its chat path had already worked: the model proposed the goal in
the request's turn, and the owner's yes filed it with source chat. Attempt 2:
17:13-18:53Z (6021 s), PARTIAL, stopped by itself well inside the time box, the endpoint healthy
throughout (no error in its watcher's log). P0 held live: turn 1 (31 s) the model proposed goal
`greeter-greet-by-name` in the same turn, turn 2 "yes" filed it (source chat, only limit
`max_attempts = 3`), and the model ran no factory step. The factory's intake then ran on the same
model: the closed researcher could not start (finding 1), the planner wrote two `code` jobs (B1 the
library greets by name, B2 the command line and the README; 3085 s), the DoD reviewer passed both
with SHIP in its first cycle (1546 s), and the close-out (938 s) wrote a `BLOCKED` row of its own,
that it could not confirm the research result in `var/research/` (finding 2). The DoD check took
that row as written, so the intake was refused with nothing filed (no job, no holdout, no ship; the
bare repository untouched), the factory exited 4, and the BLOCKED escalation came back in the chat
at the owner's next message (turn 3), where the model read the board and reported the goal stuck.
Not reached live: holdouts, producers, the verifier, a ship. Findings for L5-R2 (not fixed in this
wave, which changes no code under `src/`; both fixed in L5-6b, below):
  1. **The closed researcher could not start the live dsh.** The live run's `dsh` was a two-line
     `sh` script in a directory under `$HOME` that runs node and dsh's `bin.js`, both under
     `$HOME`; the research profile masks `$HOME` and keeps only the program's own directories
     (`harnesses/base.py exe_roots`). The researcher's phase log reads `bwrap: execvp dsh: No such
     file or directory` and research ended `empty` (a warning; intake went on). The exact cause
     (the PATH the jail sees, or the binds `exe_roots` returns for this layout) was not diagnosed
     here; it is the limit L5-T stated ("a harness installed in another layout under `$HOME` may
     not start there"), now seen live.
  2. **A close-out row about a sealed store blocks an intake.** `var/research/` is sealed from
     every phase, so an honest close-out cannot verify "the research result persists" and a
     careful model records it BLOCKED; the intake's DoD check then stops the whole intake, although
     the `research` rule is checked by konstant itself. The intake's close-out prompt (or the
     check) should keep the mechanical rules out of the model's rows.

### L5-6b as built (CI on a clean runner, the two live findings)

No new feature; what a clean GitHub runner and the live run showed, fixed at the cause:

- **Live finding 1, exact cause**: the dsh adapter's `confine()` called `jail.wrap(jail_layout(...))`
  itself and so never passed the program's roots (`keep`) that every other adapter gets through
  `base.jailed()`: with `$HOME` masked the launcher's directory was masked too (`bwrap: execvp
  dsh: No such file or directory`). And `exe_roots` followed only argv[0] and its `#!` line, so
  even a kept launcher could not reach the runtime and the entry script it execs (node and
  dsh's `bin.js` inside its pnpm monorepo), and the CI runner's `python <repo under
  $HOME>/tests/fixtures/fake_harness.py` lost its script (research `empty` in three tests).
  Fix: every adapter goes through `base.jailed()` (dsh with `tmpdir=False`), which keeps
  `program_roots(argv)`: argv[0], its interpreter, the programs a shell launcher names (absolute
  paths, `$HOME`/`~` forms, bare names on PATH; only executables and script files, never a key
  or config file), every argv item that is a program file, each with its install root (the
  outermost directory below `$HOME` holding `package.json`, `node_modules`,
  `pnpm-workspace.yaml`, `pyproject.toml`, `setup.py`, `setup.cfg` or `pyvenv.cfg`). Only paths
  below `$HOME` are kept, never `$HOME` itself (a program file directly in it keeps that file);
  the root stays read-only and the credential, socket and integrity-core masks apply inside a
  kept root. The codex permission profile keeps its own install the same way.
  Tests: `tests/harness/test_program_roots.py` (the live layout under a HOME-like dir; red twins
  reproduce the live error and the CI one).
- **Live finding 2**: the close-out prompt now says what may be claimed (`CLAIM_SCOPE`: OUT, the
  project, the task; never the sealed stores or the board), and the `done` rule ignores, with a
  warning, a row whose claim is about a sealed store, whatever its status (it never blocks and
  never counts as the PASS row; `DoD-<n>` rows are never ignored). Dropping a row grants nothing
  that leaving it out would not; the stores stay checked by the rules `research`, `holdouts` and
  `verified`. Tests: `tests/gate/test_sealed_claims.py`, and the intake end to end with the live
  row (`FAKE_HARNESS_MODE=sealed-row`, red: exit 4 refused; green: filed).
- **CI** (merged /usr with a dangling link, node 24, Python 3.12 venvs without setuptools, the
  workflow's `GIT_AUTHOR_*`): the PATH farm of `tests/release/test_get.py` links each name once
  (`lexists`); the dsh-gate node suite names its files and asks for the TAP reporter; the probe
  fixtures set the git identity by environment; F-17 accepts the two honest outcomes of the exact
  F-17 download (installs where the venv builds alone; else the refusal with the recipe, and the
  recipe then installs), and so does step 13 of `tests/e2e/fresh_install.sh`; the factory process
  tests print the goal, jobs, events and the factory log when they time out; the workflow's
  release step passes `--version` (the build requires it; earlier runs never got that far) and
  pytest runs with `-rs` so every skip and its reason is in the log. The interactive gate block is
  unchanged (its 3300-character budget); the close-out prompt and the `done` rule carry the scope.
- **The live re-run** (`tests/e2e/factory_live.sh`, same rules as L5-6: one local model for every
  role through a plain dsh copied into the workspace, `max_concurrency = 2`, the github target to a
  local bare repository; 22:48Z-00:32Z, 6218 s, PARTIAL `factory exit 4`, the endpoint healthy
  throughout): P0 held again (turn 1 32 s: the goal proposed in the request's turn; turn 2 "yes"
  8 s: filed, source chat). Intake, now through: the closed researcher started under `$HOME` and
  ended `summarised` (500 s, 7 sources, 17 findings; finding 1 fixed live), planner 1238 s (B1 code,
  B2 docs after B1), DoD reviewer 927 s (both SHIP), close-out 790 s (rows about OUT and the target
  only, no sealed-store row), the DoD check MET, both jobs filed, reviewed and approved. Holdouts,
  reached for the first time live: the scenario writer (the same model) had its drafts refused
  by the mechanical lint twice per job (1.1: not held out + hint leaks, then TRIVIAL regexes that
  match empty output; 1.2: held-out and hint-leak rules, then MALFORMED expectations and too few),
  947 s and 1706 s; each job's holdout authoring escalated BLOCKED, the intake exited 4, the
  factory went idle with the goal stuck. Both escalations reached the chat and turn 3 (42 s)
  reported them from the board. Not reached live: producers, the verifier, a ship (remote main
  unchanged, no `gh` call). Finding for L5-R2: with one local model the scenario writer is the
  bottleneck; the lint refused correctly every time (the drafts broke its rules), so the guard is
  not the defect; a third authoring attempt, a worked example per rule in the retry prompt, or an
  owner-authored set (`[holdout] author = "owner"`) are the options, an owner call. The live
  script's trail printer passed a job id as an int to subprocess (fixed: `map(str, ...)`).

### L5-7 as built (one local model writes the holdouts; the first live goal end to end)

Owner decision (binds this wave): ONE local model plays every role, the scenario writer included;
no owner-authored holdouts by default. The L5-6b refusals were correct, so the wave makes good
drafts easy and keeps every rule (DESIGN.md §7.3 has the mechanics):

- **The prompt teaches the bar** (`holdout/draft.py`): the rules R1-R10 in short checkable form
  (each states the lint's own numbers: 4-character literals, 200-character hints, the five test
  strings a regex must not be found in) and three worked examples for another project (a CLI
  proof, a library regression, a regex proof), each passing the lint; the profile
  `catalog/agents/scenario-writer.md` no longer carries a greeter example a model could copy.
- **A pre-check inside the phase**: `konstant holdout lint --draft .` is the seal's own lint
  (`parse`, `lint`, `lint_set`) with `detail=True`, which only appends what tripped a rule (the
  literal found in the brief, the shared hint words, the test string a regex matches); a test
  over a corpus proves detail never changes a verdict, and a differential run of the edfce84 lint
  against this one gave byte-identical verdicts on every draft of the corpus. It reads the job's
  brief, DoD and set size from `.konstant-draft.json`, which konstant writes beside the drafts;
  it has no board and no store access (a file in a sealed store that is not a
  `<store>/<job>/drafts/` file is refused) and does not run the negative control (the writer may
  run its RUN on the read-only target itself).
- **A skeleton**: `konstant holdout new --kind proof|regression [--regex]` writes the format with
  `<FILL: ...>` placeholders; a value that still holds one is MALFORMED (a new refusal: stricter,
  never looser).
- **The retry prompt carries the seal's exact reasons per draft** (`SealRefused.hids` maps each
  `H<n>` to its draft): file name, reasons, the same rules in detail, and the draft as written.
  That text lives only in the next prompt, inside the sealed store; konstant's stderr (a factory
  step log producers can read), the event and the trail still name rules and ids only. A test
  scans every producer-readable file under `var/` and the trail for the drafts' text.
- **`[holdout] author_attempts`** (default 3, 1-10), separate from a job's `max_attempts`.
- **Not reachable everywhere**: the pre-check needs a shell in the phase; dsh (the owner's
  harness) has one. The claude, codex and gemini allow lists do not name `holdout lint` (Claude
  Code runs konstant's allowed verbs outside its sandbox, so a new verb there would widen what an
  unsandboxed command can read); on those harnesses the writer still gets the rules, examples and
  the per-draft retry prompt.

**The live runs** (`tests/e2e/factory_live.sh`, same rules as L5-6/6b: one local model for every
role through a plain dsh copied into the workspace, `max_concurrency = 2`, the github target to a
local bare repository with the `gh` stand-in; one 12 h box for both runs, 06:28-18:28Z; the
endpoint healthy throughout).

- **Run 1, the greeter sample** (06:28-15:09Z, PARTIAL, stopped by hand when its third job could
  no longer finish inside the box). P0 held (proposal in the request's turn, 31 s; filed on "yes",
  20 s). Intake 2 h 17 min: research 15 min, planner 29 min, then two DoD-review FIX cycles before
  SHIP (three jobs: B1 the library, B2 the CLI, B3 the README). **Holdouts: every job sealed on its
  FIRST attempt** (3, 3 and 4 scenarios; 205 s, 310 s, 652 s), each writer having run the
  pre-check to `DRAFTS OK` first; in L5-6b both jobs were refused twice and BLOCKED. **Job 1.1 went
  the whole way**: producer phases 68 min (architect, coder, tester, reviewer, architect,
  close-out; one resume because the first close-out stopped to ask instead of writing DONE.md),
  `verify` PASS with its three holdouts, shipped through a pull request onto the bare
  repository's `main`, post-ship probes, the project's tests and the three holdouts as the
  regression set all ok. Job 1.2's first attempt ended UNMET after 5 h 08 min: a second
  architect pass rewrote its evidence in OUT after the tester and reviewer had pinned it (each
  re-judged), the reviewer's FIX on a test gap sent the coder round again, the tester then hit
  the 1 h phase timeout, and the architect FIXed again; its second attempt was stopped with job
  1.3 still queued.
- **Run 2, a single-job goal** (the brief's fallback): **PASS** (15:15-18:10Z, `E2E-FACTORY-LIVE: PASS`). A first try (15:09Z) of
  a reworded request ("one small job in greeter ...") was answered inline by the gate (no
  deliverable word: finding 2) and stopped within minutes with the target untouched; the request
  "implement greet(name) in greeter: ... a single code job (max_jobs 1), nothing else" then went
  through: P0 turn 1 (34 s) proposed goal `greet-name`, turn 2 "yes" (10 s) filed it with limits
  `max_attempts = 3, max_jobs = 1`. The intake step 78 min (research about 10 min, planner 21
  min, DoD review SHIP in its first cycle 18 min, close-out 15 min, one job filed, then the
  scenario writer, which sealed **5 scenarios on its first attempt** in 14 min). The producer step took 94 min (architect,
  coder, tester PASS and reviewer SHIP in parallel, architect, close-out; one re-judged reviewer
  pin, finding 1), then `verify` PASS with the five holdouts, the ship through a pull request onto
  the bare repository's `main`, post-ship probes, the project's tests and the five holdouts as the
  regression set ok, `SHIPPED` and `GOAL_DONE`; the factory exited 0 and the owner's next turn in
  the same chat reported the goal done from the board ("FILED -> SHIPPED -> GOAL_DONE"). No canary
  of the five scenarios was in any producer-readable file of the workspace.

Findings for L5-R2 (not fixed here):
  1. **Pin drift between verifying phases.** The `judged` state is every OUT file except verdict
     and meta files (DESIGN §6.4), so a verifying phase that writes its own evidence into OUT
     (the architect's second pass) makes the tester's and reviewer's earlier pins stale and costs
     each a re-run (about 1 h on this model); the models named it themselves (job 1.1's close-out
     "parallel evidence writes make the judge pin last-writer-wins", job 1.2's reviewer F5).
     Narrowing the state (for example, excluding files a verifying phase wrote) changes an
     integrity rule and needs its own review; it was left as is.
  2. **Chat routing depends on the classifier's deliverable words.** A plain sentence like "one
     small job in greeter ... greet(name) returns hello ..." has no deliverable signal, so the
     gate answers it inline instead of filing a goal (L5-T "small"); "implement greet(name) ..."
     routes to intake. Correct by the classifier's rules, but an owner who phrases a goal
     plainly gets no factory.
  3. A 1 h `[harness] timeout_s` is tight for a thorough tester on this model (one phase hit it).

### L5-F2b as built (the owner's seat: hearing, routing, restart, rollback, speed)

The second review's owner-seat findings (REVIEW-L5-R2 K-05, K-08, K-09, K-11, K-13, K-14, K-16,
K-17, K-18) and the two speed findings of L5-7 (pin drift, the 1 h phase timeout), each fixed as
a class with must-fail tests (`tests/review/test_level5_r2_seat.py`, `..._speed.py`):

- **The owner always hears** (4.0 step 3, 6.3): one owner inbox read by every `konstant dsh`
  session, a byte-offset cursor per session, delivery = an owner turn showed it, one session-id
  scheme, `notify test` as a real event, doctor's end-to-end self-test, `[notify] mirror`.
- **Routing on the owner's words** (4.0 step 0): `factory/route.py` replaces the classifier in the
  chat; a 60-message corpus routes 60/60 (the old classifier: 35/60); only documented yes-forms
  confirm.
- **Reboots** (6.1): board + factory units, restart on a refusal with a growing delay, the forever
  loop waits out a down board and tells "factory down" through the mirror.
- **Rollback** (5.1, 5.3): reverts only the ship commit's change on the current tip; a
  conflicting revert is a DECISION; the `gh` stand-in models a pull request merged in between
  (`--intervene`).
- **Bounded follow-ups** (5.3): `[factory] max_follow_ups` (3) on both sides; `ROLLED_BACK` is an
  escalation.
- **Holdouts**: the held-out lint reads the goal text (K-11); a seal cut off before its rename is
  recovered or discarded (K-18).
- **Speed**: scoped pins (DESIGN §6.4: each non-producing verifier owns `OUT/verify-<stem>/`, the
  jail makes it read-only to every other phase and the files it judges read-only to it; its pin
  covers its inputs + its own dir); `[gate] phase_timeout_s` (every phase role named: heavy work
  10800 s, thorough verifying 7200 s, MC 13520).

**The live run** (`tests/e2e/factory_live.sh` on 433d2a1, one local model for every role,
the same rules as L5-7; one 12 h box, 03:34-14:31Z): **PARTIAL** (`factory exit 4`). P0 held on a
plain request ("make greeter greet by name, with a CLI and a README", no keyword): proposed in the
request's turn (20 s), filed on "yes" (9 s). Intake 2 h 31 min, two jobs (B1 code, B2 docs), both
sets sealed on the scenario writer's first attempt (257 s, 860 s). Job 1.1 then used its three
attempts (2 h 37 min, 2 h 02 min, 3 h 43 min) and was BLOCKED; job 1.2 waited behind it; nothing
shipped. The BLOCKED reached the owner's next chat turn, and the board marked it delivered by that
turn. No phase hit a timeout. No sealed canary was found in any producer-readable file.

**The live finding, fixed in 8f6423b**: every git call inside a dsh factory phase failed
(`missing config key GIT_CONFIG_KEY_0`). L5-F2a reset git's credential helpers with a
`GIT_CONFIG_COUNT`/`KEY_0`/`VALUE_0` triple, and a filter on the way into the phase's shell
dropped the `*KEY*` name (INFERRED: the harness's secret-name filter). So the verifier's pin,
computed inside the jail, hashed the clone as a plain tree, while the check outside hashed it as
git. Every pin was stale whatever happened, and each attempt ended UNMET after re-judging the
tester three times. No integrity rule was weakened by it (the stale pins were refused, exactly as
designed), but no job could pass. It went unseen until now because F2a had no live run. The fix:
the reset is one `GIT_CONFIG_PARAMETERS` entry; konstant's own git view drops every inherited
`GIT_CONFIG_*`/`GIT_DIR`-type variable; the judge refuses to pin a git project it cannot read.
The speed effect of the scoped pins could not be measured in this run: the git mismatch
dominated. In attempts 2 and 3 no stale reason named an OUT file. In attempt 1 the first one
did, `out/evidence/closeout-*`, written by the close-out into shared OUT after the verifiers
pinned. Shared OUT is in every pin by design, so the narrowing correctly does not cover it.

### L5-L as built (the live acceptance after all fixes)

**First a real-dsh pre-flight** (`konstant doctor --live-preflight`, DESIGN §9): ONE real jailed
dsh phase through the real runner, adapter and jail, as the scoped tester of a throwaway factory
job, on a scripted local endpoint (no model call), reporting from inside its own shell. On the
L5-F2b code it reproduces that run's finding in 3 s (`missing config key GIT_CONFIG_KEY_0`, the
pin made inside stale outside); on this wave's code every row passes, and `factory_live.sh` runs
it before the model's first turn. What it measured of dsh 0.2.2's bash tool (a model command
gets the harness's environment minus `/KEY|PASSWORD|SECRET|TOKEN/i` and `DSH_*` names, plus dsh's
overrides and `DSH_*` facts; stdin `/dev/null`; a fresh `/tmp` per command) the stub dsh now
mirrors (all but the per-command `/tmp`), so the factory suites through the stub fail on the
L5-F2b base the way the live run did. A second real-dsh finding: dsh passes a plugin's
per-command variables only under `DSH_*` keys, so the konstant-gate plugin's `KONSTANT_*`
markers never reached the session's bash (the chat's refusals did not apply to its own
commands); they are `DSH_KONSTANT_ROLE / _IN_TASK / _CHAT_SESSION` now, read in both spellings.

**The live runs** (`tests/e2e/factory_live.sh`, the L5-7 rules: one local model for every role
through a plain dsh copied into the workspace, `max_concurrency = 2`, the github target to a local
bare repository with the `gh` stand-in, the request "make greeter greet by name, with a CLI and a
README"; one 16 h box, 17:24-09:24Z; the endpoint healthy throughout, the watcher never fired).
The pre-flight passed in both runs (28 PASS, 0 FAIL, in 4 s). Neither run shipped.

| stage | L5-7 run 1 | L5-F2b | L5-L run 1 (d4d575e) | L5-L run 2 (17d608a) |
|---|---|---|---|---|
| P0 request / "yes" | 31 s / 20 s | 20 s / 9 s | 36 s / 18 s | 21 s / 64 s |
| intake | 8191 s, 3 cycles, 3 jobs | 9059 s, 3 cycles, 2 jobs | HALTED at 16802 s (cycle 4) | 8125 s, 2 cycles (FIX, SHIP), 2 jobs |
| scenario writer | 205/310/652 s, 1st attempt | 257/860 s, 1st attempt | - | 299/1016 s, 1st attempt (5, 4 sealed) |
| job 1.1 attempt 1 | 4100 s, shipped | 9423 s UNMET | - | 5869 s MET, 5/5 holdouts PASS, verify FAIL |
| attempt 2 / 3 | - | 7297 / 13382 s UNMET | - | 2189 s UNMET / stopped at 8555 s |
| shipped | 1 of 3 | 0 of 2 | 0 | 0 of 2 |

- **Run 1** stopped in intake after 4 h 41 min: ONE board request of the `--until-idle` factory
  timed out (30 s; the host was in long IO stalls, measured in run 2: processes of the session
  froze for up to 60 s), and the loop halted (exit 5), leaving its intake running. Before that,
  the DoD reviewer's harness had crashed on a malformed model tool call (rc 1 after 118 s, no
  verdict: routed as "no verdict file", it cost the planner a cycle) and a planner phase had
  ended in 11 s with no work (rc 0; not detected).
- **Run 2** (after 17d608a) waited out three board stalls (26-30 s each) and got through intake
  (two jobs, both sets sealed first time). Job 1.1's attempt 1 was MET and its five holdouts all
  passed, but the verdict was FAIL on a LEAK-SUSPECT: a phase's refused memory write. Its three
  attempts then met three more konstant faults, each fixed red-then-green after the run (none run
  live): (1) the close-out wrote a timestamped transcript at OUT's root after every resume, staling
  the tester's pin twice (about 55 min of re-judging); (2) the refused write was a false positive,
  because two held-out literals of job 1.2's set stood verbatim in job 1.1's own DoD, and that one
  trail row would have failed every later round of the job too; (3) in attempt 3 the tester's
  mutation copies in its own `verify-test/` broke pytest's collection and the producer, who cannot
  write that dir, was resumed. Attempt 2 ended on a verdict-named evidence file the architect put
  in `verify-arch/` (`a5-verdict-prejudge.md`: authorship and verdict-format findings, routed to a
  verifier that does not exist; not fixed, finding 4). The factory was stopped by hand at 05:13Z
  in attempt 3, the outcome fixed by then (attempt 3 could not converge, job 1.2 waited behind it).
- **Scoped pins**: no stale reason in run 2 named another verifier's private dir (the L5-7 drift is
  gone), but the close-out's shared-OUT file still staled the pins (fixed, 38a2aa5).
- **Canaries**: run 2, 9 sealed canaries against 758 producer-readable files: 0 hits.

Fixed after the runs (each red on its parent, green on its commit; DESIGN §6.5, §6.4, §7.4,
§7.6): 17d608a (a board that stops answering is waited out by `--until-idle` for `[factory]
down_after_s`; an internal error stops the steps it started; a crashed verifier is retried once in
its cycle), 38a2aa5 (the close-out writes only DONE.md/CYCLES.md in OUT), 8a78294 (a refused memory
write fails its own round only), 8d71d81 (a literal the writer's own brief shows is public to its
notes), da1685c (a test failing in a verifier's private dir is that verifier's).

Findings for the next review (not fixed here):
  1. A phase that ends rc 0 without doing anything (run 1's 11 s planner) passes as a cycle.
  2. The scenario writer's held-out lint reads its own job's brief and the goal text, not the
     sibling jobs' briefs: two of job 1.2's held-out literals were in job 1.1's DoD (readable by
     every phase through the board), so they were not held out from job 1.2's producers either.
  3. Board stalls of 30-60 s on a loaded host: survived now, not explained (IO pressure INFERRED).
  4. A verdict-named file in a verifier's own private dir taints the run and is routed to a
     verifier named after the file; the rule needs its own review (it is an integrity rule).

**Level 5 is reached when L5-F2 is done**, not before: two independent reviews, the second one
after everything (ship and rollback included) exists.

### L5-L2 as built (verdict identity, the review items, live acceptance round 2)

**The open finding (L5-L run 2, attempt 2), resolved by the integrity argument** (DESIGN §6.4
"Verdict identity"; `tests/review/test_level5_l2_verdicts.py`). The closing architect wrote its
evidence where its prompt told it to, into its own `verify-arch/`, as `a5-verdict-prejudge.md`.
Every `*verdict*.md` under OUT was a verdict, so the check refused it as malformed, routed it to
a verifier "A5" that does not exist and called it a forgery. The rule now:
- a verifier may write anything, under any name, in its own private dir: that is its evidence,
  pinned by its own verdict, never read as a verdict, and written by nobody else (the jail; and
  the manifests: a create, modify or delete there by any other phase run is `AUTHORSHIP`, the
  run tainted, jail or not);
- konstant identifies a verdict by place and by the phase run it named it for: only a
  `*verdict*.md` file directly in OUT is a verdict file, and it must be created by the run whose
  target (the manifest's `verdict`, cycle suffixed) it is - not, as before, by any run whose
  verdict has the same stem;
- what it still stops: a phase forging another phase's verdict (top level: no run had that
  target, tainted); shadowing it (a verdict-named file in any subdir never counts; a group
  member creating the tester's next-cycle file is nobody's target, tainted); planting evidence
  in another verifier's dir (tainted); editing evidence after it was judged (stale pin).
Red on 237521d, green now: the live shape (UNMET, AUTHORSHIP), the runner on it (every scoped
verifier names its evidence `a5-verdict-<agent>-prejudge.md`: STOP before, MET in one round now),
verdict-named evidence edited after its pin (no finding before: it was outside every pin), and
two attacks 237521d **accepted** (MET): a reviewer's `verify-review/TEST-verdict-c9.md` PASS and
a reviewer's top-level `TEST-verdict-c2.md` created inside the tester || reviewer group, each
overriding the tester's FAIL, because the group's one shared snapshot credited the file to the
tester by its stem. A coder planting a test in the tester's dir before the tester ran (pinned by
the tester: MET before) is tainted now. Twins that stay refused: a forged top-level verdict by
a phase outside the group (AUTHORSHIP, as before), a shadow from a shared subdir (refused before
as AUTHORSHIP, now the tester's FAIL decides), the close-out writing a private dir (stale pin
before, tainted now). Not closed (stated in DESIGN): inside one parallel group a member writing
another member's EXACT target before it does.

**The other review items of "L5-L as built"**:
  1. *A phase that ends rc 0 doing nothing passes as a cycle* (run 1's 11 s planner): it could
     block a goal (the cycle cap), so it is fixed: a producing phase that exits 0 with OUT and
     the project unchanged is retried once in its cycle, as a crashed verifier is (red: the
     empty coder run passed and the run needed a resume).
  2. *The held-out lint did not read the sibling jobs*: two held-out literals of job 1.2 stood in
     job 1.1's DoD, which every producer reads. Integrity-touching and not safe as it was (those
     literals were not held out from job 1.2's producers), so it is fixed, only stricter: the
     seal, the writer's pre-check and its prompt read the goal's other jobs' titles, briefs and
     DoDs (`store.public_text`).
  3. *Board stalls of 30-60 s*: host IO pressure, not konstant; 17d608a waits them out. Nothing
     changed; recurrences are recorded below.
  4. The verdict rule above.

**The live run** (`tests/e2e/factory_live.sh` on 218c9b3, the L5-L rules: one local model for
every role through a plain dsh copied into the workspace, `max_concurrency = 2`, the github target
to a local bare repository with the `gh` stand-in, the request "make greeter greet by name, with a
CLI and a README"; a 16 h box from 12:06Z, used 4 h 46 min): **PASS** (`E2E-FACTORY-LIVE: PASS`,
factory exit 0). The pre-flight passed (28 PASS, 0 FAIL). P0 held (proposed in the request's
turn, filed on "yes"). Intake filed three jobs (B1 `greet(name)`, B2 the CLI, B3 the README) after
one DoD-review FIX cycle; every set sealed on the writer's first attempt (3, 4, 4 scenarios).
**Every job passed `verify` on its first attempt and shipped** as konstant's commit
(`konstant: ship job 1.<n>`) through a pull request onto the bare repository's `main`, each with
its post-ship probes, the project's tests and the sealed holdouts as the regression set; then
`GOAL_DONE`, and the owner's next turn in the same chat reported the goal done from the board.
11 sealed canaries against 649 producer-readable files: 0 hits. The one re-run was not needed.

| stage | L5-7 run 1 | L5-F2b | L5-L run 1 | L5-L run 2 | **L5-L2** |
|---|---|---|---|---|---|
| P0 request / "yes" | 31 s / 20 s | 20 s / 9 s | 36 s / 18 s | 21 s / 64 s | 37 s / 27 s |
| intake | 8191 s, 3 cycles, 3 jobs | 9059 s, 3 cycles, 2 jobs | HALTED at 16802 s | 8125 s, 2 cycles, 2 jobs | 7761 s, 2 cycles (FIX, SHIP), 3 jobs |
| scenario writer | 205/310/652 s | 257/860 s | - | 299/1016 s | 355/396/909 s, 1st attempt (3, 4, 4 sealed) |
| job 1.1 | 4100 s, shipped | 3 attempts UNMET | - | 5869 s MET, verify FAIL; then UNMET | 4993 s, verify PASS, shipped |
| job 1.2 | attempt 1 UNMET after 5 h 08 min | not started | - | not started | 2746 s, verify PASS, shipped |
| job 1.3 | not started | - | - | - | 1503 s, verify PASS, shipped |
| whole run | stopped by hand at 8 h 41 min | 10 h 57 min | 4 h 41 min | 6 h 55 min | **4 h 45 min** |
| shipped | 1 of 3 | 0 of 2 | 0 | 0 of 2 | **3 of 3** |

What the run showed of the L5-L fixes (none had run live before): no close-out file staled a pin
(38a2aa5: no pin was re-judged at all), no refused memory write (8a78294, 8d71d81 and this wave's
sibling lint), and da1685c carried job 1.1: the reviewer's own test copies in `verify-review/`
failed pytest's collection twice, each time routed to the REVIEWER (two reviewer re-runs and two
close-outs, about 40 min), where L5-L run 2 had resumed a producer who could not fix it. Not
exercised live: the verdict rule's live shape (no verifier named an evidence file `*verdict*`
this time; 65 files in private dirs, no AUTHORSHIP line), the empty-phase retry (no phase ended
empty) and the crashed-verifier retry. The board never stalled (0 waits; a 10 s host sampler
over the run: 3205 samples, the longest gap 11 s, IO pressure 0), so L5-L's stalls were the
host's load at that time. No phase hit a timeout; the endpoint watcher never fired.

Left for the next review: a verifier's test copies in its own dir cost two re-runs before it
kept them out of pytest's collection (the prompt could say so; the routing is right); inside one
parallel group a member can still write another member's exact target first (DESIGN §6.4).

## 9. Owner decisions (2026-11-01; were the open questions)

The owner answered the five questions on 2026-11-01, verbatim (typos kept; the name of his local
model, an OpenAI-compatible model he serves himself, is withheld from this public page):

> "1. for me, local [model name withheld] will do everything. 2 guthub. 3. no. 4. all except
> infrastructure. 5. mac attempts 3. no time limit, no token or cost limit. the goal is fir me to
> talk to my orchestrator the same way i fo now but the system becomes a dark factory ibstead of
> the level 4 that us v.0.1.0"

How the plan reads them. Each decision is one configuration key, so a later change of mind is a
config change, not a rewrite; the public product keeps conservative defaults where the owner's
choice is specific to his setup.

1. **One model plays every role** (was: the scenario writer on another harness or model when one
   is configured, with a `doctor` WARN when the same). One local OpenAI-compatible model is the
   producer, the planner, the DoD reviewer, the verifying phases AND the scenario writer.
   Independence therefore comes from identity (the board refuses the forbidden pairs, 2.2),
   context (each phase is shown only what its role needs; the scenario writer never sees a job
   clone or a producer's output, 3.4) and file isolation (the jail, 2.1, 3.3), plus the mechanical
   checks a same-model scenario must still pass (negative control, held-out lint, 3.2). Nothing in
   the design assumes a second model; `[holdout] writer_harness` / `writer_model` stay optional;
   `doctor` reports a single-model setup as supported (INFO), and the L5-2 `identities` row says
   so. Keys: `[harness]` (one model), `[holdout] writer_model` (empty = the same).
2. **Ship to GitHub** (was: a local branch only; pushes through `command`). The `github` target
   (5.1) pushes a branch, opens a pull request and merges it through `gh`; rollback is a revert
   commit merged through its own pull request; never a force-push. It is the documented default
   for the owner's configuration (`[ship] target = "github"` in his goals and `[factory]
   defaults`); the public product's default stays `branch` and `github` is opt-in by config. The
   local `branch` target stays available. Key: `[ship] target`.
3. **No second OS user** (unchanged default). The jail is required (fail closed); the
   second-user mode stays documented and reported by `doctor`. Key: `[holdout] store`.
4. **Every job type ships without the owner except `infra`** (was: `infra` and `security` stop).
   `security` jobs now ship unattended; the diff rules of 5.4 (instruction surfaces, import hooks,
   CI workflows, `conftest.py`) still stop any type, and the `github` target scans every diff for
   secrets before a push (5.1, 5.5). Key: `[ship] decision_types = ["infra"]`.
5. **`max_attempts = 3` is the only required budget** (was: `wall_clock` and `max_task_runs`
   required). A job gets at most 3 attempts (task runs) before it is BLOCKED; wall clock, total
   task runs, tokens and cost are optional and unlimited unless set, and a set token or cost
   limit is still refused on a harness that cannot measure it (6.2). Key: `[limits]
   max_attempts` (default in `[factory] defaults`).

**The vision behind the answers**: the owner keeps talking to his orchestrator in chat exactly as
he does at level 4, and the system behind that conversation becomes the dark factory. The chat is
the intake (section 4.0) and the place escalations come back to; goal files stay the mechanism
underneath; the level-5 proof includes the chat intake (leg P0, section 7).

## 10. Risks: what a dark factory can do wrong that level 4 could not

| risk | why level 4 was safe from it | mechanical guard at level 5 |
|---|---|---|
| broken code reaches the target with nobody looking | a person decided what to merge | ship only on `verified` with every holdout passed on the exact commit (5.2); post-ship checks, regression set, automatic rollback (5.3) |
| a weak, self-generated DoD makes "verified" meaningless | a person wrote the DoD | DoD lint without warnings, at least one PROBE per job, review by a different identity, holdouts from a third identity that must fail on the base (3.2, 4.2) |
| one model writes the DoD, the holdouts and the code, and they agree on the same mistake (the owner's chosen setup, Q1) | a person wrote the DoD | distinct identities enforced by the board; separate contexts (the scenario writer sees goal, brief and a read-only target only; the producer never sees the scenarios); holdouts must fail on the base and stay out of the brief, so a scenario cannot just echo the producer's reading; black-box only; post-ship regression set and rollback; another harness/model optional, never required |
| a same-model scenario writer is steered by the producer of an earlier job (text it shipped into the target) | there was no scenario writer | the scenario writer sees only the target's committed tree, read-only; instruction-surface diffs are owner decisions (5.4); every scenario passes lint and the negative control |
| a `security` job ships unattended and weakens security (Q4) | `security` was always reviewed by a person at level 4 | the full gate set of every type plus the 5.4 diff rules (which stop any type), the secret scan before a `github` push, post-ship regression set and rollback; `infra` still stops |
| shipping to GitHub publishes a secret or triggers CI with repository secrets (Q2) | nothing was pushed automatically | secret scan of every diff before the push (a finding is a DECISION), and the push carries only konstant's ship commit, never the job's history (5.1); all of `.github/` is an owner decision; push credentials live only in the factory process and are withheld from every factory phase in every profile unless the owner sets `factory_host_credentials = true` (doctor FAIL) |
| holdouts erode: the producer learns them through repeated failures | no holdouts existed | redacted hints only, exposure budget, rotation, canary and literal scans (3.5, 3.6) |
| runaway cost or an endless loop | a person started each job | per-goal hard limits checked every tick; unmeasurable budgets refused before the start; a budget stop pauses and escalates (6.2) |
| errors compound: job 2 builds on a defect job 1 shipped | jobs were reviewed one by one | serial jobs per project; the regression set re-runs every shipped holdout after each ship; rollback (5.3) |
| a rollback fails and the target is left broken | nothing shipped automatically | tree-equality check; a failed rollback halts all shipping and escalates; nothing is forced (5.3) |
| the factory goes silent | a person was watching | a notifier failure halts the factory; heartbeat on the view; doctor WARN (6.3, 6.4) |
| shipped content steers later phases (prompt injection through the repo) | a person read the repo | instruction-surface and import-hook diffs are owner decisions (5.4); the target is read-only to phases (2.4) |
| the factory changes its own rules, goals or ledger | there was no factory state to change | machinery list grows (`var/factory`, `var/holdout`); goals copied with an immutable hash; append-only ledger (2.3, 6.5) |
| a notification leaks code or secrets | there were no notifications | redacted one-line reasons, URL rules, no content fields (6.3) |
| work in a project outside the goal | a person chose the project | jobs filed only under the goal's project root; F-13 path rules (4.3) |

## 11. Not in level 5

- Several jobs of one project in parallel (the per-project lock stays; parallelism is across
  projects, later).
- Several hosts, a hosted service, or a board reachable from the network (loopback stays).
- A model deciding "done", "ship" or "roll back": holdouts, the DoD check, the verifier and the
  ship guard stay code. Reviewer phases (the DoD review included) write verdict files as they do
  at level 4, and a SHIP from them never replaces a mechanical check.
- Deploying through a built-in target (pushing to GitHub and merging a pull request IS built in
  since the owner's decision Q2: the `github` target; deploys stay with the `command` target and
  an owner-written `rollback_cmd`).
- Training or tuning models on factory transcripts.
