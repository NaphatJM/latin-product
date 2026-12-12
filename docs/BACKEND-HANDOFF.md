# Backend handoff for the Room Planner PoC

Run the repository's [local Compose stack](../README.md#local-docker-compose). Import [OpenAPI](../product_backend/product_backend/openapi.json) or fetch `/api/v1/openapi.json` from the API. All application paths below use the `/api/v1` prefix. Browser acceptance and hosted release evidence are tracked in the [test plan](../plans/TEST-PLAN.md).

## Browser integration

1. Start Google sign-in at `/auth/google/start/` and read the active account from `/auth/me/`. Fetch `/auth/csrf/` before unsafe requests and echo its masked `X-CSRFToken` response header on the next request, with same-origin cookies. The served OpenAPI describes the cookie names for the active environment. The current callback lands on `/` or `/signin/` with a generic error. The product browser app owns those destinations when integrated.
2. Create a private project and start a manual room with `/projects/{id}/manual-scene/`, copy a starter template, or submit a Mock Photo job. Reopen a project through `current_scene_id`, then load `/scenes/{id}/` and resolve model IDs through its `asset_urls` map. For an expired URL, request `/assets/{id}/download/` again. Manual footprints are metre coordinates on the XZ plane. Each wall starts at vertex `wall` and runs to the next vertex, wrapping at the end.
3. List catalog variants with `/catalog/products/`. Save a full editable object array with `base_revision`. Use stable instance UUIDs, recorded catalog size, `[1,1,1]` scale and XYZ Euler radians. On `409 revision_conflict`, retain the draft and use `error.details.current_revision` to guide reload or reapply. Asset IDs and variant IDs already pinned to an instance persist across revisions.
4. Publish a pinned revision with `kind` set to `layout` or `template`. Open its guest projection at `/shares/{token}/` within the API. The returned `view_url` is the product browser route. Render the share image from the saved revision's authorized browser view. A user copying a share gets a new private scene with independent revision history. The share product response includes both its saved sources and the current sources separately.
5. Set each cart line with `PUT /cart/items/{variant_id}/` and review the returned `version`. Confirm through `/cart/checkout/` with that version and an `Idempotency-Key`. Show the original confirmation on a successful replay. After `cart_changed`, reload and ask the participant to review the updated quote. Prices and totals are decimal strings. Checkout is simulated.

## Mock Photo

1. Fetch `/mock-photo/reference/`, upload its exact PNG bytes and complete the upload session. Use the returned verified `asset_id` as `source_asset_id` when calling `POST /projects/{id}/jobs/` with an idempotency key.
2. Follow `Location` and poll every two seconds while active. Expose the stage and state as text. A failed job can retry with a new idempotency key after the source and quota are rechecked. Cancellation and publication serialize on the job row.
3. After success, open the returned `scene_id`. Show the Mock label when `room.result_kind` is `mock` and indicate approximate scale when `scale_calibrated` is false.

The original synthetic input and prepared empty-shell GLB are bundled in `projects/fixtures/mock_rectangle_v1`. The input SHA-256 is `9f2c751527651cab64acc07b3fa7d7f7b5e51228c6a54e04423eb54e507f0f90`. The GLB SHA-256 is `4f3b7097047f144e887510e2684242fb43d6bdde34982314d8b0707870873939`. This pair uses original procedural geometry and an illustration of the same empty room. Scene v1 advertises nominal scale. The local scheduler reconciles the outbox every ten seconds. The demo profile uses a five-minute deadline, a 60-second lease, 5- and 15-second recovery backoffs, six submissions or retries per minute per account and one, two and four active jobs per project, account and deployment respectively.

The local stack runs Mock processing, outbox reconciliation and media cleanup in different Celery queues and worker processes. A verified upload without a job expires after 24 hours. A job source retains its existing seven-day rule. Retrying a terminal content validation uses a fresh upload session.

## Local starter data

Run `seed_room_planner_demo --owner <staff-username>` in the Django container to create the rectangle and L-shaped templates plus two varieties of side table. The meshes are original procedural size proxies. Their geometry and textures do not come from seller assets. Use Django Admin to curate the next candidates and `approve_catalog_model` to attach a prepared, rights-reviewed GLB with its provenance. These two starter entries use fixture prices.

The importer accepts prepared single-mesh GLB files with unindexed triangles, finite positions, optional normal vectors and simple materials. Flatten transforms and remove embedded textures and extensions before approval. Local defaults limit a scene to 250 objects and 500 revisions, and an account to 100 projects, 30 scene writes per minute, 500 share publications and 10 publications per minute. Identical scene saves reuse the current revision. The defaults are configurable for local verification. Hosted budgets remain subject to OQ-002.

| Variant | Recorded width × depth × height | Seller route |
| --- | --- | --- |
| LACK side table | 0.55 × 0.55 × 0.45 m | [IKEA Thailand product](https://www.ikea.com/th/en/p/lack-side-table-white-10449909/) |
| Adora side table | 0.40 × 0.40 × 0.555 m | Contact 1379 through [Index Living Mall](https://www.indexlivingmall.com/contacts). Dimensions from the [Adora product page](https://www.indexlivingmall.com/120026148). |

## Release evidence still required

Full catalog curation targets 50–100 products with recorded rights. Browser work includes integrated Room Studio conformance, share image render, Google callback destinations, and Manual and Mock Photo visual and accessibility acceptance. Hosted release needs a chosen topology, real OAuth session review, approved runtime limits, restore and rollback evidence and owner approval. Real AI has its own fixture, runtime and provider acceptance under TASK-01 and TASK-06.

## Recovery checks

For local verification run `docker compose ps`, check `/health/` and consult the `migrate`, `worker` or `beat` logs. `manage.py cleanup_uploads` runs staging, expired source and unpublished Mock shell checks on demand. The local test stack exercised a `pg_dump -Fc` and `pg_restore` round trip using scratch databases and a fixture digest. The worker integration test stores and reads the corresponding shell in MinIO.

For a hosted restore drill, pause writes and job admission before taking a coordinated database and object snapshot. Keep the application image tag, configuration identifiers and object checksums. Restore into an isolated instance, compare object keys and digests against the restored asset table, and verify private downloads, job reconciliation and checkout replay. Record approval for reopening writes. Rehearse rollback with the prior application image and a compatible snapshot before public release.
