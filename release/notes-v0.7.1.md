# konstant v0.7.1 — the ship identity guard

One agent, one identity per repo; a person's identity is never used by an agent or a cron. That
doctrine governed how konstant writes commits; from this release it is enforced at the ship
surfaces themselves: every ship refuses, by commit id, anything not carrying konstant's own
agent identity — and nothing can approve its way past the guard.

## What shipped

**The ship identity guard**

- `shiprules.identity_rule` checks the commit about to be pushed — author and committer — and
  refuses it BY NAME unless it carries konstant's own identity. It is wired on both sides of
  the guard: the factory's ship prepare and the board's ships API. An unreadable ship commit
  fails closed: nothing is pushed.
- The guard is never approvable. The 5.4 decision rules go green when the owner approves the
  exception; identity is not a decision row — a person's identity entering a shipped history
  is not something anyone can wave through.
- Honest framing: this line never rewrote anyone's author email, and still does not — every
  target has always shipped konstant's own squash commit, and a job's own history never
  leaves the host. The guard makes that permanence explicit and machine-enforced. A
  third-party-authored commit survives byte-identical where it was made; it simply is not
  what ships.
- Factory e2e re-pinned to identity per pushed commit: shipped history is asserted
  commit-by-commit to carry only konstant's identity plus the forge's own merge bot on a
  platform merge (the platform's identity, never a person's), and the seeded foreign author
  on the base is asserted untouched after every ship.

## Upgrade

```sh
pip install -U konstant        # or: rerun the one-line installer
curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash
```

Nothing in 0.7.1 changes a config key or a generated surface; a job that shipped as konstant's
own squash before ships exactly as before. `bin/konstant doctor` reports the state after
upgrading. Full details: [CHANGELOG.md](CHANGELOG.md).

## Known limits

- The flat recall `hits` alias removal and the supersede-drop were still deferred at this
  release, as in 0.7.0: the envelope stated "no supersede information" until the drop landed.
  Both have since resolved with MC 13184 — the drop landed and the flat alias retired,
  `evidence` being the single hit list.
- The default harness remains `claude`; `dsh` is documented and selectable — the open product
  decision it has been since 0.6.0.
- Release assets are verified by same-origin `sha256` sidecars, not signatures.
