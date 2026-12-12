# Blender MCP workflow instructions

Root AGENTS.md remains authoritative for product scope, security, and repository changes. These instructions add the Blender MCP workflow boundary.

## Safety and sequencing

- Blender MCP is the only approved modeling interface for this workflow.
- Inspect the active Blender scene and file before any mutation.
- Use a dedicated new scene or an explicitly approved run folder; preserve unrelated Blender work.
- Only one agent may mutate the shared Blender scene at a time. Vision analysis and quality inspection are read-only.
- Save reusable bpy scripts under the run scripts directory and inspect them before MCP execution.
- Do not use 3D-RE-GEN, paid APIs, unapproved external assets, arbitrary OS commands, or external uploads.
- Stop and report the blocker if Blender MCP is unavailable. Do not silently substitute another execution path.

## Run contract

Use output/<run_id>/ or an explicitly approved external run directory containing:

    blueprint.json
    run_status.json
    scripts/
    checkpoints/
    previews/
    qa.json
    room.blend
    room.glb
    scene.json
    validation_report.json

Blueprint coordinates are Blender Z-up and relative. The exported GLB is glTF Y-up. Use blender/scripts/export_scene.py with export_yup enabled, then derive scene.json from the exported GLB. Do not apply the axis conversion twice.

## Modeling boundaries

- RoomShell owns fixed architecture.
- Furniture roots are top-level empties with stable object_id, asset_id, category, and editable metadata.
- Furniture parts are children of their root; editable roots are never nested.
- Materials must remain glTF-compatible and use approved local or licensed resources.
- Quality inspection must not mutate the scene and must record unrun checks as blocked or not tested.
- Export occurs only after QA approval and writes a new run folder without overwriting final deliverables.
