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

## Revision recovery and isolated draft compilation

`publication:project -- history PROJECT` inventories content-addressed Markdown snapshots. Use `save PROJECT --input FILE --expected-sha256 DIGEST` to reject a stale edit, and `restore-revision PROJECT --revision OLD_DIGEST --expected-sha256 CURRENT_DIGEST` to restore explicitly. Revisions preserve content rather than chronological approvals. Use one trusted writer at a time; the optimistic check is not a cross-process lock. Snapshots include revision files.

`npm run publication:compile -- PROJECT --provider TRUSTED_BOOKSMITH_CHECKOUT --revision FULL_COMMIT_SHA --source-digest SOURCE_SHA256 --epoch UNIX_SECONDS` copies the exact stored LaTeX source into a fresh proof workspace and extracts three fixed Booksmith scripts from the pinned commit. It invokes the reproducible XeLaTeX builder and checks both output hashes, source identity, log and quality evidence. The canonical draft can be untagged; this is not the PDF/UA-2 edition. Sparse-page findings remain editorial review items. No publication or external sync command is invoked. The explicit provider and LaTeX source must be trusted: disabling shell escape and rejecting project latexmk configuration are not a filesystem sandbox. Proof workspaces and failure logs are retained locally; monitor storage. Next: link editable source revisions to new canonical exports, integrate accessible compilation and UI, and test interrupted recovery on Android.

## Derivative LaTeX revisions and accessible proof compilation

`npm run publication:latex-edit -- PROJECT --parent SOURCE_SHA256 --file chapters/example.tex --input EDITED_FILE --expected-sha256 ORIGINAL_FILE_SHA256` creates a new immutable-by-convention source directory plus a parent-linked provenance receipt. Only existing UTF-8 .tex/.bib files may be replaced. The verified parent remains untouched. The operator supplies the exact base and replacement; this does not choose or approve an editorial change. Interrupted writes may leave an orphaned derivative or empty receipt, requiring inspection; use one trusted writer and retain snapshots.

`npm run publication:accessible -- PROJECT --proof VERIFIED_CANONICAL_BUILD_DIRECTORY --provider TRUSTED_BOOKSMITH_CHECKOUT --revision FULL_COMMIT --slug BOOKSMITH_COMPATIBILITY_SLUG` rechecks the canonical proof and source digest, extracts the pinned accessibility provider, and produces new inventory, MathML proposals, two deterministic tagged builds, machine PDF/UA-2 evidence and a pending human-review queue. Use a provider revision supporting --evidence-dir and the correct slug for manuscript-specific transformations. Requires local LuaHBTeX, latexmk, Pandoc, pypdf and veraPDF. The existing imported edition is not replaced. Source association applies to the chosen LaTeX snapshot, not the Markdown draft. No semantic review or publication authorization is granted. This adapter targets mathematical manuscripts supported by the Booksmith external-MathML path; other documents require additional compatibility work. The provider and local source must be trusted; this is not a sandbox. Native end-to-end execution and independent acceptance are required.
