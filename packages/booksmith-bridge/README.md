# BookSmith Bridge

Reserved package boundary for connecting the OS shell to the BookSmith publishing engine.

## Scholarly first-compile contract

The canonical implementation is in [booksmith-ai](https://github.com/AIFreedomTrustFederation/booksmith-ai/blob/main/docs/scholarly-publication.md). For new scholarly publications invoke the locally installed, author-controlled engine with `npm run booksmith:publish -- <slug> --publication-ready`. Do not substitute a prompt or a workspace status for executable evidence. The engine runs citation and source-evidence preflight before PDF compilation, and verifies independent reproducible builds afterward. A `READY_TO_COMPILE` preflight is not release approval; only current `PASS_PUBLICATION_READY` evidence from the engine plus actual human visual proof, rights review and release consent can authorize publication. Missing evidence, inaccessible sources, incomplete reference metadata, or invalid quotes remain draft. Retain the LaTeX, bibliography, PDF, preflight report, gate report, and build evidence locally under the author's control. Do not upload protected source excerpts or private manuscript data without permission.

This bridge is a documented integration contract, not a live runtime adapter. The engine's current implementation is the source of truth; do not duplicate the scholarly gate here.
