"""Ship identity (MC 13170): the identity on a ship is the pushing agent, never a person.

The owner doctrine (one agent, one identity per repo; an agent's personal identity is never
used by an agent or a cron) is enforced as a hard refusal at ship time: the commit about to
be pushed must carry konstant's own identity. Nothing is ever REWRITTEN - a third party's
commit survives a ship byte-identical and untouched (it simply never leaves the host: every
target ships konstant's own squash commit, shiprepo.squash). Red rows: a planted third-party
author on the ship commit is refused BY NAME; an unreadable ship commit fails closed. Green
rows: konstant's squash passes; a third-party-authored verified commit survives untouched;
the guard mutates no object.
"""
from __future__ import annotations

import os
import subprocess

from konstant.factory import shiprepo, shiprules

AGENT = shiprepo.IDENT["GIT_AUTHOR_EMAIL"]          # the one identity konstant ships as
OTHER = "someone@elsewhere.example"                 # a seeded third-party author


def git(repo, *args, env: dict | None = None) -> str:
    e = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
    e.update(env or {})
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          check=True, env=e).stdout.strip()


def commit_as(repo, name: str, email: str, msg: str, file: str = "b.py") -> str:
    """A commit authored AND committed as `name <email>`: the seeded foreign author."""
    env = {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email,
           "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email}
    (repo / file).write_text(f"print({file!r})\n")
    git(repo, "add", file, env=env)
    git(repo, "commit", "-qm", msg, env=env)
    return git(repo, "rev-parse", "HEAD")


class _Cfg:
    def __init__(self, home):
        self.home = home


def _target(tmp_path):
    """A target whose tip is authored by a seeded third party; -> (base, their commit)."""
    t = tmp_path / "target"
    subprocess.run(["git", "init", "-q", "-b", "main", str(t)], check=True)
    (t / "a.py").write_text("print('a')\n")
    base_env = {"GIT_AUTHOR_NAME": "base", "GIT_AUTHOR_EMAIL": "base@example.com",
                "GIT_COMMITTER_NAME": "base", "GIT_COMMITTER_EMAIL": "base@example.com"}
    git(t, "add", "-A", env=base_env)
    git(t, "commit", "-qm", "base", env=base_env)
    base = git(t, "rev-parse", "HEAD")
    return base, commit_as(t, "someone", OTHER, "theirs", "seed.py")


# --- red: the guard refuses an identity that is not konstant's, by name ----------------------

def test_identity_rule_refuses_a_planted_third_party_author_red(tmp_path):
    pre, theirs = _target(tmp_path)
    repo = shiprepo.ensure(_Cfg(tmp_path), "p", tmp_path / "target")
    # plant by hand: the verified tree on the base, written as the third party (what a
    # regression of the ship mechanism would push)
    head = git(tmp_path / "target", "commit-tree", f"{theirs}^{{tree}}", "-p", pre, "-m", "x",
               env={"GIT_AUTHOR_NAME": "someone", "GIT_AUTHOR_EMAIL": OTHER,
                    "GIT_COMMITTER_NAME": "someone", "GIT_COMMITTER_EMAIL": OTHER})
    shiprepo.transfer(tmp_path / "target", repo, head)
    rules = shiprules.identity_rule(repo, head)
    assert len(rules) == 1 and rules[0][0] == "identity" and not rules[0][1]
    reason = rules[0][2]
    assert head[:12] in reason and OTHER in reason and AGENT in reason


def test_identity_rule_fails_closed_on_an_unreadable_ship_commit_red(tmp_path):
    pre, _theirs = _target(tmp_path)
    repo = shiprepo.ensure(_Cfg(tmp_path), "p", tmp_path / "target")
    rules = shiprules.identity_rule(repo, "f" * 40)     # malformed/missing: refuse, never ship
    assert rules and rules[0][0] == "identity" and not rules[0][1]
    assert "refused" in rules[0][2]


# --- green: konstant ships its own identity; foreign authors survive untouched ---------------

def test_identity_rule_passes_konstant_squash_green(tmp_path):
    pre, theirs = _target(tmp_path)
    cfg = _Cfg(tmp_path)
    repo = shiprepo.ensure(cfg, "p", tmp_path / "target")
    shiprepo.import_from_clone(cfg, repo, tmp_path / "target", theirs)
    head = shiprepo.squash(repo, theirs, pre, "job 1")
    assert [r[1] for r in shiprules.identity_rule(repo, head)] == [True]


def test_a_third_party_verified_commit_survives_the_guard_untouched(tmp_path):
    """The retired behavior is GONE: no author email of anyone is ever rewritten at ship time.
    A verified commit authored by a third party keeps its exact bytes; konstant ships its own
    squash commit and nothing else."""
    pre, theirs = _target(tmp_path)
    cfg = _Cfg(tmp_path)
    repo = shiprepo.ensure(cfg, "p", tmp_path / "target")
    shiprepo.import_from_clone(cfg, repo, tmp_path / "target", theirs)
    before = shiprepo.read_batch(repo, [theirs])[theirs][1]
    head = shiprepo.squash(repo, theirs, pre, "job 1")
    rules = shiprules.identity_rule(repo, head)
    assert rules[0][1] is True
    assert shiprepo.read_batch(repo, [theirs])[theirs][1] == before      # byte-identical
    assert OTHER.encode() in before                                      # still theirs
    raw = shiprepo.read_batch(repo, [head])[head][1]
    assert OTHER.encode() not in raw and AGENT.encode() in raw           # konstant pushed
