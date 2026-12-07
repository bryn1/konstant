# konstant v0.7.0 — one word per mechanism

The size-tier / intake-card / closed-researcher mechanism now answers to one word: **intake**,
the word the repo already speaks (intake card, factory intake). On real boards "triage" means
claiming workspaces before bulk grooming — konstant-trained users carried the wrong word out.
This release renames the mechanism everywhere, hard, with no alias.

## What shipped

**One word per mechanism**

- The module, the board API, the docs sections, the catalog, the tests and the migration file
  all moved to the repo's own intake vocabulary (table below). Databases are unaffected: the
  migrator keys on the numeric version, so applied DBs never see the old filename again.
- The config section `[triage]` became `[intake]`, keys unchanged, no alias mechanism: the
  tool refuses a stale config and names the new home — `konstant.toml: section [triage] was
  renamed [intake]: move your [triage] keys to [intake] (no alias is accepted)`.

**Honest hygiene gates**

- A file whose first line starts with `#!` counts as source whatever its extension: the
  extensionless `bin/konstant` class of executables is now length-gated; both legs of the
  hygiene rule were blind to it before.
- `[gate.hygiene]` carries exactly the two wired thresholds `{hard, grown}`: the dead
  `target` and `tests` knobs — validated, consumed by nothing — are deleted, and naming a
  removed or unknown hygiene key now fails closed.

## Breaking change

| old | new |
|---|---|
| config section `[triage]` | `[intake]` (keys `fanout_min`, `prior_limit`, `research` unchanged) |
| `src/konstant/triage/` | `src/konstant/intake/` |
| `src/konstant/board/api/triage.py` | `src/konstant/board/api/intake.py` |
| `tests/triage/` | `tests/intake/` |
| migration `0006_triage.sql` | `0006_intake.sql` (number-keyed: applied DBs unaffected) |
| docs "Triage" section | "Intake" (disambiguation line keeps the real-board sense) |

Kept as-is: the skills `findings-triage` and `security-scan-triage` — different, real meanings.

## Upgrade

```sh
pip install -U konstant        # or: rerun the one-line installer
curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash
```

**Rename `[triage]` to `[intake]` in your `konstant.toml`** — the only config change in this
release; the tool states exactly this on first run with a stale file. `bin/konstant doctor`
reports the state after upgrading. Full details: [CHANGELOG.md](CHANGELOG.md).

## Known limits

- The flat recall `hits` alias removal and the supersede-drop were still deferred at this
  release, as in 0.6.1: the envelope stated "no supersede information" until the drop landed.
  Both have since resolved with MC 13184 — the drop landed and the flat alias retired,
  `evidence` being the single hit list.
- The default harness remains `claude`; `dsh` is documented and selectable — the open product
  decision it has been since 0.6.0.
- Release assets are verified by same-origin `sha256` sidecars, not signatures.
