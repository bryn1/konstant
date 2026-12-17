"""konstant.toml: load, defaults, validation, and workspace-root resolution.

reason: the one place every config default lives and every section is validated fail-closed.

The workspace root (KONSTANT_HOME) is the install folder: it holds konstant.toml, var/ and
projects/. Resolution order: an explicit --config path (its directory), env KONSTANT_HOME, then
the nearest ancestor of the current directory that holds konstant.toml or var/board.db.

Validation fails closed: an unknown key in a known section, or a value of the wrong type, raises
ConfigError. A typo must stop the command, never silently fall back to a default that disarms a
gate (DESIGN §13).
"""
from __future__ import annotations

import copy
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

try:  # Python >= 3.11
    import tomllib as _toml
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    import tomli as _toml

CONFIG_NAME = "konstant.toml"
ORIG_UMASK = None      # the caller's umask, set by the CLI entry point before it tightens it
LOOPBACK = ("127.0.0.1", "localhost", "::1")

DEFAULTS: dict = {
    "board": {
        "host": "127.0.0.1",
        "port": 8470,
        # the board speaks plain HTTP with bearer tokens: a non-loopback host needs this switch
        "allow_remote": False,
        "db": "var/board.db",
        "policy": {
            "verify_roles": ["verifier", "owner"],
            "review_roles": ["owner", "orchestrator", "verifier"],
            "reopen_roles": ["owner", "orchestrator"],
            "approve_roles": ["owner"],
            "evidence": "strict",
            "vacuity": "strict",
            "negative_control": "strict",
            "max_rounds": 3,
        },
    },
    "client": {"default_role": "orchestrator"},
    "catalog": {"path": ""},
    "harness": {
        # the agent CLI of the phases (docs/HARNESSES.md): claude | codex | gemini | dsh | command
        "name": "claude",
        # the model handed to the harness through its own model key ("" = the harness's default)
        "model": "",
        # workspace-scoped by design; the reasons are in gate/harness.py and DESIGN §9.
        # Used as written for name = "claude" and name = "command"; for the other names it is the
        # adapter's own command unless you change it here (then your template wins, {model} works)
        # --setting-sources project,local: no user-level settings/hooks; --strict-mcp-config: no
        # user MCP servers (REVIEW F-20)
        # --mcp-config: konstant's memory server (.claude/konstant-mcp.json, generated) is the
        # only MCP server a phase gets (docs/CONCEPTS.md "Memory")
        "command": ("claude -p --permission-mode dontAsk --setting-sources project,local "
                    "--strict-mcp-config --mcp-config {workspace}/.claude/konstant-mcp.json "
                    "--add-dir {workspace} --settings {workspace}/.claude/settings.json "
                    "{prompt}"),
        "stdin": False,
        "timeout_s": 3600,
        "max_parallel": 2,
        # the endpoint's real slots: fan-out cap = this // max_parallel runs (intake/tiers.py)
        "max_concurrency": 0,
        "env": {},
        "env_passthrough": [],   # host env names (NAME*) a closed phase keeps (REVIEW H-05)
        # a local OpenAI-compatible endpoint (vLLM, llama.cpp, Ollama) for the adapters that can
        # speak to one (codex, dsh); base_url "" = the harness's own provider
        "endpoint": {"base_url": "", "api_key_env": ""},
        # per-type override: [harness.types.<type>] name / model / command (a phase runs on the
        # harness of its agent's type; the close-out runs on the default)
        "types": {},
    },
    # the reach of a harness session in this workspace (generated .claude/settings.json):
    # extra Claude Code permission rules (test runners etc.) and the Bash sandbox switch
    "permissions": {
        "allow": ["Bash(pytest *)", "Bash(python -m pytest *)", "Bash(python3 -m pytest *)"],
        "sandbox": True,
    },
    "gate": {
        "max_cycles": 3,
        "max_resumes": 3,
        "done_only_max_resumes": None,   # lower cap when only cosmetic rules (done/cleanup/hygiene) are unmet
        "test_cmd": "auto",
        "test_project": True,            # set false to skip the project-level pytest leg
        "cleanup": "warn",
        "verify_after_close": True,
        "hygiene": {"hard": 400, "grown": 600},   # exactly the knobs rules/hygiene.py consumes
        # run agent-written code (tests, the verifier's re-run, every dsh phase) inside
        # bubblewrap when it works
        "jail": True,
        # a gated dsh session (the konstant-gate plugin) files and claims a board job for a typed
        # task that names none ([job:N]); the task text is the brief, so it needs a DoD section
        "file_job": False,
        # the wall-clock limit of one phase, per phase agent or task type, `default` for the
        # rest (unset: [harness] timeout_s). No limit on the goal itself (owner decision Q5).
        # EVERY role in the gate phase graph carries an explicit budget (MC 13520: only
        # tester/reviewer/researcher were named, the rest fell to the 3600 s [harness]
        # timeout and were SIGKILLed mid-work — bench F-P1..F-P3 exit-124 tally: coder 6,
        # tester 5, orchestrator 5, architect 3, reviewer 2, da 1; a timed-out coder leaves
        # nothing and the run delivers an EMPTY patch). Heavy work phases — the producers
        # that build and commit, the planning phases and the close-out — 10800; the
        # thorough verifying and doc-writing phases 7200 (the MC 13475 precedent: a phase
        # on too small a budget hits exit 124 every cycle and delivers zero).
        # tests/gate/test_phase_budget.py walks the real phase graph and refuses a role
        # that falls back; a workspace [gate.phase_timeout_s] key still overrides per key.
        "phase_timeout_s": {"coder": 10800, "frontend": 10800, "infra": 10800,
                            "architect": 10800, "planner": 10800, "da": 10800,
                            "tester": 10800, "orchestrator": 10800,
                            "reviewer": 7200, "researcher": 7200, "security": 7200,
                            "writer": 7200, "research": 7200},
    },
    # intake (konstant/intake/, CONCEPTS "Intake"): research "required" | "off" (doctor WARNs)
    "intake": {"fanout_min": 3, "prior_limit": 5, "research": "required"},
    # sealed holdout scenarios (docs/LEVEL5.md 3): each default is ONE key, so an owner answer to
    # the open questions (LEVEL5 9) is a config change
    "holdout": {
        "min_per_job": 2,              # sealed scenarios a holdout job needs (>= 1 proof)
        "max_failed_rounds": 2,        # failed verification rounds before the set counts as worn
        "run_timeout_s": 60,           # one scenario run in the verifier's jail
        # the sealed store: var/holdout (masked in every jail), or an absolute path OUTSIDE the
        # workspace readable only by a second OS user who runs the verifier (Q3, LEVEL5 3.8)
        "store": "var/holdout",
        # the scenario writer (docs/LEVEL5.md 3.4): "" = the default harness and model. Owner
        # decision Q1: one model may play every role; independence comes from identity, context
        # and the jail, so a second harness or model is optional, never required
        "writer_harness": "",
        "writer_model": "",
        # how many times the scenario writer may write a job's set before the job is escalated
        # `holdout-authoring BLOCKED` (each refusal goes back with the seal's reasons per draft);
        # separate from a job's [limits] max_attempts, which counts producer task runs
        "author_attempts": 3,
    },
    # level-5 intake (docs/LEVEL5.md 4): who may file a goal, and the limits a goal gets for what
    # it does not name. Only max_attempts is required (owner decision Q5); 0 = not limited
    "factory": {
        # `goal add` from a file: owner only; `goal add --from-chat` also these roles (the owner's
        # orchestrator session is the intake: 4.0). The public default keeps it to the owner
        "goal_roles": ["owner"],
        "defaults": {"max_attempts": 3, "wall_clock": "0", "max_task_runs": 0, "max_jobs": 0,
                     "max_rollbacks": 0, "max_tokens": 0, "max_cost_usd": 0,
                     "ship_target": "branch", "ship_branch": "main", "holdout_author": "agent"},
        # the factory loop (factory/loop.py): seconds between ticks, and how long it may make no
        # progress while work is ready before it escalates a stall (6.4)
        "tick_s": 10,
        "stall_after_s": 3600,
        # the board unreachable this long: a "factory down" goes out through [notify] mirror
        # (REVIEW L5-R2 K-13); the factory keeps retrying
        "down_after_s": 600,
        # a job rolled back this many times in one follow-up chain gets no further follow-up:
        # BLOCKED (REVIEW L5-R2 K-17; max_rollbacks = 0 is never "endless")
        "max_follow_ups": 3,
    },
    # where the factory's escalations go (docs/LEVEL5.md 6.3; factory/notify.py): stdout, file
    # (var/factory/notify.log), webhook (POST to `url`: https, or http to a loopback host listed
    # in url_hosts) or chat (the ONE owner inbox: every `konstant dsh` session shows it at the
    # owner's next turn, 4.0). A delivery that fails after `retries` halts the factory. `mirror`
    # ("" | "file" | "webhook", to `mirror_url`) is a second channel every escalation also goes
    # to (and the only one a "factory down" can use while the board is unreachable)
    "notify": {"kind": "stdout", "url": "", "url_hosts": [], "retries": 2, "retry_s": 1,
               "timeout_s": 10, "mirror": "", "mirror_url": ""},
    # auto-ship (docs/LEVEL5.md 5; factory/ship.py). decision_types: owner decisions at ship time
    # (5.4; owner decision Q4): jobs of these types never ship unattended. The target and branch
    # come from the goal (or [factory] defaults ship_target / ship_branch); the rest fills what a
    # goal does not name. github: `github_repo` (OWNER/REPO, passed to gh as --repo), `remote`
    # (the push URL; "" = https://github.com/<github_repo>.git), `gh` (an absolute path to the gh
    # CLI; "" = gh on konstant's trusted program dirs only). `denylist`: an extra file of
    # case-insensitive regexes for the secret scan before a push (release/denylist.local.txt is
    # used when present)
    "ship": {"decision_types": ["infra"], "post_probes": [], "github_repo": "", "remote": "",
             "gh": "", "apply_dir": "", "ship_cmd": "", "rollback_cmd": "", "denylist": "",
             "regression_only": False},
    # what a phase may see and do (konstant/confinement.py, docs/CONCEPTS.md "Confinement
    # profiles"): profile closed | open, integrity on | off, and per-capability options that
    # override the profile (network, home_read, home_write, host_write, extra_read, extra_write,
    # credentials, ssh_agent, docker_socket, host_agents); checked by confinement.parse
    "confinement": {"profile": "closed", "integrity": "on"},
    # built-in memory (konstant/memory/, docs/CONCEPTS.md "Memory"): the vault memory/ (plain
    # Markdown, Obsidian-compatible, its own git repo) and a rebuildable recall index. Recall is
    # lexical (SQLite FTS5) unless a LOCAL OpenAI-compatible embedding endpoint is named; engine
    # "chroma" needs the optional extra (pip install 'konstant[chroma]') and an endpoint
    "memory": {
        "enabled": True,
        "engine": "sqlite",            # sqlite | chroma
        "embed_endpoint": "",          # e.g. a loopback URL ending in /v1; "" = lexical recall
        "embed_model": "",             # the embedding model the endpoint serves
        "embed_api_key_env": "",       # the variable holding its key; "" = none
        "recall_limit": 8,
        "max_note_bytes": 32768,
    },
    "verify": {
        "rerun": True,
        "rerun_timeout_s": 900,
        "probe_timeout_s": 20,
        "path_roots": ["."],
        "url_hosts": ["127.0.0.1", "localhost"],
    },
}

# Tables whose keys are free-form (user data), not a schema.
_FREE_TABLES = {("harness", "env"), ("harness", "types"), ("factory", "defaults"),
                ("confinement",), ("gate", "phase_timeout_s")}
# Sections renamed outright, no alias (MC 13154): an old section name must stop the command and
# name the new home, never be accepted (a silent rename would let a stale [triage] keep steering
# the mechanism unnoticed) and never be ignored (an unknown section already fails closed: _merge).
RENAMED_SECTIONS = {"triage": "intake"}
HARNESS_NAMES = ("claude", "codex", "gemini", "dsh", "command")
TYPE_OVERRIDE_KEYS = ("name", "model", "command")


class ConfigError(Exception):
    """konstant.toml is malformed or names something unknown."""


@dataclass
class Config:
    home: Path
    data: dict = field(default_factory=lambda: copy.deepcopy(DEFAULTS))
    source: Path | None = None

    def section(self, *path: str) -> dict:
        cur = self.data
        for p in path:
            cur = cur[p]
        return cur

    @property
    def db_path(self) -> Path:
        return self.resolve(self.data["board"]["db"])

    @property
    def var(self) -> Path:
        return self.home / "var"

    @property
    def secrets_dir(self) -> Path:
        return self.var / "secrets"

    @property
    def base_url(self) -> str:
        b = self.data["board"]
        return f"http://{b['host']}:{b['port']}"

    def session_gate(self) -> dict:
        """[gate] plus `chat` ([notify] kind = "chat"): the dsh session plugin's settings."""
        return {**self.data["gate"], "chat": self.data["notify"]["kind"] == "chat"}

    def confinement(self):
        """The effective [confinement] (konstant/confinement.py)."""
        from konstant import confinement
        return confinement.parse(self.data["confinement"], self.home)

    def resolve(self, rel: str) -> Path:
        p = Path(rel)
        return p if p.is_absolute() else self.home / p


def _merge(base: dict, over: dict, where: tuple = ()) -> dict:
    out = copy.deepcopy(base)
    for key, val in over.items():
        here = where + (key,)
        name = ".".join(here)
        if key not in base:
            new = RENAMED_SECTIONS.get(key) if here == (key,) else None
            if new:
                raise ConfigError(f"{CONFIG_NAME}: section [{key}] was renamed [{new}]: move "
                                  f"your [{key}] keys to [{new}] (no alias is accepted)")
            raise ConfigError(f"{CONFIG_NAME}: unknown key '{name}'")
        default = base[key]
        if isinstance(default, dict):
            if not isinstance(val, dict):
                raise ConfigError(f"{CONFIG_NAME}: '{name}' must be a table")
            out[key] = ({**default, **val} if here == ("gate", "phase_timeout_s") else dict(val)) \
                if here in _FREE_TABLES else _merge(default, val, here)
            continue
        ok = (isinstance(val, bool) if isinstance(default, bool)
              else isinstance(val, int) and not isinstance(val, bool) if isinstance(default, int)
              else isinstance(val, type(default)))
        if not ok:
            raise ConfigError(f"{CONFIG_NAME}: '{name}' must be {type(default).__name__}, "
                              f"got {type(val).__name__} {val!r}")
        if isinstance(default, list) and not all(isinstance(x, str) for x in val):
            raise ConfigError(f"{CONFIG_NAME}: '{name}' must be a list of strings")
        out[key] = val
    return out


def is_loopback(host: str) -> bool:
    return host in LOOPBACK or host.startswith("127.")


def check_host(host: str, allow_remote: bool, where: str) -> None:
    if not is_loopback(host) and not allow_remote:
        raise ConfigError(f"{where}: host {host!r} is not loopback: the board speaks plain HTTP "
                          "with bearer tokens; set [board] allow_remote = true to accept that "
                          "(and put TLS in front of it)")


def _validate(data: dict, path) -> None:
    """Value checks the type merge cannot express (REVIEW F-24, F-32)."""
    b = data["board"]
    if not 1 <= b["port"] <= 65535:
        raise ConfigError(f"{path}: [board] port = {b['port']}: must be 1-65535")
    check_host(b["host"], b["allow_remote"], f"{path}: [board]")
    check_harness(data["harness"], path)
    for k, v in data["gate"]["phase_timeout_s"].items():
        if isinstance(v, bool) or not isinstance(v, int) or not 60 <= v <= 7 * 86400:
            raise ConfigError(f"{path}: [gate.phase_timeout_s] {k} = {v!r}: seconds, 60-604800")
    check_holdout(data["holdout"], path)
    check_factory(data, path)
    check_memory(data["memory"], path)
    check_intake(data, path)
    from konstant import confinement
    try:
        confinement.parse(data["confinement"], Path(path).parent)
    except confinement.ConfinementError as exc:
        raise ConfigError(f"{path}: [confinement] {exc}") from None


GOAL_ROLES = ("owner", "orchestrator")
NOTIFY_KINDS = ("stdout", "file", "webhook", "chat")


def check_factory(data: dict, path) -> None:
    """[factory], [notify], [ship] and the scenario writer's harness (docs/LEVEL5.md 4, 6.3)."""
    roles = data["factory"]["goal_roles"]
    bad = [r for r in roles if r not in GOAL_ROLES]
    if bad or "owner" not in roles:
        raise ConfigError(f"{path}: [factory] goal_roles = {roles!r}: owner, optionally "
                          "orchestrator (a phase acts as worker and never files a goal)")
    from konstant.factory import goal as goal_mod
    try:
        goal_mod.check_defaults(data["factory"]["defaults"])
    except goal_mod.GoalError as exc:
        raise ConfigError(f"{path}: [factory] defaults: {exc}") from None
    n = data["notify"]
    if n["kind"] not in NOTIFY_KINDS:
        raise ConfigError(f"{path}: [notify] kind = {n['kind']!r}: one of "
                          f"{', '.join(NOTIFY_KINDS)}")
    if n["kind"] == "webhook" or n["url"]:
        from konstant.factory.notify import check_url
        why = check_url(n["url"], n["url_hosts"])
        if why:
            raise ConfigError(f"{path}: [notify] {why}")
    from konstant.factory.notify import MIRROR_KINDS, check_url
    if n["mirror"] not in MIRROR_KINDS:
        raise ConfigError(f"{path}: [notify] mirror = {n['mirror']!r}: \"\", \"file\" or "
                          "\"webhook\"")
    if n["mirror"] == "webhook":
        why = check_url(n["mirror_url"] or n["url"], n["url_hosts"])
        if why:
            raise ConfigError(f"{path}: [notify] mirror_url: {why}")
    for key, lo, hi in (("retries", 0, 10), ("retry_s", 0, 300), ("timeout_s", 1, 300)):
        if not lo <= n[key] <= hi:
            raise ConfigError(f"{path}: [notify] {key} = {n[key]}: must be {lo}-{hi}")
    f = data["factory"]
    for key, lo, hi in (("tick_s", 1, 3600), ("stall_after_s", 1, 30 * 86400),
                        ("down_after_s", 10, 7 * 86400), ("max_follow_ups", 1, 10)):
        if not lo <= f[key] <= hi:
            raise ConfigError(f"{path}: [factory] {key} = {f[key]}: must be {lo}-{hi}")
    check_ship(data["ship"], path)
    w = data["holdout"]["writer_harness"]
    if w and w not in HARNESS_NAMES:
        raise ConfigError(f"{path}: [holdout] writer_harness = {w!r}: one of "
                          f"{', '.join(HARNESS_NAMES)} or empty")
    m = data["holdout"]["writer_model"]
    if m and not _MODEL.fullmatch(m):
        raise ConfigError(f"{path}: [holdout] writer_model = {m!r} is not a model name")


def check_ship(s: dict, path) -> None:
    """[ship] (factory/ship.py): a typo here must not ship somewhere else."""
    where = f"{path}: [ship]"
    if s["github_repo"] and not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
                                             s["github_repo"]):
        raise ConfigError(f"{where} github_repo = {s['github_repo']!r}: OWNER/REPO")
    if s["gh"] and not os.path.isabs(s["gh"]):
        raise ConfigError(f"{where} gh must be an absolute path (konstant never takes gh from "
                          "PATH: a phase could plant one there)")
    if not all(p.lstrip().startswith("PROBE:") for p in s["post_probes"]):
        raise ConfigError(f"{where} post_probes must be `PROBE: ...` lines")


def check_intake(data: dict, path) -> None:
    from konstant.intake import tiers
    why = tiers.check_config(data)
    if why:
        raise ConfigError(f"{path}: {why}")


MEMORY_ENGINES = ("sqlite", "chroma")


def check_memory(m: dict, path) -> None:
    """[memory] (konstant/memory/): a typo must not silently turn recall into something else."""
    where = f"{path}: [memory]"
    if m["engine"] not in MEMORY_ENGINES:
        raise ConfigError(f"{where} engine = {m['engine']!r}: one of {', '.join(MEMORY_ENGINES)}")
    url = r"https?://[^\s/\"'\\]+(/[^\s\"'\\]*)?"
    if m["embed_endpoint"] and not re.fullmatch(url, m["embed_endpoint"]):
        raise ConfigError(f"{where} embed_endpoint must be an http(s) URL")
    if bool(m["embed_endpoint"]) != bool(m["embed_model"]):
        raise ConfigError(f"{where} embed_endpoint and embed_model go together (both set: hybrid "
                          "recall; both empty: lexical)")
    if m["embed_model"] and not _MODEL.fullmatch(m["embed_model"]):
        raise ConfigError(f"{where} embed_model = {m['embed_model']!r} is not a model name")
    if m["embed_api_key_env"] and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",
                                                   m["embed_api_key_env"]):
        raise ConfigError(f"{where} embed_api_key_env must be an environment variable name")
    if m["engine"] == "chroma" and not m["embed_endpoint"]:
        raise ConfigError(f"{where} engine = \"chroma\" needs embed_endpoint + embed_model (its "
                          "own default embedding downloads a model: konstant stays offline)")
    for key, lo, hi in (("recall_limit", 1, 50), ("max_note_bytes", 256, 1048576)):
        if not lo <= m[key] <= hi:
            raise ConfigError(f"{where} {key} = {m[key]}: must be {lo}-{hi}")


def check_holdout(h: dict, path) -> None:
    for key in ("min_per_job", "max_failed_rounds", "run_timeout_s", "author_attempts"):
        if h[key] < 1:
            raise ConfigError(f"{path}: [holdout] {key} = {h[key]}: must be >= 1")
    if h["author_attempts"] > 10:
        raise ConfigError(f"{path}: [holdout] author_attempts = {h['author_attempts']}: must be "
                          "<= 10 (each attempt is a model phase)")
    store = h["store"]
    if store != "var/holdout" and not os.path.isabs(store):
        raise ConfigError(f"{path}: [holdout] store = {store!r}: var/holdout (masked in every "
                          "jail) or an absolute path outside the workspace")


_MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@+-]*")


def check_harness(h: dict, path) -> None:
    """[harness] values a typo must not silently change (docs/HARNESSES.md)."""
    where = f"{path}: [harness]"
    rows = [("", h)] + [(f".types.{t}", v) for t, v in h["types"].items()]
    for suffix, row in rows:
        if suffix and not isinstance(row, dict):
            raise ConfigError(f"{where}{suffix} must be a table (name, model, command)")
        if suffix:
            unknown = set(row) - set(TYPE_OVERRIDE_KEYS)
            if unknown:
                raise ConfigError(f"{where}{suffix}: unknown key '{sorted(unknown)[0]}' "
                                  f"(allowed: {', '.join(TYPE_OVERRIDE_KEYS)})")
            bad = [k for k, v in row.items() if not isinstance(v, str)]
            if bad:
                raise ConfigError(f"{where}{suffix}: '{bad[0]}' must be a string")
        name = row.get("name", "")
        if (name or not suffix) and name not in HARNESS_NAMES:
            raise ConfigError(f"{where}{suffix}: name = {name!r}: must be one of "
                              f"{', '.join(HARNESS_NAMES)}")
        model = row.get("model", "")
        if model and not _MODEL.fullmatch(model):
            raise ConfigError(f"{where}{suffix}: model = {model!r} is not a model name")
    ep = h["endpoint"]
    url = r"https?://[^\s/\"'\\]+(/[^\s\"'\\]*)?"
    if ep["base_url"] and not re.fullmatch(url, ep["base_url"]):
        raise ConfigError(f"{where}.endpoint: base_url must be an http(s) URL")
    if ep["api_key_env"] and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", ep["api_key_env"]):
        raise ConfigError(f"{where}.endpoint: api_key_env must be an environment variable name")
    ep = h.get("env_passthrough", [])
    if not isinstance(ep, list) or not all(isinstance(x, str)
            and re.fullmatch(r"[A-Za-z_]\w*\*?", x) for x in ep):
        raise ConfigError(f"{where} env_passthrough must be a list of NAME or NAME* prefixes")


def find_home(explicit_config: str | None = None, cwd: Path | None = None) -> Path:
    if explicit_config:
        return Path(explicit_config).resolve().parent
    env = os.environ.get("KONSTANT_HOME", "").strip()
    if env:
        return Path(env).resolve()
    here = (cwd or Path.cwd()).resolve()
    for d in (here, *here.parents):
        if (d / CONFIG_NAME).is_file() or (d / "var" / "board.db").is_file():
            return d
    raise ConfigError("no konstant workspace here: set KONSTANT_HOME, pass --config, or run "
                      "inside an installed konstant folder")


def load(home: Path | None = None, config_path: str | None = None) -> Config:
    home = home if home is not None else find_home(config_path)
    path = Path(config_path).resolve() if config_path else home / CONFIG_NAME
    data = copy.deepcopy(DEFAULTS)
    if path.is_file():
        try:
            raw = _toml.loads(path.read_text(encoding="utf-8"))
        except _toml.TOMLDecodeError as exc:
            raise ConfigError(f"{path}: {exc}") from exc
        data = _merge(DEFAULTS, raw)
        _validate(data, path)
        return Config(home=home, data=data, source=path)
    if config_path:
        raise ConfigError(f"config file not found: {path}")
    return Config(home=home, data=data, source=None)
