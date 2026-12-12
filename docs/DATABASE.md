# Data model

PostgreSQL is the proposed relational authority. Reuse the scaffold's `users.User` and its existing primary key. Proposed new entities use UUID primary keys. Large binary files live in private S3-compatible storage. Timestamps use UTC `timestamptz`. Required fields are non-null unless marked optional.

```mermaid
erDiagram
    USER ||--o{ PROJECT : owns
    USER ||--o{ CONSENT_RECORD : grants
    PROJECT ||--o{ UPLOAD_SESSION : stages
    PROJECT o|--o{ ASSET : scopes
    PROJECT ||--o{ JOB : requests
    ASSET ||--o{ JOB : provides_input
    JOB ||--o{ JOB_STAGE : records
    JOB ||--o{ DISPATCH_OUTBOX : dispatches
    PROJECT ||--o{ SCENE : contains
    JOB o|--o| SCENE : publishes
    SCENE ||--|{ SCENE_REVISION : versions
    SCENE_REVISION ||--o{ SHARE_PUBLICATION : supplies
    SCENE_REVISION ||--o{ TEMPLATE : supplies
    PRODUCT_VARIANT ||--|{ PRODUCT_SOURCE : has
    USER ||--o| CART : owns
    CART ||--o{ CART_ITEM : contains
    PRODUCT_VARIANT ||--o{ CART_ITEM : identifies
    CART ||--o{ MOCK_CHECKOUT : confirms
    PROJECT ||--o{ CONSENT_RECORD : scopes
```

## Logical tables

| Entity | Fields and types beyond PK | Integrity and access paths |
| --- | --- | --- |
| User | Existing identity, password and active/staff fields | Existing constraints and migrations apply. |
| Project | `owner_id` FK User, `name` text, `current_scene_id` nullable FK Scene, `created_at`, `updated_at` | Current scene must belong to project. Index owner plus descending updated time and ID for listing. |
| ExternalIdentity | `user_id` FK to `AUTH_USER_MODEL`, `issuer` text, `subject` text | Unique issuer/subject pair. Create the local participant and its identity mapping atomically. Treat Google issuer aliases as one canonical issuer. Email is never a linking key. |
| UploadSession | `project_id` FK, `staging_key` text, `expected_bytes` bigint, `claimed_media_type` text, `status` text, `expires_at`, `asset_id` nullable FK Asset | Unique scoped staging key, positive size, index status/expiry. The finalized asset is immutable and in the same project. |
| Asset | `project_id` nullable FK, `kind` text, `storage_key` text, `media_type` text, `bytes` bigint, `sha256` text, `metadata` jsonb, `created_at` | Unique storage key. Positive size. Metadata holds approved provenance/license and applicable dimensions and axes. Null project is reserved for operator-approved catalog assets. Index project/kind and catalog kind/ID. |
| ConsentRecord | `user_id` FK, `project_id` FK, `disclosure_version` text, `provider_scope` jsonb, `granted_at`, `revoked_at` nullable | Project owner must match user. Index user/project and grant time. Gives an auditable scope and revocation timestamp. |
| Job | `project_id` FK, `source_asset_id` FK, `retry_of_id` nullable self FK, `consent_id` nullable FK, `configuration` jsonb, `status` text, `stage_key` nullable text, `progress` nullable smallint, `request_key` text, `request_hash` text, `lease_until` nullable timestamp, `fence` bigint, `created_at`, `started_at` and `finished_at` nullable, `error_code` nullable text | Source, consent and retry lineage belong to project. Unique project/request key. Enforce state and progress range. Index project/created time and status/lease. |
| JobStage | `job_id` FK, `stage_key` text, ``attempt` int, `compatibility_hash` text, `status` text, `artifact_id` nullable FK Asset, `metrics` jsonb, `created_at`, `finished_at` nullable | Unique job/stage/attempt. Index compatible validated output lookups. Metrics store sanitized timing, usage and runtime details. |
| DispatchOutbox | `job_id` FK, `dispatch_number` int, `available_at`, `sent_at` nullable | Unique job/dispatch number. Index unsent rows by availability. Repeated transport delivery is possible. |
| Scene | `project_id` FK, `job_id` nullable unique FK, `current_revision` int, `created_at` | A photo reconstruction job belongs to the project. Manual rooms and template or share copies can create scenes without a job. The current revision must reference an existing revision of this scene after commit. |
| SceneRevision | `scene_id` FK, `revision` int, `schema_version` int, `manifest` jsonb, `created_by_id` nullable FK User, `created_at` | Unique scene/revision. Positive revision. Null author for initial worker publication. Manifest is authoritative. |
| Export (deferred) | `scene_revision_id` FK, `format` text, `status` text, `asset_id` nullable FK Asset, `error_code` nullable text, `lease_until` nullable timestamp, `fence` bigint, `created_at`, `finished_at` nullable | Unique revision/format for idempotent request. Ready requires a same-project validated asset. Index status/lease and creation time for recovery. |
| SceneRevisionAsset | `scene_revision_id` FK, `asset_id` FK | Derived index for asset lifecycle checks. Unique pair and index by asset ID. |

The local PoC implements catalog, templates, share publications and mock commerce. Review the migrations and OpenAPI for concrete field types and transport contracts.

| Entity | Proposed records and invariants |
| --- | --- |
| ProductVariant | Team-curated product identity, name, category, styles, dimensions, approved model asset and optional demo price. Retain referenced variants for saved layouts. |
| ProductSource | Variant, seller, product URL and/or shop contact. |
| Template | Saved revision reference, title, style, room type and visibility. User-published templates are exposed through shares. |
| SharePublication | Opaque token, owner, pinned revision, optional template and revocation state. Published views reference only assets authorized for sharing. |
| Cart / CartItem | At most one active demo cart per user. Each line records a variant and quantity. Cart version changes on update. |
| MockCheckout | Owner, cart version, attempt key, immutable fixture-priced lines and total, and simulated confirmation state. A retried attempt cannot produce a second confirmation. |

## Integrity and lifecycle

Enforce cross-project references and immutable metadata in transactional domain services. Use relational constraints for direct keys, cardinality and uniqueness. Maintain a derived revision-to-asset reference table with unique revision/asset pairs in the same transaction as the manifest. Use it for lifecycle checks and prevent asset deletion while references exist. Share revocation removes guest access without removing assets needed by an existing private copy. Treat project/scene current pointers as commit-time invariants with compatible FK or transactional locking.

Upload bytes become usable only after finalization validates and freezes their identity. Stage artifacts remain staged until publication. A worker crash between object and database writes can leave orphan bytes. Reconcile by immutable key and checksum before deleting staged objects past the approved grace period. Storage deletion uses explicit eligibility checks. General soft delete is deferred pending OQ-003. Use expand/backfill/contract for incompatible migrations, test against PostgreSQL, preserve historical manifests and rehearse restore before destructive schema changes.

For source uploads, a null session asset identifies an unverified session. Finalization reads a bounded snapshot, validates those same bytes and conditionally writes the immutable verified key before committing the asset and its SHA-256. The session row serializes completion and cleanup. Cleanup records success after the storage operations succeed and retains completed assets.

Post-job source cleanup expires the bytes seven days after the latest associated job termination once all associated jobs are terminal. The project row serializes cleanup with new job admission. The asset retains integrity and job-history metadata, with `source_deleted_at` recording successful deletion. `SceneRevisionVariant` protects variant identity for saved layouts. A share pins a revision and a product snapshot. Private copies have a new project and revision, and keep derived asset references through `SceneRevisionAsset`.

Verified source files without a job expire 24 hours after verification. Upload sessions retain the terminal content error for completion replays. `SceneObjectBinding` pins the asset and variant of an instance UUID for the life of its scene. Backfill retains the latest binding for any preexisting UUID that was already reused in historical revisions. Copied layouts start their own bindings.

If the GLB export candidate is approved, persist an export as PENDING before dispatch. Reconcile undelivered or abandoned export records from database state. Use an atomic claim with an expiry and a changing fence as for jobs. Only the current claim can complete the export.

See [business rules](BUSINESS-LOGIC.md) and [API](API.md).
