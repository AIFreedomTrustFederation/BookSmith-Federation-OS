# BookSmith Federation OS — Development Roadmap

Status: approved development direction; milestones below are targets, not claims of implementation. Current baseline is the Phase 0.1 informational shell. Preserve BookSmith as the flagship publishing application and booksmith-ai as its canonical engine; integrate with the broader AIFT desktop rather than duplicate its host OS.

## Phase 0 — Architecture and integration contracts

- Inventory existing capabilities, licenses, dependencies and exact source revisions.
- Define versioned, portable publication projects: manuscript, research, sources, citations/BibTeX, figures, diagrams, LaTeX, proofs, editions, permissions, provenance, memory, reviews, artifacts and verification.
- Define executable interfaces with booksmith-ai (publishing), AIFT-Genesis (identity/consent), AIFT-Forge (components/providers), AIFT-OS and Runtime (host lifecycle), TheMindofAll/Aetherion (local intelligence), OpenMontage (multimedia) and VPS (optional hosting).
- Establish local-first threat model, migration, recovery, accessibility and acceptance contracts before implementing features.

Exit: schemas and interface tests validate portable projects, ownership boundaries and unavailable-provider behavior; no placeholder is counted as operational.

## Phase 1 — Complete local publishing lifecycle

- Implement persistent local library, manuscript editor, import/export, search, atomic saves, version history and recovery.
- Connect the actual booksmith-ai engine through a versioned local adapter; preserve its scholarly gate rather than duplicate it.
- Deliver Receive → Inspect → Name → Propose → Consent → Act → Verify → Record → Return for a real publication.
- Produce LaTeX, bibliography, PDF and durable build evidence; keep release separate from compilation.

Exit: an offline user creates, edits, saves, closes, reopens, compiles and verifies a real project; failures, restart recovery and export/reimport are tested end to end. No external publication occurs without approval.

## Phase 2 — Professional workspace

- Integrate library, manuscript, intake, research, citation, figure, diagram, proof and publishing studios around the same project.
- Provide responsive desktop/tablet/Android navigation, split editor/PDF preview, global search, version comparison, accessible typography, Living Spectrum and optional calm mode.
- Reuse host launcher, settings, window management and lifecycle interfaces where available; retain standalone local operation.

Exit: browser integration tests demonstrate actual editing, persistence, navigation, preview and recovery, not merely rendered controls.

## Phase 3 — Aetherion and scholarly intelligence

- Local AI by default; explicit scope and provider consent for external processing. Persistent project memory and provenance-aware knowledge graph across publications.
- Human-approved patches, verified quotations with source locations, bibliographic metadata, claim/evidence distinction, source rights and citation styles (APA 7, Chicago, MLA, IEEE).
- First-compile readiness: invoke the canonical engine preflight, reproducible independent builds, PDF layout/accessibility checks, human visual proof and rights review. Missing evidence remains draft.

Exit: positive and negative fixtures demonstrate citation/quote checks, consent, rejected patches, reproducible artifacts and engine evidence; AI cannot approve its own release.

## Phase 4 — Sovereignty and federation

- Implement optional local filesystem, GitHub, Drive and federation-node adapters; explicit sync, conflict resolution, encrypted backup and recovery.
- Integrate trust identity and granular authorization for individuals and overlapping community, Indigenous nation, organizational and jurisdictional rights; do not assume one authority owns all data.
- Default-deny training and external processing; portable exports, retention/deletion policy, revocation where feasible, audit trails and least privilege.

Exit: independent tests prove access denial, opt-out, conflict recovery, restore and export without a hosted provider. Security-sensitive changes require designated review.

## Phase 5 — Distribution and federation economy

- Support scholarly, literary, technical, governance, educational, multimedia and living publications; progressively add PDF, LaTeX, EPUB, HTML, Markdown, DOCX and accessible/multimedia outputs with format-specific tests.
- Implement author-controlled catalogs, release records, rights/licensing, storefronts, orders and royalty accounting.
- Keep FractalCoin and existing federation currency/treasury interfaces modular; model transparent recursive trust benefits starting with the individual. No live custody, settlement, pricing or release without explicit authorization.

Exit: sandbox tests prove rights checks, consent, accounting reconciliation and reversible distribution preparation; live integrations require separate acceptance and governance approval.

## Phase 6 — Operational acceptance and continuity

- Verify supported desktop and Android installation, updates, rollback, offline behavior, accessibility, recovery and physical-device acceptance.
- Use the existing Federation Automation App for durable queues, execution supervision and independent evidence validation; no prompt-only completion gate.
- Maintain exact-commit CI, executable unit/integration/end-to-end tests, artifact checksums and capability documentation derived from verified behavior.

Exit: independent acceptance demonstrates the complete publication lifecycle on each claimed supported target; untested targets remain explicitly unverified.

## Cross-phase rules

Build one complete vertical slice before expanding studios. Preserve open formats, local ownership, non-commercial open-source direction, backward compatibility and explicit release consent. Routine reversible changes may go to the default branch only after relevant validation and when protections permit; governance, identity, security-sensitive, destructive and financial changes require appropriate approval. Record exact SHA, commands, exit codes, artifacts, limitations and recovery steps. Do not mark milestones complete based on plans, README claims or UI mockups.

## Product naming

BookSmith Federation OS: sovereign knowledge creation, preservation and publishing workspace.
BookSmith / BookSmith AI: flagship publishing application; booksmith-ai is the canonical engine.
AIFT-OS: broader host operating environment. AI-Freedom-Trust: governance. Aether_Coin_biozonecurrency: existing economic integration boundary. www.aifreedomtrust.com: public portal.
