# Room 02 Web Handoff — INTERNAL POC

Status: structural export and Manifest v1 generation passed; visual QA remains FAIL after the three authorized refinement rounds. This artifact is not production-ready.

## Artifacts

- `room.blend` — Blender save copy from the isolated `Room02_Batch` scene.
- `room.glb` — canonical full-scene GLB, exported with Blender glTF Y-up conversion.
- `room_02.glb` — former delivery-name copy of the canonical GLB. The demo copy now lives at `product_frontend/demos/furniture-mvp/models/template_room.glb`.
- `scene.json` — Web Manifest v1 generated from the exported GLB transforms.
- `blueprint.json` — internal Z-up blueprint.
- `qa.json` — independent visual and structural QA evidence.
- `glb_structure.json` and `validation_report.json` — structural validation and handoff status.

## Contract and editability

The GLB contains one active scene (`Room02_Batch`), 15 uniquely identified editable roots, and 685 owned mesh nodes. Root extras preserve unique UUID `object_id` values and local `asset_id` keys. Manifest transforms are derived from the exported Y-up GLB; no second axis conversion is applied. No external resource URIs were detected.

`asset_references.json` maps local asset keys to an internal placeholder UUID for this POC. Web API publication is blocked until each reference resolves to a real scoped backend Asset record. Do not publish this run through the production API.

## Visual limitations

The curtains retain a regular/scalloped lower edge and the foreground plant remains angular/paper-like compared with the reference. Floor and bedding texture are simplified. These limitations are recorded in `qa.json`; do not represent this run as photorealistic or production-ready.

Optional Khronos validation was not run.
