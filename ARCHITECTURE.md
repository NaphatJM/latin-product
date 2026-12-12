# Architecture

The project uses the existing Django scaffold as its starting point. The PoC scope and policies in [SPEC.md](SPEC.md) are confirmed. Local Compose runs the API, worker and scheduler for the fixture-only Mock Photo pipeline. PostgreSQL owns job transitions, revision history, publication records and checkout confirmations. For implemented routes and browser responsibilities see the [backend handoff](docs/BACKEND-HANDOFF.md). Release needs the evidence and approvals in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).

```mermaid
flowchart LR
    B[Browser editor] -->|Same-origin REST and polling| A[Django API]
    B -->|Scoped upload or download| S[(Private object storage)]
    A --> D[(PostgreSQL)]
    A --> S
    D -->|Outbox dispatch| Q[Celery and Redis]
    Q --> W[Isolated CUDA worker]
    W -->|Stage artifacts| S
    W -->|Approved data only| P[External AI provider]
    W -->|Result and lease evidence| A
```

| Component | Responsibility | Rationale |
| --- | --- | --- |
| Browser editor | Next.js/TypeScript, Three.js/React Three Fiber, WebGL, undo history, accessible object controls, revision requests | Small web client with a typed scene contract. Fixtures let editor work proceed independently of AI. |
| Accounts | Google OpenID Connect and Django sessions and active-account enforcement | Reuse `users.User`. Route product requests under the same HTTPS origin and enforce CSRF for cookie-based writes. |
| Projects / Assets | Project ownership, manual room creation, upload verification and signed URLs | A single access boundary for private object references. |
| Jobs | Durable state, configuration, outbox, lease, status, retry and cancellation | PostgreSQL holds business state. Redis carries work messages. |
| GPU worker | Room structure estimation, exclusion of movable furniture, shell geometry processing and normalization | Separate runtime from Python 3.14 web dependencies. Benchmark each stage on the target GPU. Use one active GPU job initially. |
| Provider adapters | Verify policy, map request and response, account for usage, classify errors | Evaluate only candidates applicable to shell reconstruction. Provider capability, schema, licensing and allowance remain OQ-001 evidence. |
| Scenes | Manifest validation and optimistic revision publication | Manual creation, browser and worker share a versioned scene contract. |
| Catalog and templates | Curated variants, seller sources, approved 3D models and reusable starter layouts | Keep product identity distinct from mesh files. |
| Sharing | Publish a guest-facing revision projection with approved assets and a product list. Copy into an owned project. | Private APIs and storage keep their existing ownership boundary. |
| Cart and checkout demo | Combine fixture-priced items and persist one simulated confirmation per attempt | All work stays inside the PoC runtime. No payment or fulfillment service is used. |

The public photo demo uses a mock worker and approved fixtures through the durable queue and scene validation flow. The separate CUDA runtime and provider adapters belong to the Real AI track.

The [Room Studio integration analysis](plans/ROOM-STUDIO-INTEGRATION.md) maps the AI team's browser prototype and supplied GLB to the proposed contracts across projects, scenes, catalog, sharing and simulated checkout.

## Data flow and recovery

The client requests a scoped upload. The backend verifies the stored object and records its immutable identity. Job submission commits the job and outbox together. Workers lease jobs and write validated stage artifacts with compatibility metadata. Publication verifies lease, scope and manifest inside one transaction, creates the first revision and marks the job successful. The browser saves a new immutable revision with a base revision check. Manual creation and template copies create their initial revisions independently of reconstruction. Published links resolve a pinned revision through a guest-facing projection.

Retries use stage checkpoints whose input hashes, configuration, adapter/model versions and output schema match. On restart, reclaim expired leases and reconcile uncommitted artifacts. Scale by measuring queue delay, memory and storage. Review operational load before introducing additional services.

## Deployment

The default local Compose stack builds Next.js and Django separately. Next.js serves the browser on port 3000 and forwards same-origin API requests to Django at `web:8000` on the Compose network. Django and Celery use the backend image. PostgreSQL, Redis and MinIO each use a persistent volume. The Supervisor bundle in `compose.bundle.yml` uses its own PostgreSQL and Redis volumes and connects to an existing S3-compatible bucket.

The signed-in project page mounts the original furniture planner under the Hongchan header. Its bundled room and catalog use the planner’s local layout format, scoped to the project in browser storage. Django serves project records and Scene v1 revisions. The standalone Habitat and Three.js prototypes live in `product_frontend/demos/furniture-mvp/`. Blender, research code and modeling outputs live outside both image build contexts.

The proposed local topology is a browser and Django API with PostgreSQL, Redis, private S3-compatible development storage and a separate CUDA runtime. A hosted demo may run web/API, database, broker and object storage on managed or private infrastructure, with the GPU node connected over a restricted network. Validate driver and runtime compatibility, worker reachability, egress restrictions, backups and restore under OQ-005. Guest access uses published link routes and approved presentation assets. Private work continues through ownership-checked APIs. Proposed implementation directories are `frontend/` and `ai_worker/`.

## Proposed architecture decision records

| ADR | Proposal and rationale | Revisit trigger |
| --- | --- | --- |
| ADR-001 | Modular Django monolith and separate CUDA runtime. Reuse the scaffold and isolate incompatible dependencies. | Measured scaling or runtime limits. |
| ADR-002 | Same-origin REST, Django sessions after Google OpenID Connect and polling. Minimize public transport and auth complexity. | Polling load or deployment constraints. |
| ADR-003 | PostgreSQL authority, Redis/Celery dispatch and private S3-compatible artifact storage. Separate durable state from messages and large files. | Restore, reconciliation or cost evidence. |
| ADR-004 | Immutable JSONB scene revisions and GLB assets. One canonical representation for layout editing and share projection. | Indexed scene-object queries become necessary. |
| ADR-005 | Provider adapters, checkpoint compatibility and GPU concurrency of one initially. Support predictable recovery and memory use. | Benchmark evidence on the target node. |
| ADR-006 | WebGL editor with shared fixtures and save/reopen round trips. Validate interoperability early. | Approved browser matrix or scene performance gap. |

See [API](docs/API.md), [data model](docs/DATABASE.md) and [business rules](docs/BUSINESS-LOGIC.md).

## Blueprint reconciliation

| Blueprint design choice | Proposed resolution and evidence |
| --- | --- |
| Manifest plus independently editable object rows | Use the manifest as authority and write derived asset references transactionally. Verify historical revisions and asset cleanup together in TASK-07. |
| Participant account creation | DEC-001 creates a local account on first verified Google sign-in and requires a valid app session for editing and checkout. Published links support guest viewing. |
| Initial backend versions and layout | Use the scaffold's dependency declarations and keep its current directory. Pin the separate worker runtime after TASK-01. |
| Potential free provider routes and laptop runtime | OQ-001 remains open. Candidate providers or model names do not commit the platform to a capability, license, quota or runtime outcome. |

The source is the 3D Room Reconstruction Web Platform Technical Blueprint, version 1.0, dated 2026-12-11. It informs the reconstruction baseline. Current product scope is recorded in [SPEC.md](SPEC.md).
