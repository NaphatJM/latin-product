# Glossary

| Term | Meaning |
| --- | --- |
| Project | Private container for a room, source images, job history and the current published scene. |
| Project owner | Active participant whose account owns a project and its private resources. |
| Room shell | Room background mesh referenced independently of furniture. |
| Required object | Detected and selected object included in the frozen job object set. |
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
| Pilot | Controlled first deployment for team-provisioned users. |

Use singular PascalCase entity names, snake_case JSON keys, uppercase job states and the ID namespaces defined in [SPEC.md](../SPEC.md), [TASKS.md](../plans/TASKS.md) and [TEST-PLAN.md](../plans/TEST-PLAN.md).
