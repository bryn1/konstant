# konstant v0.5.0 — the honesty release

A claim you can check beats a claim that sounds good: the board fails loud instead of
claiming a start it did not earn, CI grades every release tag on the tag itself, and the
test suite is green again on the contract v0.4.0 actually shipped.

## What shipped

**Board honesty**

- `board start` now probes the port before spawning: when it is held by another server it
  exits 1 naming the port and leaves no stale pidfile. Previously the health poll could
  pass on the *other* server's `/health` and the command exited 0 claiming success.

**Suite green again**

- The test goldens across the gate, factory, review and surface suites re-synced to the
  shipped plan-challenge contract: v0.4.0 shipped with 33 tests red because those goldens
  still encoded the pre-plan-challenge phase order. Every moved expectation was reproduced
  against the shipped runner first — no blanket re-green.
- `pip install -e '.[dev]'` from the docs runs the suite again (the dev extras now declare
  `httpx2`, which starlette >= 1.7's `TestClient` imports).

**The project obeys its own laws**

- The gate runner split (`runner.py` 401 → 254 lines + `prompts.py` 166, a pure move proven
  line-by-line) so konstant's own 400-line hygiene law passes on konstant's own source.
- A README ↔ catalog consistency test binds README's task-type count and table rows to
  `catalog/types.yaml`: docs can no longer drift from the shipped catalog silently.

**Catalog**

- The `hygiene` role agent (consistency and de-staling sweeps over docs, registries and
  indexes) and the `file-a-child-card` skill (a sub-step becomes a tracked child job with a
  verifier-settleable DoD) — both built on the existing board and gate mechanisms. The
  catalog now holds 14 agents.

**CI**

- Every release tag is graded by the test matrix on the tag itself (`on.push` gains
  `tags: ["v*"]`). A tag is not GA unless its suite ran on the tag.

## Known limits

- The skill catalog still carries duplicated same-subject pairs (`adr`/`adr-authoring`,
  `test-quality`/`test-quality-audit`, `workspace-convention`/`workspace-layout`, and
  three more); deduping them is planned for 0.6.
- The default harness remains `claude`; `dsh` is documented and selectable, and which
  name is the default is an open product decision.
- Release assets are verified by same-origin `sha256` sidecars, not signatures.

## Upgrade

```sh
pip install -U konstant        # or: rerun the one-line installer
curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash
```

Nothing in this release changes a config key or a stored format; `bin/konstant doctor`
reports the state after upgrading. Full details: [CHANGELOG.md](CHANGELOG.md).

## Post-release note (2026-12-06)

The first tag-triggered CI run on v0.5.0 caught one pre-v0.4.0 golden on the
shell end-to-end path that pytest never runs (`tests/e2e/factory.sh` pinned
`[gate] max_resumes = 0`, so the plan-challenge stale-pin refresh was refused
and the level-5 goal loop reported "greeter stuck"). Fixed on main in
f06185a; the shipped artifact itself (board, gate, catalog) was unaffected —
the pytest legs on the tag were green (1980 passed).
