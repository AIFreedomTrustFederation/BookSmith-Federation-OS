# Phase 1 — Local publication foundation

This phase extends the local-first draft project on the existing Phase 1 PR. Phase 0 independent acceptance remains a separate requirement. Nothing here authorizes external sync, release, rights or price changes.

## Executable local lifecycle

Run from a trusted exact-revision Federation OS checkout:

```bash
npm run publication:test
npm run publication:project -- create /path/to/new-draft --title "Publication title"
npm run publication:project -- save /path/to/new-draft --input /path/to/manuscript.md
npm run publication:project -- read /path/to/new-draft
npm run publication:evidence -- /path/to/new-draft /path/to/booksmith-acceptance
npm run publication:source -- /path/to/new-draft /path/to/canonical-latex-export PDF_SHA256
npm run publication:snapshot -- export /path/to/new-draft /path/to/new-snapshot.zip
npm run publication:snapshot -- restore /path/to/new-snapshot.zip /path/to/new-restored-draft
```

The evidence importer consumes the successful Booksmith mathematical PDF/UA-2 acceptance run, verifies both PDF hashes and cross-checks ordered attachment and validator report evidence. It stores one identical PDF and supporting reports under verification/<pdf-sha256>. This is a local evidence receipt, not independent validation of the validator implementation, not mathematical or human accessibility approval, and not proof that an imported PDF was built from the current OS draft. Source association is a separate operation: publication:source checks the exact canonical LaTeX digest and preserves a local source snapshot; the draft Markdown remains distinct. Use only trusted local acceptance directories.

Snapshots include the project manifest and regular files within the declared project folders; empty nested directories are not retained. The snapshot inventory checks every file's size and digest, and restoration rejects path traversal, links, duplicate names, unexpected files and overwritten destinations. Limits: 10,000 files, 512 MiB uncompressed payload. Export uses exclusive destination reservation and atomic replacement, with no hard-link dependency on Android. A handled replacement failure removes its reservation; abrupt process termination or power loss before replacement may leave an empty destination reservation and a staged archive. Inspect those files before removing or retrying; an empty reservation is not a successful snapshot. Snapshots are private local archives, not encrypted backups, authenticated signatures or remote synchronization. Use a trusted, quiescent local workspace and do not import untrusted executables.

## Acceptance checklist

- Create, edit, save and reopen a real local draft.
- Recover a fresh project from a portable snapshot; compare identity and all file digests.
- Import a real Booksmith candidate's technical evidence; reject tampering and stale evidence.
- Associate the exact LaTeX source and proof with publication:source; next, run the provider through a bounded local compile adapter.
- Next: expose the lifecycle in the workspace UI, with accessible controls and honest recovery states.
- Next: exercise interrupted builds, restore after failure, and exact-revision full CI; conduct independent Phase 0 and Phase 1 review.

The CLI implementation is a first vertical slice, not final Phase 1 acceptance.
