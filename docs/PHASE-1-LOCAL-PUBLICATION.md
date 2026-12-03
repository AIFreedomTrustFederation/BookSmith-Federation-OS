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

## Local graphical workspace (Phase 1 vertical slice)

Start with `npm run publication:workspace -- --library PRIVATE_LIBRARY_DIRECTORY --project EXISTING_PROJECT_DIRECTORY --provider TRUSTED_BOOKSMITH_CHECKOUT --revision FULL_PROVIDER_COMMIT --epoch UNIX_SECONDS`. Visit http://127.0.0.1:8796 on the same device. The project argument can be repeated; do not open two copies with the same project identity. Without the provider configuration, editing and viewing remain available but compilation is disabled. The Python standard-library runtime serves the responsive interface without requiring a second Node web build. It is separate from the public informational Next.js surface.

The interface supports real project discovery and creation, search, optimistic Markdown saves and revision recovery, explicit LaTeX derivative revisions, verified PDF viewing, local snapshot export, and one canonical compilation job at a time. Jobs and reports persist on disk. A restart marks queued/running jobs as interrupted and blocks further compilation for that project until the operator has inspected and resolved the prior job. The current version has no automatic job resumption or cancellation interface. Never start two runtime instances over the same project; the in-process lock is not a cross-process lock. Use a trusted private workspace and trusted LaTeX/provider code. The loopback server checks the Host, session token and same-origin mutations; it is not a multiuser authentication system or sandbox. Do not proxy it to a public network. Snapshots remain on the same device unless explicitly copied elsewhere. The accessible compilation adapter remains separately available through its CLI pending graphical integration and end-to-end acceptance. Browser, TalkBack, restart and full operational acceptance are separate verification requirements.

## Integrated workspace test release

The local workspace accepts an optional `--accessible-slug` and `--model` in addition to the pinned provider and epoch settings. The Proofs & jobs studio now queues accessible compilation for a verified canonical proof, displays verified machine results, requests supervised cancellation, records interrupted-job acknowledgment, and reports project folder sizes. Storage inspection never deletes artifacts automatically. Cancelled builds retain partial evidence; interruption acknowledgment requires the operator to inspect the prior processes and confirm they stopped. A library-level OS lock prevents two instances of this launcher from opening the same library. It does not coordinate independent CLI writers or different library roots.

The Research & intelligence studio persists user-entered source notes as unverified and sends only explicitly supplied instruction and context to the local model at 127.0.0.1:8080. No remote inference endpoint or API credential is supported by this adapter. Generated proposals remain pending and cannot automatically modify the manuscript. Review model availability and input size on the actual device. Source notes are not citation authentication, and these records are not a complete scholarly review workflow.

Run `node --check scripts/publication_ui/app.js` and `python3 -B -m unittest discover -s tests -p 'test_publication*.py' -v` from the exact-revision checkout. Then start the workspace with the existing private project and trusted provider, adding `--accessible-slug towards-a-unified-reality --model aetherion.gguf` if appropriate for the local project and server. The accessibility slug is manuscript-specific. Test opening the existing proof, creating a separate draft, saving and recovering a revision, adding a source note, requesting a short local proposal, compiling a canonical snapshot, testing cancellation, and building the accessible edition. Check actual local machine evidence and inspect retained reports before considering any human review or publication approval.

These are incremental Phase 1–3 capabilities with limited sovereignty controls, not completion of Phases 2–6 or native APK acceptance. Full independent human accessibility, scholarly review, consent and federation distribution remain separate. Do not expose the loopback service to a public network or treat its session mechanism as isolation from other local processes.
