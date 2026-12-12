# Project Progress Reconciliation

Date: 2026-12-12 (Asia/Bangkok)

This report reconciles the current setup without starting room reconstruction. No reference image was supplied to the modeling workflow and no real scene was created.

## Current state

- Branch: `refactor/repository-cleanup`
- HEAD: `c7073e8`
- Tracked working-tree changes: none
- Existing setup files remain untracked and preserved; no application source was deleted or moved.
- Blender 5.3.1 is installed at `D:\Blender\blender.exe` and is running.
- The in-session Blender MCP server is available and reports protocol 19, add-on 2.3, and native source.
- Blender MCP is provided through the Codex Desktop plugin/runtime in this workflow; standalone CLI registration is not required.

## Readiness gates

| Gate | State | Evidence |
|---|---|---|
| `ENVIRONMENT_READY` | PASS | Blender MCP add-on status is up to date; Blender 5.3.1 responds. |
| `AGENTS_READY` | PASS | All seven TOML agents parse, and the shared Desktop tool surface exposes the Blender MCP capabilities referenced by their instructions. |
| `EXPORT_PIPELINE_READY` | PASS | Synthetic two-root scene saved and exported; repository validator passed with two roots and stable metadata. |
| `REFERENCE_IMAGE_READY` | FAIL | No owner-supplied room image is present. |
| `MODELING_AUTHORIZED` | FAIL | `START_MODELING` has not been issued for a supplied image. |
| `READY_FOR_MODELING` | NO | Blocked only by the absent reference image and the required explicit `START_MODELING` authorization. |

## Codex Desktop connectivity

- `CODEX_CLIENT`: DESKTOP
- `MCP_CONNECTION_TYPE`: PLUGIN
- `MCP_CONNECTIVITY`: PASS
- `STANDALONE_CLI_REQUIRED`: NO
- `TECHNICAL_READY`: YES
- `AGENTS_READY`: YES
- `EXPORT_PIPELINE_READY`: YES

Evidence: the Desktop-provided Blender MCP tools returned `get_addon_status` with `source: native`, `up_to_date: true`, protocol 19, add-on 2.3, and Blender 5.3.1. `get_scene_info` also returned the live default scene. The seven project agents (`vision_analyst`, `room_architect`, `furniture_artist`, `material_artist`, `scene_composer`, `quality_inspector`, and `web_export_engineer`) all parse successfully and reference capabilities present in that shared MCP surface. The prior synthetic export and contract tests remain valid evidence for the export pipeline.

## Synthetic MCP smoke test

Run folder: `output/mcp-reconcile-20261212/`

- Scene inspection: PASS; the original `Scene` contained only the default Cube, Light, and Camera.
- Blender Python execution: PASS.
- Isolated synthetic scene: PASS; scene `MCP_Reconcile` used two top-level editable furniture roots.
- Material assignment: PASS; chair and table materials were assigned to mesh children.
- Hierarchy: PASS; each root had two mesh descendants and roots were not nested.
- Identity metadata: PASS; UUID `object_id` and stable `asset_id` were written to GLB node extras.
- Viewport screenshot: PASS; synthetic viewport captured through Blender MCP.
- Save `.blend`: PASS; `room.blend` exists in the run folder.
- Export GLB: PASS; `room.glb` exists and is self-contained.
- GLB structural validation: PASS; `scene.json` reports exactly two editable roots.
- Metadata validator correction: PASS; `blender/scripts/validate_glb.py` now preserves and validates `object_id` in `scene.json`.
- Blueprint adapter unit tests: PASS (`2 passed`).
- Full Khronos validator: NOT TESTED by the repository validator.
- Visual QA beyond the MCP screenshot: NOT TESTED.

The original Blender scene was restored after the synthetic test. No existing Blender objects were modified.

## Contracts and conventions

- Internal blueprint remains versioned, relative, Blender Z-up, and uncertainty-preserving.
- External Web Manifest v1 remains Y-up with nominal metres and stable object identity.
- Blender's glTF exporter is the sole Z-up to Y-up conversion authority (`export_yup=True`); the adapter must not pre-convert transforms.
- `object_id` is authoritative identity, `asset_id` is the stable asset key, and both are persisted in blueprint, manifest, and GLB extras.
- Furniture roots are top-level editable nodes; child mesh transforms remain inside the GLB hierarchy.
- `output/<run_id>/` contains `blueprint.json`, `run_status.json`, `qa.json`, `room.blend`, `room.glb`, `scene.json`, and `validation_report.json` as available.
- Future owner-supplied images belong at `blender/input/room_01.jpg` (or an explicitly named equivalent). The directory is now documented and ignored by Git.

## Existing progress retained

The earlier audit, backup verification, starter-kit review, shared contracts, fixture, agent TOML files, export script, validator, and backend test results remain the baseline. Previously recorded backend status was `60 passed` with Ruff passing; this reconciliation did not alter application behavior.

## Remaining blockers and next actions

1. If required by the project’s release gate, run an external Khronos glTF validation pass and a formal axis-marker fixture; these were not available in the current repository validator.
2. Place the owner-supplied reference image at `blender/input/room_01.jpg`.
3. Issue `START_MODELING` only after the owner confirms the image.

Until then, do not reconstruct a room, fabricate a blueprint, or invoke the modeling agents on real content.

## Authorized room run: room-01-20261212-01

The owner supplied `blender/input/room_01.jpg` and issued `START_MODELING` on 2026-12-12. The Desktop Blender MCP preflight passed (native add-on 2.3, protocol 19, Blender 5.3.1), and the original live scene was inspected before mutation. The unique output directory is `output/room-01-20261212-01/`.

- Vision analysis: COMPLETE. The actual `vision_analyst` agent inspected the reference and identified one bed, two shaded windows, wood floor, striped left wall, and two ceiling lights. `blueprint.json` records relative Blender Z-up geometry, persistent UUIDs, source evidence, and uncertainty for occluded features.
- Room architecture: COMPLETE. The actual `room_architect` agent executed `scripts/room_architect.py` through Blender MCP in the dedicated `Room01_Run` scene, creating ten tagged roots and 183 mesh children. `checkpoints/architecture.blend` was saved; the original scene remains untouched.
- Furniture: COMPLETE. The actual `furniture_artist` agent executed `scripts/furniture_artist.py` through Blender MCP. `Bed_01` has 17 individually parented mesh parts, including shaped duvet, pillows, seams, and brown trim; `checkpoints/furniture.blend` was saved.
- Materials: COMPLETE. The actual `material_artist` agent executed `scripts/material_artist.py` through Blender MCP, tuning 19 glTF-compatible Principled materials. `checkpoints/materials.blend` was saved.
- Composition: COMPLETE. The actual `scene_composer` agent executed camera and lighting scripts through Blender MCP and rendered `previews/composed_01.png` through `composed_03.png` plus a top view. `checkpoints/composition.blend` and two refinement checkpoints were saved. Preview 02 retains the striped wall; preview 03 enlarges the bed but crops it. Floor and shade fidelity remain under review.
- Quality review: COMPLETE WITH FAIL. The actual read-only `quality_inspector` agent inspected the scene and compared the reference with rendered previews. `qa.json` confirms 11 unique roots, 200 materialed meshes, and bed floor contact, but flags pale floor, over-white blinds with a diagonal shadow, and cropped striped wall as major visual issues.
- Visual refinement round 3: COMPLETE. The `material_artist` agent darkened five walnut plank tones, warmed Roman shade materials, deepened bed trim, and tuned downlight emission. The `scene_composer` agent rendered `previews/composed_04.png` and saved `checkpoints/composition_refine_03.blend`. The striped wall is still a narrow band and a diagonal wedge persists on the right shade. Repeat QA is pending; the three-round budget is exhausted.
- Final quality reinspection: FAIL. `qa.json` records two unresolved major visual issues after all three rounds. The model remains a reviewable internal POC checkpoint, but the existing Blender workflow gates final export on QA approval. Export preflight is next; final publication is blocked pending owner direction.
- Export preflight: COMPLETE AND BLOCKED. The actual `web_export_engineer` agent inspected `Room01_Run` through native Blender MCP: 11 unique tagged roots and 200 owned meshes passed structural checks. It wrote `export_preflight.json`. Final `room.blend`, `room.glb`, and `scene.json` were not generated because QA did not approve export. `validation_report.json` records this as BLOCKED, not a GLB pass.
- Web contract gap: `blender/scripts/validate_glb.py` currently emits a structural inventory under `scene.json`, not the API Manifest v1. A post-export transform extraction and `contracts.blueprint_to_manifest.build_manifest` step is needed. The API asset references also require scoped UUIDs, while this run's `asset_id` values are slugs; backend asset UUID mapping and `room.background_asset_id` are unresolved. No API contract was changed.

Current run status: `blocked_quality_gate`, awaiting owner choice. The owner may explicitly accept the two documented visual limitations for a labeled internal POC export, or authorize one more targeted refinement and repeat QA. Web API publication remains separate and requires the asset mapping and Manifest v1 work above.

The earlier readiness gate is superseded for this authorized run. It remains historical setup evidence above.

## Owner-authorized targeted refinement and contract repair

The owner authorized one additional visual round after the above QA failure. A fresh `checkpoints/pre_refine_04.blend` was saved before edits. Read-only projection checks showed that the striped wall mesh exists but its rear edge projected at about 5% of image width; a candidate reference camera projects it near 19% while retaining the bed and both windows. Read-only ray inspection found the right blind wedge on one continuous fabric face. Temporary diagnostic renders isolated the cause to `Run01_Right_Window_Fill`: the wedge appeared with that light alone and disappeared without the window lights.

The first combined refinement render caused Blender to exit with WinError 10054 before any new preview or checkpoint was written. Blender was reopened from `pre_refine_04.blend`; its installed MCP add-on was enabled in the UI and native protocol 19 connectivity was restored. The composer is retrying in separate scene-change and render calls. Previous checkpoints and previews remain intact.

The recovered composer pass completed: `checkpoints/composition_refine_04.blend` and five new previews (reference angle, isometric cutaway, top cutaway, right blind close-up, and striped wall close-up) were produced through separate MCP calls. The right fill light was replaced with a broad interior bounce, eliminating the blind wedge, and the reference camera now includes a substantial left striped wall band. All 11 roots and 200 meshes remain unchanged. Independent QA is pending; the bed still appears smaller and tidier, and the floor lighter, than in the source photo.

Independent round-4 QA: PASS for a clearly labeled internal POC only. `qa.json` preserves the prior failed review and records remaining minor differences in floor grain, blind fabric, bedding, and downlights. Web export and manifest validation are in progress. Production readiness remains unclaimed.

First export validation found three glTF scenes in the GLB: the intended `Room01_Run`, the earlier synthetic `MCP_Reconcile`, and Blender's original `Scene`. All first-export files were preserved under `output/room-01-20261212-01/exports/failed-v1/`, including the failed validation report. The exporter now requests only the active scene, and the structural validator rejects any extra scenes. A corrected versioned export is in progress.

Contract work: the internal blueprint/GLB `asset_id` slug is a local node-matching key, while Manifest v1 `objects[].asset_id` and `room.background_asset_id` are scoped Asset UUID references under `docs/API.md`. The adapter now requires an explicit local-key-to-Asset-UUID mapping; `contracts/glb_to_manifest.py` reads exported Y-up GLB root transforms without a second axis conversion. The structural validator writes `glb_structure.json` so it cannot silently replace the Web Manifest `scene.json`. Backend Asset scope and validation remain a separate publication gate.

Room 01 closed as an internal POC: round-4 QA passed for POC scope. The first GLB mistakenly included three Blender scenes and was preserved under `exports/failed-v1/`. The corrected active-scene export at `output/room-01-20261212-01/room.glb` contains exactly one scene, 11 editable roots, and 200 owned mesh nodes. `scene.json` matches the GLB's Y-up transforms; `validation_report.json` passes structural and contract checks. `room.blend` is saved. Production Web API publication remains blocked because the run's Asset UUID is a local placeholder rather than a scoped backend record. The source `.blend` copy may retain unrelated Blender scenes, while the GLB is isolated.

## Sequential batch: room_02 then room_03

The owner issued `START_MODELING` for both images. `blender/input/room_02.jpeg` and `blender/input/room_03.jpg` were verified locally; the latter filename was discovered from the directory. Native Blender MCP protocol 19 is connected. The unique batch folder is `output/batch_20261212_01/`, with isolated room folders and batch status/report files. Room 02 vision analysis is in progress. Room 03 will begin only after room 02 is exported and validated.

Room 02 vision analysis completed from the actual image: `room_02/blueprint.json` records 15 unique roots for the narrow bedroom, including bed, desk, chair, plants, curtained rear window, and observed decor. Architecture modeling is in progress.

Room 02 architecture completed through native Blender MCP in isolated `Room02_Batch`: seven blueprint-tagged roots and 557 meshes, including a 520-panel chevron floor, rear window opening, and pleated sheers. `room_02/checkpoints/architecture.blend` is saved. Furniture modeling is in progress.

Room 02 furniture/decor completed through native Blender MCP: eight additional independent roots and 144 meshes, including a 37-part slatted bed with shaped bedding, curved chair, desk, large plant, laptop, framed art, small plant, and partial foreground surface. `Room02_Batch` totals 15 unique roots and 701 owned meshes; `room_02/checkpoints/furniture.blend` is saved. Material tuning is in progress.

Room 02 material tuning completed: 33 glTF-compatible PBR materials cover all 701 meshes without external textures. `room_02/checkpoints/materials.blend` is saved. Composition and reference-matched rendering are in progress.

Room 02 composition completed: five preview renders including `reference_03.png`, `isometric_02.png`, and `top_cutaway_02.png`; two camera refinements and checkpoints are saved. The scene is still paler and more stylized than the photo. Independent visual QA is in progress; one targeted refinement round remains.

Independent room 02 QA failed visual similarity while passing hierarchy and geometry checks: rigid sheers, sparse foreground plant, and washed-out floor/bedding. `room_02/qa.json` records the evidence. `room_02/checkpoints/pre_refinement_03.blend` was saved; one coordinated final refinement round is in progress.

Room 02 final refinement completed with 15 roots and 685 meshes. Final QA still fails visual fidelity after three rounds because the curtain lower edge and broad-leaf plant remain stylized; structure, contacts, materials, and editability pass. The run is explicitly labeled INTERNAL_POC and export is proceeding only under that label, with production readiness false.

Room 02 is closed as INTERNAL_POC: `room_02/room_02.glb` has one `Room02_Batch` scene, 15 editable roots, 685 meshes, unique IDs, no external URIs, and Manifest v1 transforms matching exported Y-up nodes. `WEB_HANDOFF.md` and `validation_report.json` document the visual FAIL and the backend Asset UUID publication block. Room 03 processing is now beginning in a separate isolated scene from `blender/input/room_03.jpg`.

Room 03 vision analysis completed from the discovered `blender/input/room_03.jpg`: `room_03/blueprint.json` records 18 unique roots for the dim bedroom/study scene with explicit observed and inferred geometry. Architecture modeling is in progress.

Room 03 architecture completed through native Blender MCP in isolated `Room03_Batch`: eight tagged roots and 46 meshes, with Room02_Batch and the original Scene preserved. Furniture modeling is in progress.
