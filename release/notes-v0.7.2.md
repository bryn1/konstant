# konstant v0.7.2 — the scan names the metadata plane

The release scan inspects packaged content. A history-wide manual sweep found a plane it never
named: personal-address author metadata carried in git metadata — this repo's own history among
them. This release ships the mechanism that names the plane. The release build now censuses
commit author metadata into the scan report, honestly as a census: it names, it warns, it gates
nothing.

## What shipped

**The AUTHORS metadata census**

- `dist/SCAN-REPORT.txt` gains an `AUTHORS` section: the distinct commit author emails
  reachable from HEAD (`git log --format=%ae`), each with its count.
- A `WARN:` row names any author on a consumer free-mailbox domain (gmail/outlook/hotmail/
  yahoo/protonmail/icloud — exact domain, case-insensitive) as personal-address metadata and
  states the consumer's choices: ship a noreply author, or rewrite history.
- Warning-only. A `WARN:` never becomes a finding: `RESULT:` and the build exit do not move,
  and a non-repo or commit-less tree says so instead of crashing.
- Honest framing: the sweep found no scan bug — the scan always scanned content, and content
  is still the scanned plane. Commit metadata was the plane nobody named; the census names it.

## Upgrade

```sh
pip install -U konstant        # or: rerun the one-line installer
curl -fsSL https://github.com/bryn1/konstant/releases/latest/download/get.sh | bash
```

Nothing in 0.7.2 changes a config key or a generated surface; a build that passed or failed
before passes or fails exactly the same — the census only adds report lines. `bin/konstant
doctor` reports the state after upgrading. Full details: [CHANGELOG.md](CHANGELOG.md).

## Known limits

- Metadata is censused, not scanned: the census names and counts author emails, it inspects
  no content — content remains the scanned plane.
- The flat recall `hits` alias removal and the supersede-drop were still deferred at this
  release, as in 0.7.1: the envelope stated "no supersede information" until the drop landed.
  Both have since resolved with MC 13184 — the drop landed and the flat alias retired,
  `evidence` being the single hit list.
- The default harness remains `claude`; `dsh` is documented and selectable — the open product
  decision it has been since 0.6.0.
- Release assets are verified by same-origin `sha256` sidecars, not signatures.
