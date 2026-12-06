# konstant v0.6.0 — one skill per concern

The catalog now teaches what it already preached: `catalog/doctrine/base.md` says *replace, do
not add beside*, and v0.6.0 applies that law to the catalog itself — nine duplicated same-subject
skill pairs collapse into one canonical skill each, so a concern has exactly one name to point at.

## What shipped

**One skill per concern**

- Nine duplicated pairs merged, each canonical file the union of the pair; the canonical choice
  and the substance folded in are documented in the merge commits. The catalog went from
  53 skills to 44; generated surfaces from 64 to 55.

| canonical | merged away (gone) |
|---|---|
| `adr` | `adr-authoring` |
| `exposure-gate` | `external-exposure-gate` |
| `fan-out` | `subagent-fanout` |
| `reuse-first` | `reuse-research-gate` |
| `skill-authoring` | `skill-creation-gate` |
| `test-quality` | `test-quality-audit` |
| `security-review` | `security-review-reasoning` |
| `verify` | `workflow-verify` |
| `workspace-layout` | `workspace-convention` |

- `security-review` gained its specifics back: the literal shell/template-injection and XXE sink
  names and the deny-by-default firewall question, present only in the merged-away twin, were
  restored to the canonical file — a merge may fold names, not lose substance.

## Breaking change

The right-hand column above disappears from the catalog, `catalog/types.yaml` and every
generated surface. Anything referencing a merged-away name — skill lists, prose pointers, or
harness surfaces generated before this release — must move to the canonical name.

## Upgrade

```sh
pip install -U konstant        # or: rerun the one-line installer
curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash
```

**Re-generate your harness surfaces after upgrading**: generated skill files embed the old
names, so run `bin/konstant agents sync` in each workspace. `bin/konstant doctor` reports the
state after upgrading. Full details: [CHANGELOG.md](CHANGELOG.md).

## Known limits

- The default harness remains `claude`; `dsh` is documented and selectable, and which name is
  the default is an open product decision.
- Release assets are verified by same-origin `sha256` sidecars, not signatures.
- One test-environment note, stated exactly: `tests/triage/test_research.py` fails under one
  standalone python 3.12.13 interpreter (a uv-built one) while passing in the CI 3.10 + 3.12
  matrix and in the release venv — a test-environment sensitivity to investigate post-release,
  not a shipped-artifact defect.
