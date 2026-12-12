# API contract

Prefix `/api/v1/`. Use JSON, ISO 8601 UTC timestamps, opaque identifiers, and same-origin Django sessions after Google sign-in. Require CSRF for unsafe app requests. Requests below omit the prefix. All private resource operations require an active account and owner access. The explicit guest share projection has its own read boundary. Route and shape details below are proposals subject to the gates in SPEC.md. Account deactivation uses controlled Django administration.

The implemented PoC routes are described in [OpenAPI](../product_backend/product_backend/openapi.json) and served at `/api/v1/openapi.json`. Consent, Real AI and GLB export entries in this document describe gated future work.

The CSRF bootstrap includes a masked `X-CSRFToken` response header for unsafe requests. The served OpenAPI reflects the app's cookie configuration. Identical scene saves keep the same revision. Oversized object lists are validation errors and account write or count budgets return `429`. For project-scoped shells, a guest share returns an application asset URL with a short-lived grant that also checks that the share is active.

## Auth

| Method and path | Input | Success |
| --- | --- | --- |
| GET `/auth/google/start/` | None | Redirect to Google and bind a short-lived login attempt to the browser |
| GET `/auth/google/callback/` | Google `code` and `state`, or provider error | Validate the attempt, create or resolve the account, rotate the app session and redirect to a fixed app route |
| GET `/auth/csrf/` | None | 204 and CSRF cookie |
| POST `/auth/logout/` | None | 204 and invalidated app session |
| GET `/auth/me/` | None | 200 `User` |

`User` has `id` (opaque string) and `username` (string). Unsigned, expired or inactive sessions return a generic 401 on protected routes. Callback failures redirect to a fixed sign-in error page with a safe error code.

`GET /auth/me/` returns `Cache-Control: no-store` for both signed-in and unauthenticated requests.

## Projects and uploads

| Method and path | Input | Success |
| --- | --- | --- |
| POST `/projects/` | `{name}` nonblank string | 201 `Project` |
| POST `/projects/{id}/manual-scene/` | Proposed shape and dimension payload, e.g. rectangle width and length or an L-shaped footprint | 201 scene manifest with empty object list |
| GET `/projects/` | Optional `cursor`, `limit` | 200 page of `Project` |
| GET `/projects/{id}/` | UUID | 200 `Project` |
| POST `/uploads/` | `{project_id, media_type, bytes}` | 201 `{id, upload_url, required_headers, expires_at}` |
| POST `/uploads/{id}/complete/` | UUID | 200 `{asset_id, status: "verified"}` |

`Project` has `id`, `name`, nullable `current_scene_id`, and `updated_at`. Upload size is a positive integer. PoC types are JPEG, PNG and WebP subject to decoder validation. Upload completion is replay-safe after successful verification and verifies actual stored bytes. Use scoped upload URLs only for the indicated method and headers.

Send the exact image bytes with `PUT` and the signed `Content-Type` and `Content-Length` returned by the API. Browsers set `Content-Length` from the body. Then call completion with the authenticated session and CSRF cookie. A missing upload or an expired unverified session returns 409. Verified source images can be downloaded through the asset route by their active project owner.

## Jobs

Mock Photo is fixture-only. The published scene has `room.result_kind: "mock"` and `scale_calibrated: false`. Download the approved synthetic PNG at `GET /mock-photo/reference/`, upload those exact bytes through the verified upload flow, then submit its `source_asset_id`. The API accepts an empty retry body and uses the original fixture and configuration. The accepted job status URL is in `Location`. Poll every two seconds while active in the local demo.

| Method and path | Input | Success |
| --- | --- | --- |
| POST `/projects/{id}/consents/` | `{disclosure_version, provider_ids}` and affirmative user action | 201 `{id, granted_at}` |
| POST `/projects/{id}/jobs/` | `Idempotency-Key` header, `{source_asset_id, consent_id?}` | 202 `Job` with status URL in Location |
| GET `/jobs/{id}/` | UUID | 200 `Job` |
| GET `/projects/{id}/jobs/` | Optional `cursor`, `limit` | 200 page of `Job` |
| POST `/jobs/{id}/retry/` | `Idempotency-Key` and optional `{consent_id}` | 202 linked `Job` with Location |
| POST `/jobs/{id}/cancel/` | UUID | 202 `Job` or 200 when already cancelled |

`Job` has `id`, `project_id`, `status` (business state enum), nullable `stage_key`, nullable integer `progress` from 0 to 100, nullable `scene_id`, nullable `retry_of_id`, `created_at`, and nullable `error` using the error object below. Same owner, target, idempotency key and canonical request replay the original job. Key reuse with a different operation or request returns 409 within the project. Service records an immutable configuration derived from the approved pipeline profile. Additional tuning fields require PoC evidence before exposure.

Consent requests carry a disclosure version string and a nonempty list of provider ID strings selected from the server-approved disclosure. The service derives the approved data classes and configuration from that disclosure and records the effective scope. Consent withdrawal channel and treatment of data already sent are gated by OQ-003.

## Scenes and assets

| Method and path | Input | Success |
| --- | --- | --- |
| GET `/scenes/{id}/` | UUID | 200 `{manifest, asset_urls}` |
| PATCH `/scenes/{id}/` | `{base_revision, objects}` with the complete editable object list | 200 `{manifest}` |
| GET `/assets/{id}/download/` | Referenced authorized asset or approved catalog UUID | 200 `{url, expires_at}` |

`asset_urls` maps asset UUID strings to `{url, expires_at}`. A stale save returns 409 `revision_conflict` with `current_revision` in error details. Server assigns the next revision and preserves room geometry, source and calibration metadata. Catalog objects refer to a variant as well as its approved model. Existing instances retain their model and variant when edited. The server accepts scale `[1, 1, 1]` for catalog products in this PoC. Room openings and object transforms use the coordinate rules in the [backend handoff](BACKEND-HANDOFF.md).

### Proposed manifest

```json
{
  "schema_version": 1,
  "scene_id": "10000000-0000-4000-8000-000000000001",
  "revision": 1,
  "units": "meter",
  "scale_calibrated": false,
  "up_axis": "Y",
  "room": {"source": "photo", "background_asset_id": "10000000-0000-4000-8000-000000000002"},
  "objects": [
    {
      "id": "10000000-0000-4000-8000-000000000003",
      "name": "Chair",
      "category": "furniture",
      "product_variant_id": "10000000-0000-4000-8000-000000000005",
      "asset_id": "10000000-0000-4000-8000-000000000004",
      "transform": {"position": [0, 0, 0], "rotation": [0, 0, 0], "scale": [1, 1, 1]}
    }
  ]
}
```

This example shows a photo-derived room after product placement. Initial photo results have an empty object list. Manual rooms use entered dimensions, with the shape payload and support for a generated shell asset to be reviewed under OQ-006. Template and share copies retain the room geometry and provenance metadata needed by the editor. Object ID is a stable UUID, unique within the snapshot. Each vector contains exactly three finite numbers. Rotation uses radians in XYZ order. Scale components must be positive. Names and categories are strings. Every asset reference must have the correct scope and validated GLB type.

## Catalog, templates and sharing

| Method and path | Input | Success |
| --- | --- | --- |
| GET `/catalog/products/` | Optional style, category and pagination filters | 200 page of approved variants with dimensions, model references and seller sources |
| GET `/templates/` | Optional style, room type and pagination filters | 200 page of team starter templates |
| POST `/templates/{id}/copy/` | Optional new project name | 201 owned project seeded from a starter template |
| POST `/scenes/{id}/shares/` | Saved revision, layout or template type, and title/style/room type for templates | 201 share identifier and view URL |
| GET `/shares/{token}/` | Share token, guest read | 200 share-safe design, presentation assets and product list |
| POST `/shares/{token}/copy/` | Optional new project name, active account with a valid app session | 201 owned project seeded from the published design |
| DELETE `/shares/{token}/` | Active owner with a valid app session | 204 revoked |

A render of the saved layout can be generated from the authorized browser view for image sharing. Resolve shared assets through share authorization or use approved catalog presentation assets. The share response excludes private identifiers used to fetch uploads and jobs.

## Cart and simulated checkout

| Method and path | Input | Success |
| --- | --- | --- |
| GET `/cart/` | Active account with a valid app session | 200 own demo cart with server-derived totals |
| PUT `/cart/items/{variant_id}/` | Quantity, with zero removing the line | 200 updated cart |
| POST `/cart/checkout/` | Idempotency key and reviewed cart version | 201 single simulated confirmation or 200 replay |

Send `{quantity}` to update a line and `{version}` with an `Idempotency-Key` to confirm the quote returned by the cart API. The version is an opaque token that covers cart identity, revision, availability and fixture prices. The confirmation contains demo status, lines and a combined fixture total. Prices are decimal strings and a three-letter currency. Reject stale quotes, empty carts and unavailable demo listings. A combined quote requires one currency. A direct store visit is outside the checkout flow.

## GLB exports (deferred)

These routes describe the FR-007 candidate and are outside the PoC demo contract.

| Method and path | Input | Success |
| --- | --- | --- |
| POST `/scenes/{id}/exports/` | `{revision, format: "glb"}` | 202 `Export` for accepted work or 200 for an existing terminal export |
| GET `/exports/{id}/` | UUID | 200 `Export` |
| GET `/exports/{id}/download/` | UUID | 200 `{url, expires_at}` for ready export |

`Export` includes `id`, `scene_id`, `revision`, `format`, `status` in PENDING/RUNNING/READY/FAILED and nullable `error`. Requests are deduplicated by scene revision and format. Recover transient operations within an approved bounded execution budget.

## Errors, pagination and limits

Errors use `{"error":{"code":"revision_conflict","message":"The scene revision changed.","details":{"current_revision":4},"request_id":"..."}}`. Omit sensitive details. Use 400 for schema validation, 401 for missing, expired or invalid credentials, 403 for CSRF or permitted resource with prohibited action, 404 for absent or out-of-scope resources, 409 for state conflicts, 413 for size limits, 415 for unsupported format, 422 for decoded media or scene validation, 429 for request limits with Retry-After when known, and 503 for temporarily unavailable service capacity. Use stable domain codes such as `consent_required`, `invalid_media` and `export_not_ready`. The API describes provider exhaustion through durable job status once accepted.

Pages return `{items, next_cursor}` with a nullable opaque cursor. Projects and jobs sort newest first by their indicated timestamps and ID, and catalog variants by ID. Allow only the documented filters. Validate cursor and clamp page size to configured bounds. Approve upload, page size and rate settings in the linked OQs. Produce and validate OpenAPI during TASK-09.

See [security](SECURITY.md), [business rules](BUSINESS-LOGIC.md) and [database](DATABASE.md).
