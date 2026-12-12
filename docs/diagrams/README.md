# System diagrams

Editable diagrams.net files for the 3D Room Planner PoC. Open a `.drawio` file in [diagrams.net](https://app.diagrams.net/) or the draw.io desktop/VS Code app. These diagrams are documentation, not a deployment specification; the linked contracts remain authoritative.

| Diagram | Contents | Primary references |
| --- | --- | --- |
| [System architecture](architecture.drawio) | Actors, browser, API, state, storage, queue, Mock Photo and gated Real AI | [Architecture](../../ARCHITECTURE.md), [scope and decisions](../../SPEC.md) |
| [Logical data model](data-model.drawio) | Core entities and relationships; deliberately excludes some fields and entities | [Data model](../DATABASE.md) |
| [Local infrastructure](infrastructure.drawio) | Development Compose services and persistent stores | [Compose](../../compose.yml), [README](../../README.md) |
| [Mock Photo job flow](mock-photo-sequence.drawio) | Verified fixture to atomic publication and recovery | [Reconstruction jobs](../../specs/reconstruction-jobs.md), [Mock Photo design](../../plans/TASK-05-DESIGN.md) |
| [Operational signals](observability.drawio) | Required signals and recovery checks, including future operational work | [Architecture](../../ARCHITECTURE.md), [test plan](../../plans/TEST-PLAN.md) |

Solid boxes describe the local PoC or intended browser integration; dashed boxes mark future or gated work. Browser integration and hosted acceptance remain open. Real AI, provider selection and hosted topology require their documented approvals. The checkout is simulated. Update diagrams when the source contracts change.
