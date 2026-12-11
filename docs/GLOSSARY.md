# Glossary

| Term | Meaning |
| --- | --- |
| Project | Private workspace for one room design, its saved layout and any source image and reconstruction history. |
| Project owner | Active participant whose account owns a project and its private resources. |
| Room shell | Boundary geometry for one room, entered manually or derived from an authorized photo. |
| Product variant | A specific catalog item with dimensions and an approved reusable 3D representation. |
| Product source | A store listing or shop contact associated with a catalog variant. |
| Template | Reusable layout supplied by the team or shared by a user. |
| Share link | Guest-viewable link to a published layout and its product list. |
| Simulated checkout | PoC flow that shows one demo payment confirmation for a multi-store cart. |
| Scene | Logical collection of room shell and object instances. |
| Scene revision | Immutable snapshot identified by scene ID and positive revision integer. |
| Manifest | Versioned JSON representation of one scene revision. |
| Asset | Immutable file with provenance and validation metadata. Multiple objects may reference the same asset. |
| GLB | Binary glTF container used for room/object assets and the final export. |
| Nominal metres | Scene unit convention. Real-world dimensions remain uncalibrated. |
| Checkpoint | Validated stage output reusable when its compatibility identity matches. |
| Lease and fence | Time-limited claim and monotonic token preventing a stale worker from publishing. |
| Outbox | Durable record committed with job creation and later sent to the broker. |
| Provider approval | Recorded permission to send specified data classes to a specific provider and configuration. |
| Consent record | Record of the user's permission for disclosed external processing. |
| BOLA | Broken object level authorization. |
| PoC | Proof of concept used to validate feasibility with authorized fixtures. |
| Pilot | A possible later trial with authorized participants and separate release approval. |

Use singular PascalCase entity names, snake_case JSON keys, uppercase job states and the ID namespaces defined in [SPEC.md](../SPEC.md), [TASKS.md](../plans/TASKS.md) and [TEST-PLAN.md](../plans/TEST-PLAN.md).
