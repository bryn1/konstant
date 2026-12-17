# Changelog

All notable changes to konstant. Versions follow [Semantic Versioning](https://semver.org/).

## [0.8.2] - 2026-12-17

### Fixed
- **Phase budgets: work phases stopped falling back to the 3600 s harness timeout (MC 13520,
  bench era-P v0.8.1, episodes F-P1/F-P2/F-P3 2026-12-16).** The `[gate] phase_timeout_s`
  defaults named only tester, reviewer and researcher; every other phase role (coder,
  architect, orchestrator, da, ...) ran on the 3600 s `[harness] timeout_s` and was SIGKILLed
  mid-work — measured exit-124 tally over 4 episodes: coder 6, tester 5, orchestrator 5,
  architect 3, reviewer 2, da 1; a timed-out coder leaves nothing in the project tree and the
  episode closes with an EMPTY delivered patch. The same table now names EVERY role in the
  gate phase graph: the heavy work phases (coder, frontend, infra, architect, planner, da,
  tester, orchestrator) default 10800 s — the tester raised from 7200, it timed out there —
  the thorough verifying and doc-writing phases (reviewer, researcher, security, writer,
  research) stay 7200 s. Workspace `[gate.phase_timeout_s]` keys still override per key (same
  merge). `tests/gate/test_phase_budget.py` walks the real phase graph and refuses a role that
  falls back — RED on v0.8.1 (9 unnamed roles), GREEN on this fix.

## [0.8.1] - 2026-12-15

### Fixed
- **A run could deliver zero after burned research cycles (MC 13475, bench-proven: about half
  of the reward-0 episodes).** Three linked defects: the closed researcher's TOO-LONG summary
  was a dead end (the byte gate stands, but the researcher is now re-asked ONCE with the limit
  named); a researcher phase had no `[gate] phase_timeout_s` entry and fell back to the 3600 s
  harness timeout, hitting exit 124 every cycle (research is now sized with the thorough phases,
  7200 s, and the closed researcher draws the same table; a timed-out phase is stopped
  SIGTERM-then-SIGKILL so it can flush its work); and the DoD loop respawned the identical
  producer on the identical FAIL, then ended with a clean tree — the first repeated reason now
  earns one escalated resume carrying the prior failure, and an exhausted loop commits the
  project's partial work (partial delivery beats zero delivery).

## [0.8.0] - 2026-12-07

Memory v2: the recall envelope's two named deferrals land in one release. A stored note can
declare what it retires, and recall drops the retired notes out of `evidence`; and the flat
`hits` alias — which 0.6.1 promised to retire in its own named release — is gone. The alias
removal is the breaking change, and the reason for the minor bump.

### Changed
- **BREAKING — the flat `hits` alias is removed; `evidence` is the single hit list (MC 13184)**:
  recall results carry `evidence`/`derived`/`limitations`/`unknowns` beside `mode`/`pools`/`shared`
  (and `query`); the duplicate flat key is gone. Migration is one line — `r.hits` → `r.evidence`.
  The board, the MCP tools, the scenario writer's view and the intake card's prior-work reader
  migrate with this release.

### Added
- **The supersede-drop (MC 13184)**: `memory store --supersedes <path>` (MCP `kb_store`:
  `supersedes`) records what the stored note retires — the row carries the link as frontmatter
  and as the index's new `supersedes` column (the cache schema bumps to 2; an old cache reindexes
  itself, it is a cache). An unknown, unreadable or own-target id refuses the store fail-loud,
  naming it — nothing lands. Recall excludes superseded notes from `evidence` before the envelope
  wrap and `limitations` names the count ("N superseded note(s) excluded"); all four producer
  surfaces (the board route, the scenario writer's view, the MCP tools, the intake card's PRIOR
  WORK note) show the same drop through the shared wrap. The supersede state is computed, never
  fixed text: the v1 hardcoded unknown "no supersede information" is gone, `unknowns` carries
  "no supersede data" only while the store declares no link.

### Known limits
- The drop is count-only disclosure: `limitations` names how many superseded notes were excluded,
  not which ones.
- Supersede is cross-pool by design: a note is superseded by any later note that names it, in any
  readable pool, and every pool counts toward the drop.
- The default harness remains `claude`; `dsh` is documented and selectable, and which name is
  the default is still an open product decision (unchanged).
- Release assets are verified by same-origin `sha256` sidecars, not signatures (unchanged).

## [0.7.2] - 2026-12-07

The scan inspects packaged content. A history-wide manual sweep found a plane it never named:
personal-address author metadata carried in git metadata — this repo's own history among them.
This release ships the mechanism that names the plane: the release build now censuses commit
author metadata into the scan report, honestly as a census — it warns, it gates nothing.

### Added
- **The AUTHORS census (MC 13178)**: `dist/SCAN-REPORT.txt` now censuses the distinct commit
  author emails reachable from HEAD (`git log --format=%ae`), each with its count, and a `WARN:`
  row names an author on a consumer free-mailbox domain (gmail/outlook/hotmail/yahoo/protonmail/
  icloud — exact domain, case-insensitive) as personal-address metadata with the consumer's
  choices (a noreply author or a history rewrite). Packaged content is scanned, commit metadata
  is censused, not scanned: a WARN never changes `RESULT:` or the build exit, and a non-repo or
  commit-less tree says so instead of crashing.

### Known limits
- Metadata is censused, not scanned: the census names and counts commit author emails; it
  inspects no content. Content remains the scanned plane — patterns, denylist and the scan's
  exit semantics are unchanged.
- At this release the flat `hits` alias removal and the supersede-drop were still deferred
  (both unchanged from 0.7.1): the envelope stated "no supersede information" honestly until
  the drop landed, and both have since resolved with MC 13184 — the drop landed and the
  flat alias retired, `evidence` being the single hit list.
- The default harness remains `claude`; `dsh` is documented and selectable, and which name is
  the default is still an open product decision (unchanged).
- Release assets are verified by same-origin `sha256` sidecars, not signatures (unchanged).

## [0.7.1] - 2026-12-06

One agent, one identity per repo — enforced at the ship surfaces, not just in doctrine. Every ship
now refuses, by commit id, anything that does not carry konstant's own agent identity, and the
guard is never approvable: it is not a 5.4 decision row.

### Added
- **The ship identity guard (`shiprules.identity_rule`, MC 13170)**: the commit about to be
  pushed must carry konstant's own identity (author and committer), wired on **both** ship
  surfaces — the factory's ship prepare and the board's ships API. A ship commit written as
  anyone else refuses the ship by name and nothing moves; an unreadable ship commit fails
  closed. No owner approval passes this rule: an owner approval passes the 5.4 decisions,
  never identity. Honest framing: this mechanism never rewrote anyone's author email before
  and still does not — the guard makes that permanence explicit and machine-enforced. A
  third-party-authored commit survives byte-identical where it was made; it simply is not
  what ships (the ship commit is always konstant's own squash).
- **Factory e2e re-pinned to identity per pushed commit**: shipped history is asserted
  commit-by-commit to carry only konstant's own identity plus the forge's merge bot on a
  platform merge (the platform's identity, never a person's), and the seeded foreign author
  on the base is asserted untouched after every ship.

### Known limits
- At this release the flat `hits` alias removal and the supersede-drop were still deferred
  (both unchanged from 0.7.0): the envelope stated "no supersede information" honestly until
  the drop landed, and both have since resolved with MC 13184 — the drop landed and the
  flat alias retired, `evidence` being the single hit list.
- The default harness remains `claude`; `dsh` is documented and selectable, and which name is
  the default is still an open product decision (unchanged).
- Release assets are verified by same-origin `sha256` sidecars, not signatures (unchanged).

## [0.7.0] - 2026-12-06

One word per mechanism: the size-tier / intake-card / closed-researcher mechanism now answers
to "intake" everywhere — the word the repo already speaks (intake card, factory intake). On
real boards "triage" means claiming workspaces before bulk grooming, and users trained on
konstant carried the wrong word out. Two hygiene-gate fixes ride along from the same audit.

### Changed
- **BREAKING — "triage" → "intake", everywhere the mechanism lived** (MC 13154):
  `src/konstant/triage/` is `src/konstant/intake/`, the board API module likewise, the
  `docs/CONCEPTS.md`/`docs/DESIGN.md` sections are renamed, and the catalog and tests
  converged on the repo's own intake vocabulary. The config section `[triage]` is `[intake]`
  (keys unchanged: `fanout_min`, `prior_limit`, `research`) — a hard rename with no alias:
  a `konstant.toml` still carrying `[triage]` stops the command with an error naming
  `[intake]`; move your keys. The migration file renamed too (`0006_triage.sql` →
  `0006_intake.sql`), and because the migrator keys on the numeric version, applied DBs are
  unaffected. Kept vocabulary: the skills `findings-triage` and `security-scan-triage` and
  the security sense of "triage" name different, real meanings — untouched.
  **This is the breaking change.**
- **The hygiene rule counts shebang-header executables regardless of extension**: a file
  whose first line starts with `#!` is source, so extensionless executables (the
  `bin/konstant` class) are now length-gated; they were invisible to both legs before.
  Expect new findings where such files sit over a threshold.
- **Dead `[gate.hygiene]` knobs deleted**: `target` and `tests` were type-checked but
  consumed by nothing — an owner could set them and nothing happened. `[gate.hygiene]` now
  carries exactly the two wired thresholds `{hard, grown}`, and naming a removed or unknown
  hygiene key fails closed (`unknown key 'gate.hygiene.target'`).

### Known limits
- At this release the flat `hits` alias removal and the supersede-drop were still deferred
  (both unchanged from 0.6.1): the envelope stated "no supersede information" honestly until
  the drop landed, and both have since resolved with MC 13184 — the drop landed and the
  flat alias retired, `evidence` being the single hit list.
- The default harness remains `claude`; `dsh` is documented and selectable, and which name is
  the default is still an open product decision (unchanged).
- Release assets are verified by same-origin `sha256` sidecars, not signatures (unchanged).

## [0.6.1] - 2026-12-06

Two things the 0.6.0 known limits left on the table: every recall now says what it could not
see before you weigh its hits, and researcher phases work again when the Python interpreter
comes from a uv-style install.

### Added
- **Four-key recall envelope on every memory producer surface**: `evidence` (the labelled
  hits), `derived` (how they were ranked), `limitations` (what this recall itself could not
  see — a fallback mode, a pool scope, the top-N cut, notes it does not serve) and `unknowns`
  (what it could not answer and the board may still hold). The board service, the factory's
  read-only memory view, the MCP tools and the intake card's PRIOR WORK note all emit it, from
  one shared wrap, so the producers cannot diverge. **Additive**: the flat `hits`/`mode` keys
  stay — consumers reading `evidence`/`limitations` gain the "what recall could not see" line
  before weighing hits, everything else reads exactly as before. Store-hygiene rules (never a
  secret, a line number or a live count) now ship in the MCP instructions as text — a text
  rule, not a scanner (the scanner is a named defer).

### Fixed
- **Researcher phases work again when the Python interpreter is reached through a symlink
  under `$HOME`** (uv-style standalone installs): the jail's home-masking matches kept roots
  against each path's `realpath` too, so the intermediate symlink is no longer masked and the
  sandbox no longer tmpfs-mounts the real interpreter directory behind it. The symptom was
  research tasks ending in state `empty` with no error. This resolves the 0.6.0 test-note
  about `tests/triage/test_research.py` under a standalone uv-built interpreter.

### Known limits
- Supersede-tracking was deferred at this release: the envelope stated "no supersede
  information" honestly until the drop mechanism landed (MC 13184) — at this release a hit a
  later note overtook was still listed.
- The flat `hits` alias was announced to retire in its own named release, not here; both
  keys shipped until then, so consumers could adopt the envelope at leisure (it retired
  with MC 13184).
- The default harness remains `claude`; `dsh` is documented and selectable, and which name is
  the default is still an open product decision (unchanged).
- Release assets are verified by same-origin `sha256` sidecars, not signatures (unchanged).

## [0.6.0] - 2026-12-06

One skill per concern: the nine duplicated same-subject skill pairs the 0.5.0 known limits
promised to dedupe are merged into one canonical skill each, per the repo's own doctrine —
`catalog/doctrine/base.md`: "replace, do not add beside". The merged-away names disappear from
the catalog and every generated surface, which is why this is 0.6.0 and not a patch.

### Changed
- **Nine duplicated skill pairs merged into one canonical skill per concern**
  (canonical ← merged-away): `adr` ← `adr-authoring`, `exposure-gate` ← `external-exposure-gate`,
  `fan-out` ← `subagent-fanout`, `reuse-first` ← `reuse-research-gate`,
  `skill-authoring` ← `skill-creation-gate`, `test-quality` ← `test-quality-audit`,
  `security-review` ← `security-review-reasoning`, `verify` ← `workflow-verify`,
  `workspace-layout` ← `workspace-convention`. Each canonical file is the union of the pair —
  the canonical choice and the substance folded in are documented in each merge commit. The
  catalog went from 53 skills to 44; generated surfaces from 64 to 55.
- **The merged-away names are gone** — removed from `catalog/types.yaml`, the skill tree and
  every generated surface. Anything referencing a retired name (skill lists, prose pointers,
  surfaces generated before this release) must move to the canonical name, and harness surfaces
  must be re-generated after upgrading (`bin/konstant agents sync`), because generated skills
  embed the old names. This is the breaking change.
- **`security-review` gained its specifics back**: the literal shell/template-injection and XXE
  sink names and the deny-by-default firewall question — present only in the merged-away twin —
  were restored to the canonical file, so the merge kept the question a reviewer asks, not just
  the category it belongs to.

### Known limits
- Duplicated-pair dedupe is now DONE for skills; no other dedupe is planned for this axis.
  The open product decisions below are unchanged from 0.5.0.
- The default harness remains `claude`; `dsh` is documented and selectable, and which name is
  the default is still an open product decision.
- Release assets are verified by same-origin `sha256` sidecars, not signatures (unchanged).
- One test-environment note, stated exactly: `tests/triage/test_research.py` fails under one
  standalone python 3.12.13 interpreter (a uv-built one) while passing in the CI 3.10 + 3.12
  matrix and in the release venv. That is a test-environment sensitivity to investigate
  post-release, not a shipped-artifact defect.

## [0.5.0] - 2026-12-06

The honesty release: the board stops claiming success it did not earn, the release tag is
graded by CI on the tag itself, and the test suite is green again on the contract v0.4.0
actually shipped.

### Added
- **Hygiene role agent** (`catalog/agents/hygiene.md`): consistency and de-staling sweeps over
  docs, registries and indexes, in the same skeleton as its sibling roles (deliverable contract,
  discipline, stop condition: remaining stale hits zero or every survivor carries a recorded
  allow-reason). Registered through the existing catalog roles, so `agents sync`, `agents list`
  and every generated surface pick it up; the catalog now holds 14 agents.
- **file-a-child-card skill**: how a sub-step of a job becomes a tracked child job under it, with
  a DoD line a verifier can settle (`job add --parent`, `job lint` before filing, `--after` for
  ordering; the depth-2 limit documented as it is). Uses only the existing board mechanisms.
- **README ↔ catalog consistency test** (`tests/unit/test_catalog.py`): README's task-type count
  sentence and the `Task types and agents` table are bound to `catalog/types.yaml` — a type
  added without a README row, or a stale count word, fails in the suite, not in the release.
  The test binds types and table rows only; counts stated elsewhere stay manually curated.

### Fixed
- **`board start` fails loud when the port is already in use** (`src/konstant/cli/board.py`):
  the health poll could pass on another server's `/health`, so the command exited 0 claiming the
  board had started while its own child died on "address already in use" and left a stale
  pidfile. It now probes the bind (the same `SO_REUSEADDR` bind uvicorn will attempt) before
  spawning, exits 1 naming the port, and leaves no pidfile behind; a regression test
  reproduces the collision.
- **dev extras declare `httpx2`**: a fresh documented `pip install -e '.[dev]'` could not run
  the suite, because starlette >= 1.7's `TestClient` imports `httpx2` and every
  TestClient-based test file failed at collection. `httpx` stays for the older import chain.
- **The gate runner passes the project's own 400-line hygiene law on its own source**: the
  phase-prompt concern moves verbatim from `gate/runner.py` to `gate/prompts.py` (401 -> 254 +
  166 lines; pure move, proven line-by-line against the old file, no behaviour change).
- **Test goldens across the gate, factory, review and surface suites re-synced to the shipped
  plan-challenge contract**: v0.4.0 shipped with 33 tests red — those goldens still encoded the
  pre-plan-challenge phase order. Every moved expectation was reproduced against the shipped
  runner first (no blanket re-green); the suite is green again on this release.

### Changed
- **CI grades every release tag on the tag itself**: `on.push` gains `tags: ["v*"]`, so the test
  matrix runs on tag pushes, not only on main and pull requests. A tag is not GA unless its
  suite ran on the tag.

### Known limits
- The skill catalog still carries duplicated same-subject pairs (`adr`/`adr-authoring`,
  `exposure-gate`/`external-exposure-gate`, `test-quality`/`test-quality-audit`,
  `security-review`/`security-review-reasoning`, `workspace-convention`/`workspace-layout`,
  `skill-authoring`/`skill-creation-gate`); deduping them is planned for 0.6.
- The default harness remains `claude`; `dsh` is documented and selectable, and which name is
  the default is an open product decision.
- Release assets are verified by same-origin `sha256` sidecars, not signatures (unchanged from
  0.4.0).

## [0.4.0] - 2026-11-29

Plan-challenge phase: reviewer and devil's advocate challenge the architect's plan in parallel
before the builder starts, so planning is verified before building begins.

### Added
- **Devil's advocate (DA) agent** (`catalog/agents/da.md`): challenges the approach — wrong
  problem, hidden assumptions, unjustified complexity, simpler path not tried. Distinct from the
  reviewer (correctness) and usable as a standalone `da` task type.
- **Plan-challenge phases** in `code`, `infra` and `frontend` types: reviewer and DA run in
  parallel between `architect-open` and the builder. Both must SHIP before the builder starts;
  FIX or RECONSIDER cycles back to the architect.
- **Back-edge optimization**: the phase runner now re-runs only producers that have already
  executed (symmetric with `rerun_verifiers`), so a plan-challenge failure never wastefully
  runs the builder before the plan is approved.

## [0.3.0] - 2026-11-24

Level 5, the dark factory (docs/LEVEL5.md; waves L5-1 to L5-7).

### Added
- **Sealed holdouts** (`holdout add/list/check/show`, the scenario writer): held-out acceptance
  scenarios a producing phase can never read, run by the verifier on the exact commit.
- **Factory mode confinement and identities**: every phase of a holdout job jailed on every
  harness, one identity token per phase, job clones with the target read-only; confinement
  profiles `closed` / `open` around a fixed integrity core.
- **Intake from the orchestrator chat** (`goal add --from-chat`, `chat turn`): a request becomes a
  goal proposal, the owner's "yes" files it; goal files, planner, DoD review, deterministic filing.
- **Built-in memory** (`memory`, `konstant mcp memory`): a Markdown vault with recall, one shared
  pool for producers and a sealed pool for the judges.
- **Triage** (size tiers, the intake card, the closed researcher, the licence gate).
- **Ship and rollback** (`ship`, targets github / branch / apply / command): post-ship checks,
  revert rollback, follow-up jobs, owner decisions for CI, instruction surfaces and secrets.
- **The factory loop** (`factory run/start/stop/status/resume/ack`), budgets (`max_attempts` the
  one required limit), the notifier (stdout, file, webhook, chat) and the board's Factory tab.
- **The proof of level 5**: `examples/greeter/` (a sample project and goal) and
  `tests/e2e/factory.sh` (legs P0-P6: chat intake, honest, cheating, reader, post-ship failure,
  budget, GitHub through a stand-in; offline, from a fresh install); the optional live run
  `tests/e2e/factory_live.sh`.
- CI: bubblewrap on the runner, the release build and scan, the one-line-install and factory e2e.
- **A scenario writer one local model can satisfy** (L5-7): rules and worked examples in its
  prompt, `holdout lint --draft` (the seal's own lint, run inside its phase) and `holdout new`
  (a skeleton), the seal's reasons per draft on a retry, `[holdout] author_attempts`
  (default 3). No lint rule changed; a skeleton placeholder is a new refusal.


### Changed (wave L5-L2: verdict identity, the review items, live acceptance round 2)
- **A verdict file is a `*verdict*.md` file directly in OUT**, created by the phase run konstant
  named it for (no longer any verdict-named file anywhere under OUT, credited by its stem): a
  verifier's private `OUT/verify-<stem>/` holds evidence under any name, pinned by its verdict;
  every write there by another phase run taints the run (the manifests prove it, jail or not).
  The live false positive (a closing architect's `verify-arch/a5-verdict-prejudge.md`) is gone,
  and two shadowing attacks that were MET inside the tester || reviewer group are refused.
- **The held-out lint reads the goal's other jobs** (title, brief, DoD), and the scenario writer's
  prompt and pre-check see them: a literal another job's DoD shows is not held out.
- **An empty producing phase** (exit 0, nothing changed in OUT or the project) is retried once in
  its cycle, like a crashed verifier.
- **The live acceptance passed**: the three-job greeter goal, from a plain chat request, on one
  local model: every job verified on its first attempt and shipped, `GOAL_DONE` in the chat,
  0 canary leaks, 4 h 45 min (docs/LEVEL5.md "L5-L2 as built").

### Changed (wave L5-L: the live acceptance of level 5)
- **`konstant doctor --live-preflight`**: before a live goal, ONE real jailed dsh phase runs
  through the real runner, adapter and jail, as the scoped tester of a throwaway factory job, on a
  scripted local endpoint (no model call), and its own shell reports: git works in the job clone,
  its token is readable and the others are not, the sealed store is masked, the
  `OUT/verify-<stem>/` layout holds, and the pin made inside matches the DoD check outside.
  `tests/e2e/factory_live.sh` runs it first and stops on a FAIL; on the L5-F2b code it reproduces
  that run's live finding (`missing config key GIT_CONFIG_KEY_0`, a stale pin).
- **The stub dsh is faithful to dsh's bash tool**: a model command gets the harness's environment
  minus every `KEY`/`PASSWORD`/`SECRET`/`TOKEN`-shaped and `DSH_*` name, plus dsh's own overrides
  and `DSH_*` facts, stdin `/dev/null` (measured live by the pre-flight); a model-loop mode drives
  the pre-flight in CI. The factory suites through the stub now fail on the L5-F2b base the way
  the live run did.
- **Fixed: the konstant-gate plugin's per-command markers never reached a real dsh's bash** (dsh
  takes `DSH_*` keys only): they are `DSH_KONSTANT_ROLE`, `DSH_KONSTANT_IN_TASK` and
  `DSH_KONSTANT_CHAT_SESSION`, and konstant reads both spellings. Before this, a delegated child
  in the owner's session was not marked worker and the chat's refusals (`intake`, `holdout
  author`, `--as owner`, the factory identities) did not apply to the session's own bash.
- **Fixed, from the two live runs of this wave** (each red-then-green, none run live after its fix):
  `--until-idle`/`--once` wait out a board that stops answering for `[factory] down_after_s` at
  most instead of halting on one timeout, and an internal error stops the steps the factory
  started (a ship is never cut); a verifying phase whose harness crashed before its verdict is
  run once more in its cycle; a close-out writes only DONE.md and CYCLES.md in OUT (the rest is
  read-only to it, its other files are moved to `OUT/.tmp/closeout/`), so it can no longer stale
  the verifiers' pins after every resume; a refused memory write fails the verification round
  it belongs to only; a held-out literal that the writing phase's own brief shows is public to
  its memory notes; a failing test in a verifier's `OUT/verify-<stem>/` is that verifier's to fix,
  not the producer's.

### Changed (wave L5-F2b: the second review's owner-seat findings K-05, K-08, K-09, K-11, K-13, K-14, K-16..K-18, and speed)
- **Every chat hears the factory**: one owner inbox that every `konstant dsh` session shows at its
  next turn (a new session shows what is still open); delivered when a turn showed it; a byte
  cursor, so nothing that lands mid-turn is skipped; `notify test` is a real event; doctor checks
  the route end to end; `[notify] mirror` (file or webhook) is a second channel (K-05, K-08, K-16).
- **Routing on the owner's words** (`factory/route.py`): work requests are proposed as goals by
  default, "just answer" keeps them inline; only documented yes-forms (yes, ja, go, ...) file a
  goal, never "ok" or "sure" (K-09).
- **Reboots**: `factory install-unit` writes a board unit and a factory unit that wants it; the
  factory restarts on a refusal with a growing delay and waits out a down board, telling
  "factory down" through the mirror; doctor reports stale units (K-13).
- **Rollback reverts only the ship commit's change** on the current tip; a conflicting revert is
  an owner decision (K-14). **Follow-up chains are capped** (`[factory] max_follow_ups`, 3) and
  every rollback is an escalation (K-17).
- **Holdouts**: the held-out lint reads the goal text (K-11); a seal cut off before its rename is
  recovered or discarded (K-18).
- **Speed**: scoped pins (each non-producing verifier owns `OUT/verify-<stem>/`; another
  verifier's evidence no longer stales its verdict; the jail keeps the dir its owner's) and
  `[gate] phase_timeout_s` (tester and reviewer 7200 s, others 3600 s).

### Security (wave L5-F2a: the second review's integrity findings K-01..K-04, K-06, K-07, K-10, K-12, K-15)
- **Pinned harness programs**: `agents sync` records each harness CLI and `[ship] gh` /
  `ship_cmd` / `rollback_cmd` with the sha256 of their program files; konstant's own unjailed runs
  refuse a changed or unpinned one, and the dsh composition check and doctor's version probe run
  jailed (K-01).
- **Goals cannot name where or how they ship**: only `post_probes` under `[ship]`; the proposal and
  the FILED line show the goal text verbatim and every non-default setting (K-02).
- **The ship commit**: every target ships konstant's squash of the verified tree onto the target's
  tip, never the job's history; an orphan or unrelated history is an owner decision (K-03, K-04).
- **Factory state jails every phase**, level 4 included (K-06); **no push credentials in a factory
  phase** in any profile, opt back in with `factory_host_credentials = true` (doctor FAIL) (K-10).
- **Chat**: producer text is quoted and labelled, never a konstant line; owner verbs from the chat
  are proposals the owner's next yes confirms (K-07); `factory stop`/`resume` are owner-only (K-12).
- **One decision list** for ship-time owner decisions, case-insensitive, all of `.github/`,
  test-runner and editor config, package scripts (K-15).
### Security
- Fixes from the first independent level-5 review (H-01..H-09; docs/LEVEL5.md "L5-F1 as built").

### Known limits
- The 5 test skips stand on environments this box cannot provide: a reachable package index,
  chromadb (optional backend), the maintainer-local denylist file, root-user rows.
- Release assets carry same-origin checksums only; detached signatures are a named hardening
  item, not shipped.
- The release scan reads regular-file tar members; `git archive` cannot produce others and
  `get.sh` refuses non-regular members — exploitability of a hand-built tarball under non-GNU
  `tar` is the one unresolved fact of the release audit (left `needs_validation`).

## [0.2.2] - 2026-11-24

### Fixed
- **LICENCE rule false positives from scratch venvs** (`src/konstant/gate/rules/common.py`):
  `out_files()` now skips any directory whose name starts with `.tmp-` (e.g. `.tmp-venv`,
  `.tmp-astropy`, `.tmp-envs`). Previously the exact name `.tmp` was excluded but the
  hyphenated variants used for jail scratch environments were walked, so every dependency
  with an `SPDX-License-Identifier:` header triggered a spurious LICENCE finding.
  Two new tests confirm the exclusion is active and covers all `.tmp-<name>` patterns.

## [0.2.1] - 2026-11-23

### Added
- **Pytest tests for `test_project` and `done_only_max_resumes`** (`tests/gate/test_rules.py`):
  two-sided coverage for both v0.2.0 gate options (green: option works as intended; red: missing
  option means the old behaviour still applies).

## [0.2.0] - 2026-11-22

### Added
- **`[gate] test_project`** (default `true`): set to `false` to skip the project-level pytest leg
  of the `tests` rule. Useful when the project's test suite requires dependencies not present in
  the konstant jail, or when an external evaluation (e.g. SWE-bench Docker grading) already
  verifies the fix. OUT-level tests are unaffected.
- **`[gate] done_only_max_resumes`** (default unset): a lower cap on DoD-loop resumes that kicks
  in when every remaining unmet finding comes from an excusable rule (`done`, `cleanup`,
  `hygiene`, `lastmile` — not `tests`, `judged`, `verdicts`, `phases`, or other UNEXCUSABLE
  rules). Set to `1` to stop re-running phases after a single attempt to fix cosmetic DONE.md
  issues, saving 2-3 cycles on runs where the actual deliverable is correct but the close-out
  agent wrote the evidence wrong.

## [0.1.0] - 2026-10-31

First public release.

### Added
- **Board**: local job board (FastAPI + SQLite, loopback only) with five token roles (owner,
  orchestrator, worker, verifier, viewer), a one-table job state machine, projects with a job tree
  of depth 2, an evidence contract on every close (`VERIFY_CMD:` + `VERIFY_EXIT=0`, vacuity
  refusal, optional negative control), secret redaction, a read-only web view, `board backup`.
- **Task gate**: deterministic classifier over nine task types (code, frontend, infra, test,
  security, review, research, docs, design) plus `small`; one agent profile per type; fixed phases
  with verdict files; `task gate`, `task run` (phase runner + bounded DoD loop), `task check`
  (13 mechanical Definition-of-Done rules, exit 0 MET / 3 UNMET / 4 BLOCKED), `task judge`,
  `task close`.
- **Verifier**: `konstant verify` re-checks closed work with allowlisted read-only probes and a
  re-run of the recorded verify command; it passes a job only on a matched `PROBE:` from the job's
  DoD, and only the verifier (or owner) can mark a job `verified`, never the identity that closed it.
- **Catalog**: 10 agent profiles, 26 skills, 9 workflows and shared doctrine, generated by
  `konstant agents sync [--check]` into the surfaces of each configured harness: `.claude/agents`,
  `.claude/skills`, `.claude/settings.json` (workspace-scoped permissions), `CLAUDE.md`,
  `AGENTS.md` (with "Operating konstant (any agent, any model)": `--json`, `--help`, exit codes,
  the command table and what an agent never runs), `.agents/skills/`, `.dsh/`, `.gemini/`.
- **Any harness, any model** (docs/HARNESSES.md): adapters for Claude Code, Codex (`codex exec`),
  Gemini CLI, DeepSeek Harness (`dsh`) and any CLI (`command`), chosen by `[harness] name`, with
  `[harness] model`, a local OpenAI-compatible `[harness.endpoint]` (codex, dsh) and per-type
  overrides `[harness.types.<type>]`. Each adapter maps the workspace-scoped reach onto the
  harness's own permission system (Claude settings, codex permission profile, Gemini CLI policy
  file, dsh sandbox patch) and relocates or skips user-level configuration where the harness
  allows it; `doctor` reports each harness and what it does and does not enforce.
- **dsh sessions with the same loop** (docs/DSH.md): the `konstant-gate` dsh plugin (TypeScript
  source + vendored build in `src/konstant/harnesses/dsh_gate/`) gates every typed message of a
  dsh web/tui/headless session, runs the DoD loop at the end of the turn and closes + verifies a
  bound job, never gating a delegated child, whose bash acts as `worker`. `bin/konstant dsh APP`
  starts dsh with konstant's layers and refuses a session whose composition it cannot read or that
  loads a foreign layer.
- **Install**: the one-liner `curl -fsSL
  https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash` (POSIX sh; checks the
  prerequisites, verifies the tarball's sha256 before unpacking, refuses a non-empty or unreadable
  folder and any tar member that is not a file or a folder, leaves nothing behind on a failure);
  `install.sh` (idempotent; venv, falls back to virtualenv without ensurepip; `--wheels` offline;
  `--from` upgrade; `--harness`), the `bin/konstant` wrapper, `konstant doctor`.
- **Release tooling**: `python -m konstant.release build|scan|clidoc`, a public-safety scan of
  every shipped file, fresh-install and one-line-install end-to-end tests.

### Security
Two independent security reviews ran before this release (docs/CONCEPTS.md "Security reviews").
Every finding has a test under `tests/review/`; none of P0/P1 severity is open. In summary:
- A DONE.md `DECLINED` row needs an owner note on a board job; it never waives what the verifying
  phases or the tests say. Nobody reviews a job they filed, claimed or closed; harness phases act
  as `worker`.
- `task check` judges only run records under `var/runs/` and takes its settings from the
  workspace, never from the record; agent-written tests, verifier re-runs and every dsh phase run
  in a bubblewrap jail when available; nothing a phase starts outlives it (Linux).
- No probe shape and no git read of konstant's own runs a repo-configured command; probes never
  read `var/`; project paths cannot widen the probe roots.
- One list of konstant's machinery (`src/konstant/machinery.py`: the release's code, every
  generated harness surface, `var/harness/`, `var/secrets/`, the board DB, `.git/`) that no phase
  may write, enforced by the Claude settings, the codex profile, the Gemini policy and the jail;
  one list of credential homes the jail masks and the harness sandboxes deny. Each dsh phase gets
  a fresh dsh home of its own.
- Private file modes, a 1 MiB request cap, broader secret redaction, a loopback-only board unless
  `allow_remote = true`, a pid-checked `board stop`, an offline install that works from a
  `pip download` wheel dir. See docs/CONCEPTS.md "Security model and limits" for what remains.
