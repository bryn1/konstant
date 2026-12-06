"""The harness adapter interface (docs/HARNESSES.md, DESIGN §9).
reason: ONE interface every adapter implements (start, reach, confinement, usage); split, the
contract would live in two places.

konstant is the layer ABOVE the harness: it never runs a model loop itself, and the model belongs
to the harness. An adapter says, for one agent CLI:
  - how a headless phase is started (`argv`, `env`, `prepare`; prompt as an argv item or on stdin),
  - which surfaces that CLI reads (`files`: the generated instruction/skill/settings files),
  - how the workspace-scoped reach (design decision: edits and commands only inside the workspace,
    deny the rest) maps onto the CLI's own permission system, and what it cannot enforce (`reach`),
  - the key that selects a model, and how `doctor` detects the CLI (`binary`, `version_args`).
Every adapter keeps konstant's own guarantees, which do not depend on the harness: a phase acts as
`worker` (KONSTANT_ROLE, the CLI refuses other tokens), the runner reaps what a phase leaves running
(gate/reaper.py), and `task check` / `verify` run agent-written code in konstant.jail.

Factory mode (docs/LEVEL5.md 2.1): a phase of a job with sealed holdouts runs inside konstant.jail
WHATEVER the harness (`confine`): the root read-only, writable only the project (in factory mode
the job's clone), OUT, the phase's private TMPDIR and the harness's own per-phase home; every
machinery path read-only even inside those; var/secrets/ masked except the token of the phase's
own identity and the read-only viewer token; the sealed holdout store, the credential and agent
homes masked. The harness's own sandbox runs nested inside it. A harness that needs its own
credential file to reach its model gets exactly that file, bound read-only into its relocated
per-phase home (`jail_ro_binds`). dsh confines every phase, factory mode or not.
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from konstant import machinery

# workspace paths no phase may write, whatever the harness: konstant/machinery.py is the one source
# (the Claude settings, the codex profile, the gemini policy and konstant.jail all read it)
PROTECTED_DIR_LIST = machinery.DIRS
PROTECTED_FILE_LIST = machinery.FILES
# role tokens a phase must never read (it acts as worker; viewer is read-only)
PRIVILEGED_TOKENS = machinery.PRIVILEGED_TOKENS
LEVELS = ("enforced", "partial", "none")
PLACEHOLDERS = ("prompt_file", "prompt", "agent", "cwd", "run_dir", "workspace", "model")
ARGV_PROMPT_MAX = 100 * 1024
_PH = re.compile(r"\{(" + "|".join(PLACEHOLDERS) + r")\}")


class HarnessError(Exception):
    pass


def build_argv(template: str, values: dict, stdin: bool) -> list:
    """An argv template split with shlex; placeholders substituted in ONE pass per token, so text
    substituted in (the prompt) is never scanned again (DESIGN §9)."""
    try:
        tokens = shlex.split(template)
    except ValueError as exc:
        raise HarnessError(f"[harness] command does not split: {exc}") from exc
    if not tokens:
        raise HarnessError("[harness] command is empty")
    joined = " ".join(tokens)
    if not stdin and "{prompt}" not in joined and "{prompt_file}" not in joined:
        raise HarnessError("[harness] command needs {prompt} or {prompt_file} (or stdin = true)")
    if "{prompt}" in joined and len(values["prompt"].encode()) > ARGV_PROMPT_MAX:
        raise HarnessError(f"the prompt is over {ARGV_PROMPT_MAX // 1024} KiB, too long for one "
                           "argv item: use {prompt_file} or [harness] stdin = true")
    return [_PH.sub(lambda m: str(values.get(m.group(1), "")), tok) for tok in tokens]


@dataclass
class Reach:
    """What the harness ITSELF enforces for a headless phase (konstant's own checks come on top).
    Each aspect: (level, plain-words detail)."""
    edits: tuple
    commands: tuple
    reads: tuple
    user_level: tuple

    def rows(self) -> list:
        return [("edits", *self.edits), ("commands", *self.commands), ("reads", *self.reads),
                ("user-level", *self.user_level)]

    @property
    def weakest(self) -> str:
        levels = [lvl for _a, lvl, _d in self.rows()]
        return "none" if "none" in levels else "partial" if "partial" in levels else "enforced"


@dataclass
class Phase:
    """Everything an adapter needs to start one phase."""
    values: dict          # placeholders: prompt, prompt_file, agent, cwd, run_dir, workspace
    model: str = ""
    endpoint: dict = field(default_factory=dict)
    allow: list = field(default_factory=list)      # [permissions] allow (Claude rule syntax)
    jail: bool = True                               # [gate] jail: konstant may confine the phase
    scratch: dict = field(default_factory=dict)     # per-phase state of the adapter (dsh's home)
    factory: bool = False       # a phase of a job with sealed holdouts: always jailed (LEVEL5 2.1)
    identity: str = "worker"    # whose token the phase reads (LEVEL5 2.2)
    # the scenario writer (LEVEL5 3.4): its harness home lives under `home_base` (inside the sealed
    # store) instead of var/harness/<name>/phases; `tokens` overrides the token files it may read
    # (None: its identity's and viewer's); `hide` masks more paths (job clones, run records)
    home_base: Path | None = None
    tokens: tuple | None = None
    hide: tuple = ()
    # the workspace's [confinement] (konstant/confinement.py; None = closed): `wconf` is what the
    # generated surfaces were rendered from, `conf` what THIS phase gets (wconf.for_phase: the
    # scenario writer always closed, a factory phase never with the docker socket)
    wconf: object = None
    # [memory] enabled for this phase: codex renders the server on its command line, claude
    # swaps an empty --mcp-config in when off (konstant/memory/wiring.py); the scenario writer's
    # server runs on its exported read-only view (memory/view.py)
    memory: bool = True
    # the workspace holds factory state (machinery.factory_state): every phase is jailed, level 4
    # included, or refused (REVIEW L5-R2 K-06)
    sealed: bool = False

    @property
    def conf(self):
        from konstant import confinement
        c = (self.wconf or confinement.CLOSED).for_phase(self.identity, self.factory)
        if self.sealed and not c.integrity:      # factory state: the core holds for every phase
            from dataclasses import replace as _replace
            c = _replace(c, integrity=True)
        return c

    @property
    def workspace(self) -> Path:
        return Path(self.values["workspace"])

    @property
    def cwd(self) -> Path:
        return Path(self.values["cwd"])

    @property
    def run_dir(self) -> Path:
        return Path(self.values["run_dir"])

    @property
    def out(self):
        """The run's OUT dir when the runner named it (None for a one-off run)."""
        return Path(self.values["out"]) if self.values.get("out") else None


class Adapter:
    name = ""
    binary = ""
    version_args = ("--version",)
    stdin = False                      # True: the prompt goes on stdin
    instructions = "AGENTS.md"         # the instruction file it reads
    model_key = ""                     # how a model is selected (docs)
    local_models = ""                  # how it reaches a local OpenAI-compatible endpoint (docs)
    surfaces_doc = ""                  # what it reads (docs)
    uses_endpoint = False
    # whether a phase's session transcripts and state can live in a fresh per-phase home that is
    # deleted afterwards (docs/LEVEL5.md 3.4: only such a harness may run the scenario writer,
    # else a later producer on the same harness could read its transcript)
    relocatable_home = False
    home_doc = "the tool's own user-level home (konstant cannot relocate it)"

    def argv(self, ph: Phase) -> list:
        raise NotImplementedError

    def env(self, ph: Phase) -> dict:
        return {}

    # model-key env vars this harness needs: they pass the allowlisted phase env (REVIEW H-05)
    env_keys: tuple = ()

    def prepare(self, ph: Phase) -> None:
        """Create what the phase needs before start (relocated homes, the phase TMPDIR)."""

    def cleanup(self, ph: Phase) -> None:
        """Remove what prepare() created for this phase only (runs after the phase, always)."""

    def preflight(self, workspace: Path, conf=None) -> str | None:
        """Why no phase may start on this harness (None: fine). Checked once per run, before
        the first phase (dsh: its composed layers, fail closed)."""
        return None

    def measures(self, hcfg: dict) -> bool:
        """Its phase logs report tokens and cost (LEVEL5 6.2; else such a budget is refused)."""
        return False

    def usage(self, log: Path) -> dict | None:
        """{"tokens", "cost_usd"} the harness reported in the log; None: nothing (no guess)."""
        return None

    def confine(self, argv: list, ph: Phase) -> list:
        """The argv konstant actually starts: in factory mode, in the open confinement profile
        (or always, for an adapter whose harness cannot confine reads: dsh) the phase inside
        konstant.jail; else unchanged."""
        if not self.jails(ph):
            return argv
        return jailed(argv, ph, rw=self.jail_rw(ph), ro_binds=self.jail_ro_binds(ph))

    def confines(self, jail: bool = True, factory: bool = False, conf=None,
                 sealed: bool = False) -> bool:
        """Whether confine() puts the phase inside konstant.jail ([gate] jail = `jail`): every
        adapter does in factory mode (a job with sealed holdouts, docs/LEVEL5.md 2.1), in a
        workspace that holds factory state (`sealed`: machinery.factory_state, REVIEW L5-R2 K-06)
        and, with the open profile, at level 4 too: there the jail is a thin layer that keeps
        only the integrity core (konstant/confinement.py)."""
        from konstant import jail as jail_mod
        level4 = conf is not None and conf.jails_level4()
        return bool(jail) and (bool(factory) or bool(sealed) or level4) and \
            jail_mod.available()

    def jails(self, ph: Phase) -> bool:
        return self.confines(ph.jail, ph.factory, ph.conf, ph.sealed)

    def jail_rw(self, ph: Phase) -> list:
        """Directories the harness itself must write inside the jail (its per-phase home)."""
        return []

    def jail_ro_binds(self, ph: Phase) -> list:
        """(source, destination) files bound read-only: the harness's own credential file inside
        its relocated home (the jail masks the original with the rest of its home)."""
        return []

    def jail_env(self, ph: Phase) -> dict:
        """Environment of a jailed phase: a private TMPDIR - the jail's own empty /tmp when it
        has one (a short path: unix sockets, such as Claude Code's sandbox bridges, need one
        under ~100 bytes), else the run's tmp/ (a workspace under /tmp keeps the host /tmp,
        read-only)."""
        return {"TMPDIR": "/tmp" if phase_private_tmp(ph) else str(ph.run_dir / "tmp")}

    def files(self, gen, hcfg: dict) -> dict:
        """{workspace-relative path: content} this harness reads beyond AGENTS.md and the shared
        `.agents/skills/` (rendered by agents/generate.py)."""
        return {}

    def reach(self, hcfg: dict, perm: dict, jail: bool = True) -> Reach:
        """`jail`: [gate] jail of the workspace (only adapters that confine() read it)."""
        raise NotImplementedError

    def doctor(self, hcfg: dict, workspace: Path) -> list:
        """Extra (status, check, detail) rows for `konstant doctor`."""
        return []

    def example(self, workspace: str = "<workspace>") -> str:
        """The default command, rendered for docs and `doctor`."""
        import shlex
        ph = Phase({"prompt": "<prompt>", "prompt_file": "<run>/prompts/<label>.md",
                    "agent": "coder",
                    "cwd": f"{workspace}/projects/demo", "run_dir": f"{workspace}/var/runs/<run>",
                    "workspace": workspace})
        return shlex.join(self.argv(ph))


def private_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path, 0o700)
    return path


def harness_home(workspace: Path, name: str) -> Path:
    """A per-harness home inside the workspace (var/ is 0700): user-level settings, memory,
    skills and MCP servers of the operator do not load into a phase."""
    return Path(workspace) / "var" / "harness" / name


def phase_home(ph: Phase, name: str) -> Path:
    """A FRESH home for this phase only (var/harness/<name>/phases/<label>-XXXX, 0700), removed
    by drop_home() when the phase ends: nothing a phase writes there (session transcripts, state)
    reaches a later phase (docs/LEVEL5.md 3.4)."""
    key = f"{name}_home"
    if key not in ph.scratch:
        base = private_dir(Path(ph.home_base) / name if ph.home_base
                           else harness_home(ph.workspace, name) / "phases")
        label = Path(str(ph.values.get("prompt_file") or "phase")).stem or "phase"
        ph.scratch[key] = Path(tempfile.mkdtemp(prefix=f"{label[:40]}-", dir=base))
    return ph.scratch[key]


def drop_home(ph: Phase, name: str) -> None:
    home = ph.scratch.pop(f"{name}_home", None)
    if home is not None:
        shutil.rmtree(home, ignore_errors=True)


def private_tmp(workspace) -> bool:
    """Whether a phase jail gets its own empty tmpfs on /tmp: always, unless the workspace
    itself lies under /tmp (masking /tmp would hide it)."""
    return Path(os.path.realpath(workspace)).parts[1:2] != ("tmp",)


def phase_tokens(ph: Phase) -> tuple:
    """The token files the phase's jail exposes (machinery.tokens_readable unless overridden)."""
    return machinery.tokens_readable(ph.identity) if ph.tokens is None else tuple(ph.tokens)


def phase_hidden(ph: Phase) -> list:
    """The jail's masks for this phase: the integrity core (var/secrets/, the sealed store), its
    extra `hide` paths, and what its confinement keeps out (the credential locations it does not
    pass through, the ssh-agent and docker sockets it does not get)."""
    from konstant import jail
    conf = ph.conf
    return jail.hide_core(ph.workspace) + [str(p) for p in ph.hide] + \
        conf.masked_credentials() + conf.sockets_masked()


def prompt_binds(ph: Phase) -> list:
    """The prompt file bound read-only when it lies in a masked dir (the scenario writer's run
    dir is inside the sealed store, LEVEL5 3.4)."""
    pf = ph.values.get("prompt_file")
    if not pf or not Path(str(pf)).is_file():
        return []
    real = os.path.realpath(str(pf))
    masked = [os.path.realpath(h) for h in phase_hidden(ph)]
    return [(real, real)] if any(real.startswith(m.rstrip("/") + "/") for m in masked) else []


def phase_private_tmp(ph: Phase) -> bool:
    """The phase jail gets its own empty /tmp (base.private_tmp), unless the confinement lets
    the phase write the host (host_write: it shares the host /tmp, as your own shell does)."""
    return private_tmp(ph.workspace) and not ph.conf.host_write


def home_masks(keep: list, home: str | None = None) -> list:
    """home_read = false: every entry of $HOME masked except the ones that lead to a path in
    `keep` (the workspace, the phase's writable dirs), which are walked down the same way; a
    path whose realpath lies under a kept root leads to one too (a symlink, MC 13146)."""
    home = os.path.realpath(home or os.path.expanduser("~"))
    keep = [os.path.realpath(str(k)) for k in keep if k]

    def under(d: str, ks: list) -> list:
        out = []
        try:
            names = sorted(os.listdir(d))
        except OSError:
            return out
        for n in names:
            p = os.path.join(d, n)
            # the keep strings are realpath'd: a path reached through an under-$HOME symlink
            # (uv's track link, MC 13146) lies under a kept root yet matches none of them by
            # name — match the walked form AND its realpath, or jail.wrap would realpath the
            # mask itself and tmpfs-mount the real directory behind the symlink
            rp = os.path.realpath(p)
            ks2 = [k for k in ks if k in (p, rp) or k.startswith(p + "/") or
                   k.startswith(rp + "/")]
            if not ks2:
                out.append(p)
            elif p not in ks2 and os.path.isdir(p) and not os.path.islink(p):
                out += under(p, ks2)
        return out
    if any(home == k or home.startswith(k.rstrip("/") + "/") for k in keep):
        return []                                    # $HOME lies inside a kept path
    return under(home, [k for k in keep if k.startswith(home + "/")])


def factory_ro(ph: Phase) -> list:
    """Factory mode: the workspace's projects/ (the target and every other job clone) bound
    read-only even under the open profile; the phase's own clone is re-opened (LEVEL5 2.4)."""
    return [ph.workspace / "projects"] if ph.factory else []


# what marks the root of an installed program (an npm/pnpm package or workspace, a Python project
# or virtualenv): exe_roots keeps the OUTERMOST such directory below $HOME, so a monorepo's shared
# node_modules or a virtualenv's site-packages stay reachable with the program
PROGRAM_MARKERS = ("package.json", "node_modules", "pnpm-workspace.yaml", "pyproject.toml",
                   "setup.py", "setup.cfg", "pyvenv.cfg")
# a file named in argv or in a launcher script counts as part of the program only when it is
# executable or one of these (never a key or config file the command merely names)
SCRIPT_EXT = (".js", ".mjs", ".cjs", ".ts", ".py", ".pyz", ".sh", ".bash", ".jar", ".rb", ".pl")
SHELLS = ("sh", "bash", "dash", "zsh", "ksh", "mksh", "ash", "busybox")
_LAUNCHER_MAX = 64 * 1024


def _home() -> str:
    return os.path.realpath(os.path.expanduser("~"))


def _is_program_file(p: str) -> bool:
    return os.path.isfile(p) and (os.access(p, os.X_OK) or p.endswith(SCRIPT_EXT))


def _install_root(real: str, home: str) -> str | None:
    """The outermost directory strictly below $HOME, above `real`, that holds a PROGRAM_MARKERS
    entry (None: the file is not under $HOME, or no such directory)."""
    if not real.startswith(home + "/"):
        return None
    best = None
    d = os.path.dirname(real)
    while d.startswith(home + "/"):
        if any(os.path.lexists(os.path.join(d, m)) for m in PROGRAM_MARKERS):
            best = d
        d = os.path.dirname(d)
    return best


def _launcher_words(real: str, home: str) -> list:
    """The words of a shell launcher (`#!/bin/sh` + `exec node .../bin.js "$@"`) that may name a
    program: every token, split again on `=` and `:` (PATH=..., --import=...), with $HOME, ${HOME}
    and ~ expanded. Unparsable lines fall back to a whitespace split."""
    try:
        if os.path.getsize(real) > _LAUNCHER_MAX:
            return []
        text = Path(real).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    words = []
    for line in text.splitlines()[1:]:
        try:
            toks = shlex.split(line, comments=True)
        except ValueError:
            toks = line.split()
        for t in toks:
            for w in re.split(r"[=:]", t):
                w = w.replace("${HOME}", home).replace("$HOME", home)
                if w.startswith("~/"):
                    w = home + w[1:]
                if w:
                    words.append(w)
    return words


def exe_roots(argv0: str, depth: int = 0, _seen: set | None = None) -> list:
    """What a jail with $HOME masked (home_read = false: the web researcher always) must keep for
    the program `argv0` to start when it is installed under $HOME: the directory of the name on
    PATH, the directory of the file it resolves to, the root of the install it lies in (the
    parent of its outermost `node_modules`, a `versions/`, `lib/` or `libexec/` store, and the
    outermost directory below $HOME with a PROGRAM_MARKERS entry), the `lib`/`lib64`/`libexec`
    of a `<prefix>/bin/` program (a Python's standard library), then the same for the
    interpreter of a `#!` script (`#!/usr/bin/env node` -> node) and, for a shell launcher, for
    every program file or command it names (a two-line `exec node .../bin.js` shim). Read-only:
    a kept path is only left unmasked; the credential masks still apply inside it."""
    seen = set() if _seen is None else _seen
    if not argv0 or depth > 3:
        return []
    argv0 = str(argv0)
    exe = argv0 if "/" in argv0 else shutil.which(argv0)
    if not exe or not os.path.isfile(exe):
        return []
    real = os.path.realpath(exe)
    if real in seen:
        return []
    seen.add(real)
    home = _home()
    out = [os.path.dirname(os.path.abspath(exe)), os.path.dirname(real)]
    out += [f for f in (os.path.abspath(exe), real) if os.path.dirname(f) == home]  # that file
    parts = Path(real).parts
    for i, part in enumerate(parts):
        if part in ("node_modules", "versions", "lib", "libexec") and i > 1:
            out.append(str(Path(*parts[:i])))
            break
    root = _install_root(real, home)
    if root:
        out.append(root)
    for f in dict.fromkeys((os.path.abspath(exe), real)):     # <prefix>/bin/<exe>: its runtime
        if os.path.basename(os.path.dirname(f)) == "bin":    # library dirs (a Python's stdlib)
            prefix = os.path.dirname(os.path.dirname(f))
            out += [os.path.join(prefix, d) for d in ("lib", "lib64", "libexec")
                    if os.path.isdir(os.path.join(prefix, d))]
    try:
        with open(real, "rb") as fh:
            first = fh.readline(200)
    except OSError:
        first = b""
    if first.startswith(b"#!"):
        words = first[2:].decode(errors="replace").split()
        if words and os.path.basename(words[0]) == "env" and len(words) > 1:
            words = [w for w in words[1:] if not w.startswith("-")]
        if words:
            out += exe_roots(words[0], depth + 1, seen)
            if os.path.basename(words[0]) in SHELLS:
                for w in _launcher_words(real, home):
                    if "/" in w:
                        if os.path.isabs(w) and _is_program_file(w):
                            out += exe_roots(w, depth + 1, seen)
                    elif re.fullmatch(r"[A-Za-z0-9._+-]+", w):
                        found = shutil.which(w)
                        if found and os.path.realpath(found).startswith(home + "/"):
                            out += exe_roots(found, depth + 1, seen)
    return list(dict.fromkeys(out))


def program_roots(argv: list) -> list:
    """exe_roots for a phase's whole argv: its program (argv[0]) and every later item that names
    a program file (`python /x/harness.py`, `node /x/bin.js`, `--import=/x/hook.mjs`). Only
    paths under $HOME matter (nothing else is masked), and $HOME itself is never kept: a program
    file lying directly in $HOME keeps that one file (exe_roots)."""
    if not argv:
        return []
    home = _home()
    seen: set = set()
    out = exe_roots(argv[0], 0, seen)
    for item in argv[1:]:
        for w in str(item).split("="):
            if "/" in w and _is_program_file(w):
                out += exe_roots(os.path.abspath(w), 1, seen)
    keep = []
    for p in dict.fromkeys(os.path.realpath(x) for x in out):
        if p.startswith(home + "/"):
            keep.append(p)
    return keep


def jail_layout(ph: Phase, rw=(), ro_binds=(), tmpdir: bool = True, keep=()) -> dict:
    """jail.wrap's arguments for this phase under its confinement (konstant/confinement.py).
    Always (the integrity core): var/secrets/ masked except the phase identity's token and
    viewer's, the sealed store masked, every machinery path read-only (jail.wrap home=), in
    factory mode projects/ read-only but the phase's clone. Then the profile: closed = the root
    read-only, writable only the project (the clone), OUT, the phase TMPDIR and `rw`, the
    credential homes, the ssh-agent and docker sockets masked, a private /tmp; open = the root
    WRITABLE (host_write), the credentials passed, the sockets reachable, the host /tmp; each
    option changes its own part (home_read, home_write, extra_read, extra_write, credentials,
    ssh_agent, docker_socket)."""
    conf, ws = ph.conf, ph.workspace
    secrets = ws / "var" / "secrets"
    tmp = [private_dir(ph.run_dir / "tmp")] if tmpdir else []
    roots = [ph.cwd] + ([ph.out] if ph.out else []) + tmp + list(rw)
    if conf.home_write and not conf.host_write:
        roots.append(Path(os.path.expanduser("~")))
    roots += [Path(os.path.expanduser(p)) for p in conf.extra_write]
    hide = phase_hidden(ph)
    if not conf.home_read:
        hide += home_masks([ws, ph.cwd, *roots, *keep])
    ro_dirs = factory_ro(ph)
    from konstant import pins, tools
    # konstant's own code/interpreter (REVIEW L5-R1 H-01) and the pinned harness programs and their
    # install roots (L5-R2 K-01): read-only wherever a writable bind or the open profile's
    # writable root reaches them, in every profile
    ro_dirs = ro_dirs + [Path(d) for d in tools.own_dirs()] + [Path(p) for p in
                                                                pins.ro_paths(ws)]
    # inside OUT: the other verifying phases' private dirs (and, for a verifier, the files it
    # judges) read-only, so only a private dir's owner writes it (gate/rules/judged.py)
    ro_dirs += [Path(p) for p in ph.values.get("out_ro") or ()]
    return dict(rw=roots, hide=hide, home=ws, expose=[secrets / t for t in phase_tokens(ph)],
                tmpfs=("/tmp",) if phase_private_tmp(ph) else (), cwd=ph.cwd, net=True,
                ro_binds=[*ro_binds, *prompt_binds(ph)], root_rw=conf.host_write,
                ro_dirs=ro_dirs,
                late_ro=[os.path.expanduser(p) for p in conf.extra_read] + conf.cred_paths())


def jailed(argv: list, ph: Phase, rw=(), ro_binds=(), tmpdir: bool = True) -> list:
    """The phase inside konstant.jail (jail_layout's shape for its confinement); with $HOME
    masked the phase's own program and its runtime stay reachable, read-only (program_roots).
    Every adapter's confine() goes through here (dsh included: L5-6 live finding 1)."""
    from konstant import jail
    keep = program_roots(argv) if argv and not ph.conf.home_read else []
    return jail.wrap(argv, **jail_layout(ph, rw, ro_binds, tmpdir=tmpdir, keep=keep))
