# konstant v0.8.0 — memory v2: supersede-drop in, flat-hits out

The recall envelope's two named deferrals land together. A stored note can now declare what it
retires, and recall drops the retired notes before you ever weigh them — and the flat `hits`
alias, which 0.6.1 promised to retire in its own named release, is gone. The alias removal is
the breaking change, and the reason this is 0.8.0 and not a patch.

## What shipped

**The supersede-drop**

- `memory store --supersedes <path>` (MCP `kb_store`: `supersedes`) records what the stored note
  supersedes. An unknown, unreadable or own-target id refuses the store fail-loud, naming it —
  nothing lands silently.
- Recall excludes superseded notes from `evidence` and states the count in `limitations`
  ("N superseded note(s) excluded"). A note is superseded by any later note that names it, in
  any readable pool — cross-pool by design, every pool counts.
- The state is computed, never fixed text: the v1 hardcoded "no supersede information" unknown
  is gone. All four producer surfaces — the board route, the scenario writer's view, the MCP
  tools, the intake card's PRIOR WORK note — show the same drop through the shared wrap.

## Breaking change

The flat `hits` alias is removed; `evidence` is the single hit list. The envelope keys
(`evidence`/`derived`/`limitations`/`unknowns`) and `mode`/`pools`/`shared` (and `query`) stay.
The migration is one line:

```python
# through 0.7.2 — two names for the same list
paths = [h["path"] for h in r["hits"]]

# from 0.8.0 — one hit list
paths = [h["path"] for h in r["evidence"]]
```

## Upgrade

```sh
pip install -U konstant        # or: rerun the one-line installer
curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash
```

**If your code read the flat `hits` key of a recall result, read `evidence` instead** — konstant's
own board, MCP tools and intake reader already do. Stored notes are unaffected: the cache
reindexes itself, it is a cache. `bin/konstant doctor` reports the state after upgrading. Full
details: [CHANGELOG.md](CHANGELOG.md).

## Known limits

- The drop is disclosed as a count, not per note: `limitations` says how many superseded notes
  were excluded, not which ones.
- Supersede is cross-pool by design — a note in any readable pool can retire a note in another.
- The default harness remains `claude`; `dsh` is documented and selectable — the open product
  decision it has been since 0.6.0.
- Release assets are verified by same-origin `sha256` sidecars, not signatures.
