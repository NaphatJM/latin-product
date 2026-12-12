# Habitat MVP V9 — Separate model and image directories

Standalone HTML/CSS/JS room decoration prototype based on V5. All runtime models and images are local. No AI API, backend, external requests or Blender MCP required.

## Setup (Windows)

1. Extract the ZIP. Open the `furniture-mvp` folder.
2. Double-click `COPY_MODELS.bat`. It copies missing files from `D:\YWC21\ywc21-hackathon-lat\public\models` into the MVP's `models` directory without overwriting existing copies or changing the source files. Alternatively, manually copy the three files.
3. Double-click `START_LOCALHOST.bat` or run `python -m http.server 8080 --bind 127.0.0.1` from `furniture-mvp`.
4. Open http://127.0.0.1:8080/ . Use a different port if another server is active.

```
models/
  simple_room.glb      # default showcase
  personal_room.glb    # after photo selection + Preview 3D room
  template_room.glb    # Templates > Use template
```

The user's three new GLBs are NOT included in the ZIP (only their filenames and Windows directory were provided). If simple_room.glb is missing or fails to load, the original V5 room is shown with a conspicuous demo notice. The other two rooms are never replaced silently. The notice also offers a session-only local GLB picker matching those three exact filenames. For the self-contained HTML, use that picker or run via localhost with a sibling models/ directory.

## Flow

- Start in Simple room; browse furniture, add furniture and choose one of three variants. Drag furniture to move; drag green ring to rotate. Cart quantities derive from the placed objects.
- Upload room photo opens a local image chooser with a preview (JPG/PNG/WebP, up to 15 MB). The Preview 3D room button loads the prebuilt personal_room.glb. **This is a simulation, not real image-to-3D generation.** The image is decoded locally, never uploaded to a remote server, and is not persisted in the layout.
- Templates contains exactly one option, Bedroom template. Use template loads template_room.glb; Start fresh reloads it.
- Switching rooms starts a new layout and clears the cart. Switching away from a room with furniture prompts for confirmation; the upload dialog explicitly warns before previewing. Failed loads preserve the previous room. Undo restores the previous room and furniture. Save / export records room_id with the furniture layout and variants. The v6 localStorage key is separate from V5.
- Display dimensions are calculated from GLB bounding boxes, not verified room measurements. Each model is translated to a consistent bottom corner and scale can be calibrated. Existing V5 cutaway and bed toggles are only available for recognized root names.

## Tests and limitations

Chromium browser tests exercised all three route slots using the original V5 room as a test fixture; verified photo validation/preview, switching, confirmation/cancel, cart clearing, undo, saved room_id, and missing-file errors. The test fixture was not shipped as any of the three requested models. The actual user GLBs are untested, as they are on the user's PC. Browser persistence was simulated in the test. The V5 Canvas software renderer supports basic triangle geometry and material factors; it does not reproduce texture maps, transparency, advanced PBR, compressed meshes or other advanced glTF features. Large models (e.g. the 9.7 MB simple_room.glb) may render slowly or require migration to Three.js GLTFLoader. Product photos and store information remain user-supplied; no actual checkout.

## V7 — Product photos and example sources
Run COPY_ASSETS.bat after COPY_MODELS.bat. It copies public/assets/table.jpg, chair.jpg and bed.webp to the MVP assets directory without overwriting existing files. These photos are not included because only filenames were provided. They are matched by category, not verified exact product identity. Default demonstration sources: desk = Shopee, chair = Lazada, bed = Local store. Icons are illustrative local SVGs, not official brand artwork. No verified store URLs or prices are invented. Change sources via Manage source data. Choose product photos lets the standalone HTML select the three exact filenames directly from disk; these photos are stored in localStorage where available, or retained for the session if storage is unavailable. Missing images fall back to labeled placeholders. Original room switching, cart, variants and rotation are preserved.

## V7 — Room boundary protection

Always enabled. The permitted rectangular floor area is computed from identified floor mesh geometry (floor/ground naming), otherwise the normalized room scene bounds are used as an explicitly labeled estimate. A conservative inset of up to 10 cm is used. The rotated furniture footprint is computed from the selected variant's width and depth. Dragging clamps the entire footprint inside the allowed rectangle; an orange dashed boundary appears when dragging is blocked. Rotation is rejected if the new angle would exceed the boundary at the current center. Adding, duplicating, switching variants, restoring older layouts and room calibration also enforce placement limits; oversized configurations are rejected. Furniture is placed at the detected floor top. This is rectangular X/Z boundary protection, not exact polygon collision, wall mesh intersection or furniture-to-furniture collision. Irregular rooms and unnamed floors may need explicit floor boundary data. The three user room GLBs are not available here, so actual limits for those files require local verification.

Chromium tests with the original room fixture: source labels, synthetic photo upload by filename, 24 combinations of rotation/corner clamping, real mouse drag beyond the room, rotation feasibility at boundary, larger variant clamping, duplicate, cart count, save and undo. Actual user photos and actual new room geometry remain untested.

## V8 — Template cover

The template card uses `assets/template.png` (see templates.json). Run COPY_ASSETS.bat to copy the owner image from public/assets/template.png, or copy it manually. It is not bundled because the image has not been supplied here. If unavailable, a labeled placeholder appears. The Choose template image button can load the image for the current session, including in the standalone HTML. The template GLB remains models/template_room.glb. All V7 behavior is unchanged.

## V9 — Asset directory cleanup
All GLB files are stored in `models/`, including the three bundled furniture models and `demo_room.glb` (the original fallback room). All product, template and brand images are stored in `assets/`. No GLB remains under `assets/`.

```text
models/
  simple_room.glb       # copy from owner PC
  personal_room.glb     # copy from owner PC
  template_room.glb     # copy from owner PC
  desk.glb              # bundled
  chair.glb             # bundled
  bed.glb               # bundled
  demo_room.glb         # bundled fallback
assets/
  table.jpg             # copy from owner PC
  chair.jpg             # copy from owner PC
  bed.webp              # copy from owner PC
  template.png          # copy from owner PC
  bedroom-01.png        # old bundled preview (reference only)
  brands/               # bundled store icons
```
Catalog and room paths, as well as embedded standalone HTML asset keys, use the same structure. `COPY_MODELS.bat` and `COPY_ASSETS.bat` continue to copy the owner files without overwriting existing files. No changes to the original room or furniture binaries.

## V10 — Existing room furniture editing

The GLB loader preserves furniture grouping and identifies movable furniture using explicit glTF node extras (`category: furniture`, `editable: true`, `object_id`) or conservative furniture node-name matching. Descendant geometry is moved together; the original materials are retained. Architectural nodes, unknown nodes, and explicitly non-editable nodes remain locked. The detector is not semantic segmentation: a room exported as one combined mesh cannot be edited object-by-object. Name matching may need adjustment for specific GLBs. Prefer correctly tagged, separately grouped furniture roots.

Select an original item in the viewport or in the **In your room** list (marked Original). Drag the item to move, drag its green ring to rotate, or use **Reset original placement**. Room boundary constraints apply to moved originals using their actual model bounding dimensions. Existing original elevation is preserved. Original items do not enter the cart and are not removed by Clear added items. Adding a catalog bed no longer automatically hides the original bed; the existing visibility checkbox still works. Layout JSON stores `original_objects` independently of catalog `objects`, with room-local identifiers, positions and yaw. Old layouts without this field restore original furniture to its original positions. Original models on disk are not rewritten. New-room switches reset original furniture; undo restores the previous layout.

Verified with the bundled demo GLB (one original furniture root, Bed_01), Chromium canvas rendering and mocked localStorage: selection, actual pointer drag, boundary clamping, rotation ring drag, stable position during rotation, reset, layout import/save, undo, cart exclusion, catalog addition/clear, template switching. The owner's three actual GLBs were not available for testing; use COPY_MODELS.bat and COPY_ASSETS.bat. As with V9, collision is rectangular floor-boundary only, not object-object collision. Complex GLB features remain subject to the Canvas renderer limitations.
