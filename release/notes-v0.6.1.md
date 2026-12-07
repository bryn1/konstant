# konstant v0.6.1 — the recall envelope; researcher jails survive uv venvs

Two small things the 0.6.0 known limits left on the table, shipped honestly: recall now tells
you what it could not see before you weigh its hits, and research phases work again when the
Python interpreter comes from a uv-style install.

## What shipped

**The recall envelope**

- Every memory recall — the board service, the factory's read-only memory view, the MCP tools
  and the intake card's PRIOR WORK note — answers with four keys beside the flat ones:
  `evidence` (the labelled hits), `derived` (how they were ranked), `limitations` (what this
  recall itself could not see: a fallback mode, a pool scope, the top-N cut, notes it does not
  serve) and `unknowns` (what it could not answer and the board may still hold). The lists are
  computed from each recall's own state, never fixed text: a hit is a lead to verify, and what
  the recall could not see now stands in front of the hits.
- Additive then: `hits` and `mode` kept working and nothing a consumer read before broke.
  The flat `hits` alias retired in its own named release (MC 13184).
- Store hygiene now ships in the MCP instructions as text — never store a secret, a line
  number or a live count. A text rule, not a scanner: the scanner is a named defer.

**Researcher jails survive uv venvs**

- An interpreter reached through an intermediate symlink under `$HOME` (uv's standalone
  installs) matched none of the jail's keep-roots, so the symlink was masked and the sandbox
  tmpfs-mounted the real interpreter directory behind it: the researcher died at `execvp` and
  the task ended state `empty`, no error. The jail now matches kept roots against each path's
  `realpath` too — symlink-free trees are untouched, where the two paths are identical.

## Upgrade

```sh
pip install -U konstant        # or: rerun the one-line installer
curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash
```

Nothing in 0.6.1 changes a config key or a generated surface, and memory MCP consumers may
adopt the envelope keys at leisure — it is additive. Upgrading from before v0.6.0 still means
re-generating your harness surfaces (`bin/konstant agents sync`): that release's skill renames
were the breaking change. `bin/konstant doctor` reports the state after upgrading. Full
details: [CHANGELOG.md](CHANGELOG.md).

## Known limits

- The envelope stated "no supersede information" until the supersede-drop landed (MC 13184):
  at this release a hit a later note overtook was still listed, and the envelope said so.
- The flat `hits` alias stayed until its own named removal, which landed with MC 13184;
  both keys shipped meanwhile.
- The default harness remains `claude`; `dsh` is documented and selectable — the open product
  decision it has been since 0.6.0.
- Release assets are verified by same-origin `sha256` sidecars, not signatures.
