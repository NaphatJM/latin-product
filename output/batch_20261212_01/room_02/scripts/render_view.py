"""Render one room_02 view per Blender MCP call, restoring cutaway visibility."""

from pathlib import Path

import bpy


RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
SCENE = bpy.context.scene
if SCENE.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch")
if VIEW_NAME not in {"reference_01", "reference_02", "reference_03", "isometric_02", "top_cutaway_02"}:
    raise ValueError("Unknown view")
camera_name = {
    "reference_01": "Room02_Reference_Camera",
    "reference_02": "Room02_Reference_Camera",
    "reference_03": "Room02_Reference_Camera",
    "isometric_02": "Room02_Isometric_Camera",
    "top_cutaway_02": "Room02_Top_Camera",
}[VIEW_NAME]
target = RUN / "previews" / f"{VIEW_NAME}.png"
if target.exists():
    raise FileExistsError(target)
camera = bpy.data.objects[camera_name]
reference = bpy.data.objects["Room02_Reference_Camera"]
ceiling = bpy.data.objects["room_ceiling"]
left_wall = bpy.data.objects["room_left_wall"]
hide = []
if VIEW_NAME not in {"reference_01", "reference_02", "reference_03"}:
    hide.extend([ceiling, *ceiling.children_recursive])
if VIEW_NAME == "isometric_02":
    hide.extend([left_wall, *left_wall.children_recursive])
old_visibility = {obj: obj.hide_render for obj in hide}
old_path = SCENE.render.filepath
try:
    for obj in hide:
        obj.hide_render = True
    SCENE.camera = camera
    SCENE.render.filepath = str(target)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    if not target.is_file() or target.stat().st_size == 0:
        raise RuntimeError("Missing rendered preview")
    print({"view": VIEW_NAME, "path": str(target), "bytes": target.stat().st_size})
finally:
    for obj, original in old_visibility.items():
        obj.hide_render = original
    SCENE.camera = reference
    SCENE.render.filepath = old_path
    bpy.context.view_layer.update()
