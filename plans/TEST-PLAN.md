# Verification and traceability

Run unit checks for validators, transform serialization, state transitions, quota decisions and revision compare-and-swap. Run integration cases on PostgreSQL, Redis and private object storage with duplicate delivery and controlled clock/failure fixtures. Use adapter doubles for repeatable CI. Run approved live-provider and GPU measurements separately with authorized fixtures. Browser tests include interaction, keyboard, status and accessibility. Release acceptance uses the approved viewer, profile, limits and browser matrix and records build, fixture, result and owner.

## Cases

| ID | Layer | Procedure | Pass condition |
| --- | --- | --- | --- |
| T-01 | API / security | Provision two accounts. Sign in and sign out. Deactivate with a live session. Attempt cross-account list/ID/URL operations and CSRF-less mutations. | Sessions rotate and cease to grant access after sign-out or deactivation. Cross-account accesses return 404 or scoped lists. CSRF checks reject unsafe requests. |
| T-02 | Integration / security | Use a good image, forged content type, corrupt bytes, oversized pixels and bytes, expired upload URL and concurrent finalization. Test staging cleanup against retained references. | Only valid content becomes an asset. Replays return the same verified ID. Cleanup preserves referenced content. |
| T-03 | Integration / acceptance | Run an authorized representative input. Reopen browser while pending. Validate all outputs and simulate one missing required object. | Durable job state remains observable. Complete outputs publish one scene. Incomplete outputs fail and preserve the prior scene. |
| T-04 | Integration / concurrency | Duplicate dispatch and replay submission. Kill worker mid-stage and during validation. Race cancellation and publication. Retry with matching then changed checkpoint metadata. | No duplicate scene or stale-worker commit. Only valid compatible checkpoints are reused. Cancellation winner prevents publication. |
| T-05 | Security / provider contract | Exercise authorized fixtures, denied or missing consent, revoked permission, out-of-scope fallback, quota exhaustion and log inspection. | Only approved calls cross the boundary and only eligible fixtures/data are sent. Paid route remains disabled. Errors and logs contain no secrets or private payloads. |
| T-06 | Hardware / operations | Benchmark required stages and full rooms using representative fixtures. Capture peak VRAM/RAM, duration, quota and queue wait. Review license, schema and account evidence. | Measured workload satisfies approved budgets or is blocked pending an approved alternative. Telemetry supports investigation. |
| T-07 | Unit / UI / API | Exercise transforms, stable IDs, catalog add/remove, undo/redo, keyboard controls, accessible status and performance. Save, reopen and race two clients. | Geometry is preserved on reload. One stale save conflicts and retains draft. Accessible controls and limits pass on approved browsers. |
| T-08 | Integration / viewer | Export a saved revision, modify the scene while packaging and open output in the target viewer. Test repeated requests, failed asset loading and unauthorized download. | GLB matches the requested revision and licensed expected materials/nodes/transforms. Duplicate requests share a record. Failed or foreign downloads issue no URL. |
| T-09 | End-to-end / pilot acceptance | Provision an account and walk through capture, upload, background reconstruction, edit, conflict recovery, save and export. | Pilot user completes the workflow and can identify that dimensions are uncalibrated. Contract tests match OpenAPI. |
| T-10 | Operational acceptance | Restore a database and matching artifact backup. Simulate broker interruption, GPU disconnect and lifecycle cleanup. Review logs and private access boundaries. | Service resumes safely with valid references, no unintended provider traffic and a documented recovery and rollback result. |

## Requirement traceability

Component names refer to [ARCHITECTURE.md](../ARCHITECTURE.md). Entity and route families refer to [DATABASE.md](../docs/DATABASE.md) and [API.md](../docs/API.md). Business rule IDs are defined in [BUSINESS-LOGIC.md](../docs/BUSINESS-LOGIC.md). Tasks link to feature specs and additional verification cases in [TASKS.md](TASKS.md).

| Requirement | Feature | Component | Data | API family | Task | Test |
| --- | --- | --- | --- | --- | --- | --- |
| FR-001 | [authentication](../specs/authentication.md) | Accounts | User | Auth | TASK-03 | T-01 |
| FR-002 | [projects-and-uploads](../specs/projects-and-uploads.md) | Projects / Assets | Project, UploadSession, Asset | Projects and uploads | TASK-04 | T-02 |
| FR-003 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | Jobs | Job, JobStage, DispatchOutbox | Jobs | TASK-05 | T-03, T-04 |
| FR-004 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | GPU worker / Jobs | JobStage, Asset, Scene | Jobs | TASK-06 | T-03 |
| FR-005 | [scene-editor](../specs/scene-editor.md) | Browser editor | Scene, Asset | Scenes | TASK-07 | T-07 |
| FR-006 | [scene-editor](../specs/scene-editor.md) | Scenes | Scene, SceneRevision | Scenes | TASK-07 | T-07 |
| FR-007 | [glb-export](../specs/glb-export.md) | Exports | Export, SceneRevision, Asset | Exports | TASK-08 | T-08 |
| NFR-001 | [authentication](../specs/authentication.md) | All API modules | User, Project | Auth and all private operations | TASK-03 | T-01 |
| NFR-002 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | Provider adapters / Assets | ConsentRecord, JobStage | Jobs | TASK-06 | T-05 |
| NFR-003 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | Jobs / GPU worker | Job, JobStage, DispatchOutbox | Jobs | TASK-05, TASK-06 | T-04 |
| NFR-004 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | Provider adapters / Jobs | Job, JobStage | Jobs | TASK-06 | T-05 |
| NFR-005 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | GPU worker / operations | JobStage | Jobs | TASK-01, TASK-06 | T-06 |
| NFR-006 | [scene-editor](../specs/scene-editor.md) | Browser editor | — | Scenes | TASK-02, TASK-07 | T-07 |
| NFR-007 | [projects-and-uploads](../specs/projects-and-uploads.md) | Assets / operations | UploadSession, Asset, SceneRevision | Projects and uploads | TASK-04, TASK-10 | T-02, T-10 |

T-09 and T-10 cover system acceptance and operational readiness. A blocked live test needs a recorded dependency, owner and retest condition before pilot release. Report memory and latency measurements with environment, fixture and configuration details.
