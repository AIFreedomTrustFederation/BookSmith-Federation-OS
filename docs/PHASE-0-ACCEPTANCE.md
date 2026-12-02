# Phase 0 security and accessibility acceptance

## Threat boundaries

Local manuscripts, research, source evidence, credentials and review records are private by default. External synchronization, publication, rights changes and financial operations require explicit human consent. AI-generated changes remain proposals.

| Threat | Required control | Acceptance evidence |
|---|---|---|
| Path traversal or symlink escape | Confine project paths; reject links and unsafe archive entries | Negative filesystem tests |
| Command injection | Explicit argument vectors, no shell, trusted executable selection | Provider tests and adapter review |
| Provider failure | Bounded deadlines, explicit failure, no implicit release | Failure and recovery tests |
| False publication acceptance | Verify exact artifact hashes and scholarly gate; separate human release consent | Negative gate tests |
| Data loss | Atomic writes, version history, recovery and export/import | Interrupted-write and recovery tests |
| Dependency compromise | Locked inert install, license inventory, pinned provider revisions | Inventory and CI evidence |
| Sensitive output | No secrets or manuscript content in shared logs | Log inspection |

## Accessibility acceptance

Target WCAG 2.2 AA for the graphical workspace. Require keyboard navigation, visible focus, semantic labels, accessible status announcements, sufficient contrast, 200% text zoom, reflow at 320 CSS pixels, reduced motion and no mandatory drag gestures. Test with keyboard and Android TalkBack; automated checks supplement manual checks. These are requirements, not claims of current conformance.

## Acceptance authority

A phase is accepted only after an independent reviewer checks exact-commit CI, dependency and license inventory, provider contracts, negative tests, and security/accessibility evidence. Missing evidence means incomplete. No external publication is authorized by this phase.
