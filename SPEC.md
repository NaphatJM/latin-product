# Product and system specification

## Product scope

A room photo gives the user a visual reference but requires manual modeling before its furniture can be rearranged in 3D. The product creates an editable first draft from one photo and lets the user finish a layout in a browser. The first users are authorized internal pilot participants planning or reviewing layouts. The pilot validates the upload-to-export workflow and records the fidelity, latency, memory and provider usage observed.

| Actor | Access |
| --- | --- |
| Pilot operator | Provision and deactivate accounts through controlled administration. Operational access follows least privilege. |
| Project owner | Create and list own projects, upload and reconstruct, edit and save own scenes, and download own exports. |
| Service worker | Use job-scoped inputs and outputs. No interactive user identity. |

### Core journeys

1. Operator provisions an account. User signs in, creates a private project and uploads one room photo.
2. User reviews provider disclosure where applicable, submits a configuration and follows the durable job status.
3. Worker validates and publishes a complete scene. User opens it, edits objects, saves a revision and downloads a GLB.
4. A failed job shows a safe reason. User can retry with reusable checkpoints. A stale save prompts reload or explicit recovery while preserving local edits.

MVP excludes self-registration, public sharing, multi-user editing, billing, marketplace, AR/VR, custom model training and metric measurement guarantees. See [roadmap](plans/ROADMAP.md) for candidate follow-ons.

## Requirements

MUST marks a required pilot outcome. SHOULD marks a recommendation with an explainable exception. MAY marks discretionary behavior within authorized scope. Requirements describe intended behavior. Proposed wire and storage details remain subject to the named design gates.

| ID | Requirement | Feature specification |
| --- | --- | --- |
| FR-001 | A pilot operator MUST provision or deactivate individual accounts. Active users MUST be able to sign in and sign out. Account deactivation MUST invalidate product access on subsequent requests. | [authentication](specs/authentication.md) |
| FR-002 | An active user MUST be able to create and list private projects and attach one verified room image to each reconstruction request. The service MUST reject corrupt, unsupported and oversized inputs before processing. | [projects-and-uploads](specs/projects-and-uploads.md) |
| FR-003 | A valid submission MUST create a durable asynchronous job. The owner MUST be able to view state and stage, request cancellation, and retry a failed job. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| FR-004 | The pipeline MUST produce a room GLB and an independently editable asset for every required object in the job configuration. The system MUST publish a scene only after all required outputs pass validation. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| FR-005 | The editor MUST support inspection, selection, move, rotate, scale, add from the approved asset catalog, remove, and undo or redo within the editing session. | [scene-editor](specs/scene-editor.md) |
| FR-006 | The owner MUST be able to save and reopen the latest revision. The system MUST reject saves based on a stale revision and preserve the user's unsaved changes in the editor. | [scene-editor](specs/scene-editor.md) |
| FR-007 | The owner MUST be able to request and download a GLB built from a specified saved revision with its required geometry, materials, and object transforms. | [glb-export](specs/glb-export.md) |
| NFR-001 | The system MUST check account state and ownership on every private resource operation, including URL issuance. | [authentication](specs/authentication.md) |
| NFR-002 | External AI processing MUST use authorized PoC fixtures or, for pilot user data, a provider approved for the data and recorded user consent. The system MUST minimize outbound data and prevent unapproved disclosure. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| NFR-003 | Background processing MUST tolerate duplicate dispatch and worker loss, reclaim expired work, and reuse valid compatible checkpoints on retries. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| NFR-004 | The pilot MUST keep paid inference disabled and handle exhausted quota without issuing an unauthorized call. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| NFR-005 | Pilot activation MUST require measured results for required local stages on the target RTX 4060 Laptop GPU with 8 GB VRAM or a separately approved alternative. Operations MUST be able to observe queue wait, stage duration, failures, quota and GPU memory. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| NFR-006 | The editor MUST expose editable object names and essential actions through keyboard-accessible controls outside the canvas. Job status changes MUST have accessible text. The pilot MUST verify browser and scene performance against approved budgets. | [scene-editor](specs/scene-editor.md) |
| NFR-007 | The system MUST enforce private storage, validated file boundaries, scoped expiring URLs and an approved retention and deletion schedule. | [projects-and-uploads](specs/projects-and-uploads.md) |

[Business rules](docs/BUSINESS-LOGIC.md) govern state and conflicts. [Test plan](plans/TEST-PLAN.md) supplies acceptance cases and end-to-end traceability.

## Confirmed decisions

| ID | Decision |
| --- | --- |
| DEC-001 | Internal pilot, team-provisioned accounts and owner-scoped projects. |
| DEC-002 | PoC uses authorized fixtures. Pilot image data may cross the provider boundary only with provider approval, prior user consent and data minimization. |
| DEC-003 | A required object failure prevents publication. A retry may reuse compatible checkpoints. |
| DEC-004 | MVP follows single-image upload, asynchronous reconstruction, editing, save and GLB export. Public sharing, collaboration and billing are deferred. Existing Django scaffold is the backend starting point. |

## Assumptions

| ID | Assumption | Validation |
| --- | --- | --- |
| ASM-001 | A curated fixture set can represent the pilot's typical room photos. | Pilot owner reviews cases in TASK-01. |
| ASM-002 | A curated set of licensed furniture assets is sufficient for MVP additions. | Pilot owner evaluates catalog fixtures in TASK-02. |
| ASM-003 | A nominal-scale draft is useful for layout exploration. | Observe pilot users completing the editor and export journey in TASK-09. |

## Open questions and gates

| ID | Decision needed | Gate |
| --- | --- | --- |
| OQ-001 | Which exact models, versions, providers and fallback are approved after quality, license, quota, data processing and hardware checks? | TASK-01 before live inference or pilot activation. |
| OQ-002 | What upload byte/pixel bounds, scene budgets, browser matrix, fixture pass criteria and job latency targets apply to the pilot? | TASK-01 and TASK-02 before relevant API/UI acceptance. |
| OQ-003 | What retention periods, deletion timing and consent withdrawal handling apply to each artifact and external processor? | TASK-03 before processing real pilot images. |
| OQ-004 | What retry windows, job timeouts, poll intervals, operator limits and rate limits apply? | TASK-06 before enabling pilot traffic. |
| OQ-005 | Which production host, storage and network topology will the pilot use? | TASK-10 before deployment. |

## Risks

| ID | Risk | Control |
| --- | --- | --- |
| R-001 | Required stages exceed 8 GB or the laptop becomes unavailable. | Stage benchmarks, isolated runtime, heartbeat and validated execution alternative. |
| R-002 | Provider quotas, access, quality or licenses prevent usable output. | Measure representative requests, review terms, disable paid inference and require explicit provider approval. |
| R-003 | Generated geometry changes architectural details or implies inaccurate dimensions. | Fixture review, manifest validation and an uncalibrated label. |
| R-004 | Private photos reach unintended recipients. | Ownership, consent, private storage, restricted egress and lifecycle rules. |
| R-005 | Duplicate work, stale saves or partial publishing corrupt state. | Transactional publication, fenced leases and optimistic revision checks. |

## Failure behavior

Reject invalid media before job execution. Distinguish worker wait, provider wait and terminal failure in status. Keep a prior published scene available when a later job fails. Return a conflict for stale saves. Keep failed exports separate from scene state. Record sanitized errors and offer the actions defined in the relevant feature specification.
