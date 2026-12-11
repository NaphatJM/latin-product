# Architecture

The project uses the existing Django scaffold as its starting point. The design below is the proposed implementation baseline. The pilot policies in [SPEC.md](SPEC.md) are confirmed. Release needs the evidence and approvals in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).

```mermaid
flowchart LR
    B[Browser editor] -->|Same-origin REST and polling| A[Django API]
    B -->|Scoped upload or download| S[(Private object storage)]
    A --> D[(PostgreSQL)]
    A --> S
    D -->|Outbox dispatch| Q[Celery and Redis]
    Q --> W[Isolated CUDA worker]
    Q --> E[CPU export worker]
    W -->|Stage artifacts| S
    W -->|Approved data only| P[External AI provider]
    W -->|Result and lease evidence| A
    E --> S
    E -->|Export completion| A
```

| Component | Responsibility | Rationale |
| --- | --- | --- |
| Browser editor | Next.js/TypeScript, Three.js/React Three Fiber, WebGL, undo history, accessible object controls, revision requests | Small web client with a typed scene contract. Fixtures let editor work proceed independently of AI. |
| Accounts | Django identity and sessions, operator provisioning, active-account enforcement | Reuse `users.User`. Route product requests under the same HTTPS origin and enforce CSRF for cookie-based writes. |
| Projects / Assets | Project ownership, upload verification, catalog and signed URLs | A single access boundary for private object references. |
| Jobs | Durable state, configuration, outbox, lease, status, retry and cancellation | PostgreSQL holds business state. Redis carries work messages. |
| GPU worker | Segmentation, image completion, object 3D generation, camera/point cloud estimation, geometry processing, optimization, assembly and normalization | Separate runtime from Python 3.14 web dependencies. Benchmark each stage on the target GPU. Use one active GPU job initially. |
| Provider adapters | Verify policy, map request and response, account for usage, classify errors | Candidate adapters include Cloudflare FLUX image editing and Hunyuan3D for image-to-3D. Provider capability, schema, licensing and allowance remain OQ-001 evidence. |
| Scenes | Manifest validation and optimistic revision publication | Browser and worker share a versioned scene contract. |
| Exports | Assemble saved revision into a validated GLB in CPU worker | Isolate resource-heavy packaging from HTTP and GPU scheduling. |

## Data flow and recovery

The client requests a scoped upload. The backend verifies the stored object and records its immutable identity. Job submission commits the job and outbox together. Workers lease jobs and write validated stage artifacts with compatibility metadata. Publication verifies lease, scope and manifest inside one transaction, creates the first revision and marks the job successful. The browser saves a new immutable revision with a base revision check. Exports read a pinned revision and issue download URLs only after permission checks.

Retries use stage or object checkpoints whose input hashes, configuration, adapter/model versions and output schema match. On restart, reclaim expired leases and reconcile uncommitted artifacts. Use separate queues for GPU jobs and CPU export work. Scale by measuring queue delay, memory and storage. Review operational load before introducing additional services.

## Deployment

The proposed local topology is a browser and Django API with PostgreSQL, Redis, private S3-compatible development storage and a separate CUDA runtime. A hosted pilot may run web/API, database, broker and object storage on managed or private infrastructure, with the GPU node connected over a restricted network. Validate driver and runtime compatibility, worker reachability, egress restrictions, backups and restore under OQ-005. Public access is limited to approved web entry points and permission-scoped storage operations. Proposed implementation directories are `frontend/` and `ai_worker/`.

## Proposed architecture decision records

| ADR | Proposal and rationale | Revisit trigger |
| --- | --- | --- |
| ADR-001 | Modular Django monolith and separate CUDA runtime. Reuse the scaffold and isolate incompatible dependencies. | Measured scaling or runtime limits. |
| ADR-002 | Same-origin REST, Django session and polling. Minimize public transport and auth complexity. | Polling load or deployment constraints. |
| ADR-003 | PostgreSQL authority, Redis/Celery dispatch and private S3-compatible artifact storage. Separate durable state from messages and large files. | Restore, reconciliation or cost evidence. |
| ADR-004 | Immutable JSONB scene revisions and GLB assets. One canonical representation for editing and export. | Indexed scene-object queries become necessary. |
| ADR-005 | Provider adapters, checkpoint compatibility and GPU concurrency of one initially. Support predictable recovery and memory use. | Benchmark evidence on the target node. |
| ADR-006 | WebGL editor with shared fixture and export round trips. Validate interoperability early. | Approved browser matrix or scene performance gap. |

See [API](docs/API.md), [data model](docs/DATABASE.md) and [business rules](docs/BUSINESS-LOGIC.md).

## Blueprint reconciliation

| Blueprint design choice | Proposed resolution and evidence |
| --- | --- |
| Manifest plus independently editable object rows | Use the manifest as authority and write derived asset references transactionally. Verify historical revisions and asset cleanup together in TASK-07. |
| Proposed public registration route | DEC-001 resolves access through operator provisioning for the internal pilot. |
| Initial backend versions and layout | Use the scaffold's dependency declarations and keep its current directory. Pin the separate worker runtime after TASK-01. |
| Potential free provider routes and laptop runtime | OQ-001 remains open. Candidate providers or model names do not commit the platform to a capability, license, quota or runtime outcome. |

The source is the 3D Room Reconstruction Web Platform Technical Blueprint, version 1.0, dated 2026-12-11. Its scope and constraints are recorded in [SPEC.md](SPEC.md).
