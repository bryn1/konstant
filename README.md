# konstant

Your agent's "done" is a claim; konstant turns it into a verified result.

```sh
curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash
```

This installs the latest release into `./konstant` (details: [Install in one line](#install-in-one-line)).

## What konstant is

konstant is a self-contained workspace that sits one layer ABOVE your agent harness (Claude Code,
Codex, Gemini CLI, DeepSeek Harness or any CLI agent). The harness runs the model; konstant never
runs a model loop itself. It decides what the agent does next, in which phases, and whether the
work is actually done, with code that reads artifacts instead of asking a model.

- **Board**: a local job board (FastAPI + SQLite, loopback only) with token roles. A job cannot be
  closed without an executed check (`VERIFY_EXIT=0`), and only the verifier role can mark it
  `verified`, never the identity that closed it.
- **Task gate**: a deterministic classifier maps a task to one of eleven task types. Each type runs
  as fixed phases with one agent profile, and verdict files are written by the phases that verify.
- **DoD check**: `konstant task check` applies 14 mechanical Definition-of-Done rules to the files
  a run produced, such as fresh verdicts, a content-hash pin, tests that pass, no stray files and
  honest DONE.md rows. No model is involved. The phase runner resumes the failing phase a bounded
  number of times.
- **Verifier**: `konstant verify` re-checks closed work with allowlisted read-only probes and a
  re-run of the verify command. It passes a job only when a `PROBE:` from the job's DoD (written
  before the work) matched; a re-run or the closer's own probes can fail a job, never pass it.
- **Agents, skills and workflows**: one catalog (`catalog/`) is generated into the files each
  harness reads (`.claude/`, `CLAUDE.md`, `AGENTS.md`, `.agents/skills/`, `.dsh/`, `.gemini/`).

### Harnesses

konstant works above the agent CLI; `--harness` picks the one that runs its phases (without it,
the installer asks on a terminal, otherwise it takes the first one found on PATH):

| `--harness` | runs phases with | models |
|---|---|---|
| `claude` (default) | Claude Code | Anthropic models |
| `codex` | Codex CLI | OpenAI models, or a local OpenAI-compatible server |
| `gemini` | Gemini CLI | Google models |
| `dsh` | DeepSeek Harness | its providers, or a local OpenAI-compatible server; also drives the loop from dsh's own web UI (`bin/konstant dsh web`) |
| `"mycli -p {prompt}"` | the `command` adapter: any CLI that takes a prompt | whatever that CLI reaches |

Local models (vLLM, llama.cpp, Ollama) go through codex or dsh with `[harness.endpoint] base_url`
in `konstant.toml`: [docs/HARNESSES.md](docs/HARNESSES.md), [docs/DSH.md](docs/DSH.md). Any agent
driving konstant finds its operating rules in the generated `AGENTS.md` ("Operating konstant") or,
for Claude Code, `CLAUDE.md`.

### How far it goes on its own

You write the job and its Definition of Done: what must be true, and the probes that prove it.
From there konstant runs unattended: it classifies the task, runs each phase with the right agent
profile, checks the result against the DoD, sends failing work back to the phase that owns the
failure a bounded number of times, closes the job with evidence, and has an independent verifier
re-check it. You come back to a job that is `verified`, or to one that stopped with the reason
written down. You decide what gets built and what "done" means; you do not have to watch the agent
or read its transcript to know whether it finished.

### Level 5: the dark factory

Level 4 (above) verifies jobs you write. Level 5 also writes the jobs, checks them against tests the
producing agent never sees, ships the result and rolls it back if it breaks, and only calls you
when it needs a decision. Nothing changes in how you work: you keep talking to your orchestrator.

**How you talk to it.** In your orchestrator chat (`bin/konstant dsh web`, with `[notify] kind =
"chat"`) you ask for something, for example "make greeter greet by name, with a CLI and a README".
The orchestrator does not start coding: it turns your request into a goal and answers in one line
what it proposes (project, goal, limits). Your next message decides: "yes" files the goal, anything
else drops it. konstant reads that yes itself, so text in a web page, a file or an agent's output
can never file a goal. After that the chat is where the factory reports back: things that need you
(a job blocked, a decision only you can take, a budget reached) appear at the start of your next
message, once each; finished work is summed up in one line.

**What the factory does underneath** (`bin/konstant factory start`, one loop per workspace):

1. A planner splits the goal into jobs, each with a Definition of Done and probes that prove it; a
   reviewer with a different identity must pass every DoD before anything is filed.
2. A scenario writer, which never sees a producer's work, writes held-out acceptance scenarios
   for each job. They must fail on today's code and are sealed in a store no producing agent can
   read. You can write them yourself instead (`[holdout] author = "owner"`).
3. Each job is worked in its own clone by the normal phases (code, test, review). The verifier then
   re-checks the DoD probes and runs the sealed scenarios against the exact commit. A producer that
   only satisfied the visible examples fails here and gets at most `max_attempts` (3) tries.
4. Verified work ships to its target (a branch, or GitHub through a pull request), one job at a
   time. Post-ship checks re-run the probes, the project's tests and every scenario shipped so far.
   If one fails, the ship is rolled back with a revert (never a force-push) and a follow-up job is
   filed. Changes to CI workflows or agent instructions, and a secret-shaped string on its way to
   GitHub, are never shipped without you.

**The integrity core.** Some things hold no matter how much access you give the agents: the
sealed scenarios, every other identity's token and konstant's own machinery (its code, catalog,
goals, ledger and events) are out of a phase's reach in every configuration. "Done", "ship" and
"roll back" are decided by code reading artifacts, never by a model.

**Open or closed.** `[confinement] profile` chooses how much of your machine a phase may use.
`closed` (the default) keeps each phase inside the workspace: no home directory, no credentials,
only the environment it needs. `open` lets phases use your host the way your own shell does (your
tools, your network, your credentials), which is more capable and more risky. The integrity core
holds in both, and a factory refuses to start where konstant's jail cannot run.

**Try the factory** with the sample project (`examples/greeter/`, a tiny Python module with a README
and one test) and its goal (`examples/greeter/goal.toml`):

```sh
cp -r examples/greeter projects/greeter && rm projects/greeter/goal.toml
git -C projects/greeter init -q -b main && git -C projects/greeter add -A \
  && git -C projects/greeter commit -qm "greeter: the sample"
bin/konstant project add greeter
bin/konstant --as owner goal add examples/greeter/goal.toml   # or say it in your orchestrator chat
bin/konstant factory run greeter --until-idle                 # exit 0: every job verified and shipped
bin/konstant factory status
```

Without a model, `bash tests/e2e/factory.sh` runs the whole thing offline against stand-ins and
prints `E2E-FACTORY: PASS`. Steps and options: [docs/QUICKSTART.md](docs/QUICKSTART.md) section 5b;
the design: [docs/LEVEL5.md](docs/LEVEL5.md).

### Documentation

[QUICKSTART](docs/QUICKSTART.md) · [CONCEPTS](docs/CONCEPTS.md) (including the security model and
the two security reviews) · [CLI reference](docs/CLI.md) · [HARNESSES](docs/HARNESSES.md) ·
[DSH](docs/DSH.md) · [DESIGN](docs/DESIGN.md) · [CONTRIBUTING](CONTRIBUTING.md) ·
[SECURITY](SECURITY.md) · [CHANGELOG](CHANGELOG.md)

Level 5 (the dark factory, above): [docs/LEVEL5.md](docs/LEVEL5.md).

## Install in one line

```sh
curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash
```

This installs the latest release into `./konstant`. Pass options after `bash -s --`:

```sh
curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash -s -- --dir myproj --harness dsh
```

`get.sh` checks for Python >= 3.10, tar, curl or wget and sha256sum or shasum. It downloads
`konstant-<version>.tar.gz` and its `.sha256`, verifies the checksum before unpacking, refuses a
non-empty folder, runs `./install.sh` there and prints the next steps. It never uses sudo and writes
nothing outside the folder. A failed download or a checksum mismatch leaves nothing behind.
Options: `--dir DIR`, `--version V`, `--harness H`, `--port N`, `--confinement closed|open`
(what phases may see and do; closed by default, open = your host like your own shell, the
integrity core kept: docs/CONCEPTS.md), `--wheels DIR`, `--no-install`, `--yes`. To read the script first, download it, inspect it and run `sh get.sh`; its checksum is
the release asset `get.sh.sha256`.

## Why

An agent's "done" is a claim, not a result. konstant moves the decision about whether work is done
out of the model and into code that reads artifacts. A check that cannot fail is not a check, so
every gate rule ships with a test that must go red. Everything lives in one folder. Uninstall means
deleting the folder.

## Requirements

- Linux or macOS (Windows through WSL2), Python >= 3.10 with `venv` (or `virtualenv`), `git`.
- For agent work: [Claude Code](https://code.claude.com) (`claude` on PATH), or Codex, Gemini CLI,
  DeepSeek Harness or any other CLI agent set in `konstant.toml` (local models through codex or
  dsh: [docs/HARNESSES.md](docs/HARNESSES.md); driving the loop from dsh's own web UI:
  [docs/DSH.md](docs/DSH.md)). The board, the gate, the check and the verifier work without one.
- Optional, recommended with Claude Code on Linux: `bubblewrap` and `socat` (Claude Code's Bash
  sandbox, and konstant's own jail for agent-written tests and dsh phases; `konstant doctor`
  reports both).
  Without them a phase is NOT confined: read
  [CONCEPTS.md, "Security model and limits"](docs/CONCEPTS.md#security-model-and-limits).

## Quickstart (5 minutes)

From a downloaded tarball instead of the one-liner:

```sh
sha256sum -c konstant-0.5.0.tar.gz.sha256         # the .sha256 downloaded next to the tarball
tar xzf konstant-0.5.0.tar.gz && cd konstant-0.5.0
./install.sh --yes                     # venv, package, config, board DB, tokens, agent files, doctor
bin/konstant board start               # the board on 127.0.0.1 (port in konstant.toml)
bin/konstant project add demo --init-git
bin/konstant task classify "Implement a rate limiter; DoD: tests pass?"   # -> code
claude                                 # open Claude Code here; it reads CLAUDE.md and .claude/
```

Inside Claude Code, ask for work as usual. The generated `CLAUDE.md` routes typed tasks through
`konstant task gate` and the per-type workflow. To let konstant drive the phases headless, use:

```sh
bin/konstant task run "[type:code] add a greet() function with a test" --project demo
```

Read [docs/QUICKSTART.md](docs/QUICKSTART.md) next, then [docs/CONCEPTS.md](docs/CONCEPTS.md).
The command reference is [docs/CLI.md](docs/CLI.md); the design is [docs/DESIGN.md](docs/DESIGN.md).

## Task types and agents

| type | agent | delivers |
|---|---|---|
| code | coder | a commit |
| frontend | frontend | a commit |
| infra | infra | a commit |
| test | tester | a verdict |
| security | security | ranked findings + verdict |
| review | reviewer | SHIP / FIX / RECONSIDER |
| research | researcher | a cited document |
| docs | writer | a document |
| design | architect | a design / plan document |
| intake | planner | a backlog of job briefs, each with a DoD |
| da | da | SHIP / FIX / RECONSIDER |

`intake` is level-5 only: reached with `--type intake`, never picked by the classifier.
An `orchestrator` profile drives intake, phases and close-out; a `hygiene` profile runs consistency
and de-staling sweeps over docs, registries and indexes. Verification is built in.

## Layout

```
install.sh            # turns this folder into a workspace (idempotent)
get.sh                # the one-line installer (also a release asset): download, verify, install.sh
bin/konstant          # the CLI wrapper (this folder's venv, this folder as the workspace)
src/konstant/         # package: cli/, board/, gate/, verify/, harnesses/, agents/, release/
catalog/              # types.yaml (the one source), agents/, skills/, workflows/, doctrine/, templates/
release/patterns.toml # public-safety scan patterns (maintainer tooling)
tests/                # unit, board, cli, gate, verify, catalog, release, e2e/
examples/greeter/     # the sample project and goal for the factory (level 5)
docs/                 # QUICKSTART, CONCEPTS, CLI, HARNESSES, DSH, DESIGN, LEVEL5
```

Created by `./install.sh` (git-ignored): `konstant.toml`, `.venv/`, `var/` (board.db, secrets/,
runs/, logs/, backups/), `projects/`, `.claude/`, `CLAUDE.md`, `AGENTS.md` and the surfaces of the
other configured harnesses.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md). In short:

```sh
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/python -m pytest -q          # unit, board, CLI, gate, verify, catalog, release
bash tests/e2e/fresh_install.sh        # build the tarball, install it fresh, run a job lifecycle
bash tests/e2e/one_line.sh             # the same, installed by the one-liner from a local server
bash tests/e2e/factory.sh              # level 5: the factory on examples/greeter, offline (P0-P6)
```

## License

MIT, see [LICENSE](LICENSE).
