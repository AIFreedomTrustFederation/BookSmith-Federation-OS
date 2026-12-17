# Federation Network V46 — repository integration

Status: documentation candidate only; no implementation, deployment, governance change or acceptance implied. Canonical infrastructure design: [V46 architecture (pinned)](https://github.com/AIFreedomTrustFederation/VPS/blob/d2a0b03fc21d631eb5a93170c9842f69fe441576/docs/federation-network-architecture.md). Coordination: [ledger #82](https://github.com/AIFreedomTrustFederation/www.aifreedomtrust.com/issues/82). Existing V45 authority, protected integration and release holds remain binding.

## Existing evidence

Main packages/storage-core/src/index.ts explicitly lists federation-node storage adapter as planned, not implemented. Existing local-publication candidate PR #27 is not multi-node proof.

## Repository responsibility and next acceptance

Extend existing storage adapter interfaces to encrypted tenant-scoped CID put/get, manifests, resumable retrieval, replication and restore. No private text in public DHT or ledger. P2/P7 acceptance: two authorized replica holders, corruption/ACL rejection, restore after loss, consent and deletion/export, no cross-tenant leak. Keep local-first publication and existing storage contracts; do not create separate identity.

## Integration requirements

Use existing interfaces and avoid competing orchestration, identity or storage services. Signed scoped grants; least privilege; finite resource ceilings; independent acceptance at exact commit; negative tests; real physical-node proof before claiming distributed operation. No secrets, personal data or private topology in public evidence. Spending, incentives and reserved release decisions remain A3. No new PR or deploy authorized. Reconcile this note against the current branch before integration. Existing PR checks and reviews must be refreshed at the new head. Rollback: revert this documentation-only commit using the normal protected workflow.
