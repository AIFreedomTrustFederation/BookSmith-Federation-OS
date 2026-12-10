# Federation Role: BookSmith-Federation-OS

## Layer

`publishing`

## Role

book operating system and publishing federation layer

## Operating Principle

This repository is part of the AI Freedom Trust Federation operating system. It remains sovereign in its own repo while participating in the shared federation control plane.

## Control Plane

Top-level workspace:

```bash
/data/data/com.termux/files/home/AIFT
```

Primary command:

```bash
/data/data/com.termux/files/home/AIFT/aift-os.sh
```

## Standard Commands

Status:

```bash
git status --short
```

Pull:

```bash
git pull --ff-only
```

Verify:

```bash
corepack pnpm run lint && corepack pnpm run typecheck && corepack pnpm -r --if-present test && corepack pnpm run build
```

## Federation Metadata

This repo declares its federation role in:

```bash
aift.repo.json
```

The workspace-level federation manifest is generated at:

```bash
/data/data/com.termux/files/home/AIFT/manifests/workspace.json
```

## V40 proposed doctrine inheritance

Status: reference to a **proposed, not adopted** doctrine; this documentation does not enact runtime policy, confer authority or authorize publication or deployment. Canonical source: [AIFT-CA-001 v0.1.7 — Christic Awakening](https://github.com/AIFreedomTrustFederation/AI-Freedom-Trust/blob/a27fa65ef719e7268d0387da0416097c8b940a9e/CHRISTIC_AWAKENING.md) and [AIFT-TLS-001 — Twelve Living Stones](https://github.com/AIFreedomTrustFederation/AI-Freedom-Trust/blob/a27fa65ef719e7268d0387da0416097c8b940a9e/TWELVE_LIVING_STONES.md), both pinned to the same candidate in [doctrine PR #24](https://github.com/AIFreedomTrustFederation/AI-Freedom-Trust/pull/24).

The Living Spectrum, Green Zone, Eternal Breath, awakening of imagination, paradox of self-enclosed perfection, and toroidal recursive becoming are theological and architectural correspondences. Established Fibonacci, Mandelbrot and torus mathematics must retain separate definitions, bounds and reproducible tests; a proposed flow is not a measured physical energy field. Christ-conscious AI denotes a human-authored ethical orientation, not proven machine consciousness. Protect human agency, voluntary belief, dissent, rest, and equal rights. Preserve finite resources, truthful evidence, and genuine completion under SOP-ALOHA-001 and REAL-IMPLEMENTATION-01.

Repository application (proposed): Support local-first author sovereignty, versioned sources, reproducible mathematical publications, authenticated project interoperability and export; preserve human approval for publishing, visibility, rights and payments, and real provider acceptance.

Before implementation, inspect existing contracts and reuse their owners; distinguish proposed, adopted, implemented, verified and operational states. Do not create duplicate engines, fake operational evidence, or bypass independent acceptance or protected integration. Reconcile references to the reviewed canonical version before adoption.

## V43 human-approval reconciliation (documentation only)

Status: historical reconciliation recorded 2026-12-08 against ledger #82 and the preceding V40 candidate `a289d415d313793c8ffa6c158e5f42839e3180d3` (not the current PR head). This classification is documentation only and does not change code, behavior, permissions, rulesets, required checks, release holds, consent, privacy, attribution, licensing or opt-out. PR state, exact-head checks, integration and independent acceptance must be established from current GitHub evidence.

### Findings (policy instances)

| File:lines | Gate / finding | Class | Disposition |
|---|---|---|---|
| `AGENTS.md:9-10` | Treat AI output as a proposal until a human approves it; do not publish, sync externally, change rights or visibility, connect accounts, set prices or move funds without explicit human approval. | A2/A3 | Retained. Authorship/rights/payments gate, not routine code approval. |
| `docs/PHASE-0-ACCEPTANCE.md:5,21-23` | Local manuscripts, research, source evidence, credentials and review records are private by default; external synchronization, publication, rights changes and financial operations require explicit human consent; a phase is accepted only after an independent reviewer checks exact-commit CI, dependency/license inventory, provider contracts, negative tests and security/accessibility evidence; no external publication is authorized by the phase. | A2/A3 | Retained. Independent-review and publication-hold policy. |
| `docs/federation-os-architecture.html:240,299` | The 'publish build' action is risk medium with approvalRequired=false; it builds publication outputs, it does not publish them. Actual publication remains gated by AGENTS.md and the phase acceptance authority. | A1/A2 | Retained with scope note: build outputs versus publication are distinct; no blanket gate on builds, and no publication authorization. |

Class key: A0 routine engineering, automated verification sufficient; A1 routine engineering with review/tests but no substantive human authorization; A2 sensitive, requiring explicit standing authorization, independent verification and predefined limits; A3 sovereign, covering constitutional change, new financial authority, expanded agent privileges, private-information disclosure without consent, destructive canonical operations and binding legal commitments.

### Scope

7 files with approval-language hits; 4 policy instances classified. Human-approval mentions outside the policy files are prose, creative, UI or data-schema notes, not approval gates. The coordinator reported a machine-readable inventory (506 lines / 306 files) in the V43 scratch ledger; a durable, sanitized GitHub artifact has not been independently verified here; this section records the policy instances that govern the repository.

### Preserved

- Authorship, provenance, rights, identity and privacy preserved; no external sync, publication, rights, price or funds action.
- No release hold weakened.

### Non-claims

- No merge, no deploy, no production change, no ruleset or required-check change, and no independent acceptance.
- This commit is documentation-only; it does not enact runtime policy, grant authority or publish/deploy anything.
