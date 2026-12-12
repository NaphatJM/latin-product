"""Render one approved view. Caller sets VIEW_NAME before executing this file."""
from pathlib import Path

import bpy


RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
SCENE = bpy.context.window.scene
if SCENE.name != "Room01_Run":
    raise RuntimeError("Expected Room01_Run")
VIEWS = {
    "reference": ("Run01_Reference_Camera", "reference_refine_04.png", ()),
    "isometric": ("Run01_Iso_Cutaway_Camera", "isometric_refine_04.png", ("room_ceiling", "room_left_wall")),
    "top_cutaway": ("Run01_Top_Camera", "top_cutaway_refine_04.png", ("room_ceiling",)),
    "right_shade": ("Run01_Right_Shade_Closeup", "closeup_shade_right_04.png", ()),
    "left_wall": ("Run01_Left_Wall_Closeup", "closeup_left_wall_04.png", ()),
}
if VIEW_NAME not in VIEWS:
    raise ValueError(f"Unknown view: {VIEW_NAME}")
camera_name, filename, cutaway_roots = VIEWS[VIEW_NAME]
preview = RUN / "previews" / filename
if preview.exists():
    raise FileExistsError(preview)

old_camera = SCENE.camera
old_path = SCENE.render.filepath
hidden = []
for asset_name in cutaway_roots:
    root = bpy.data.objects[asset_name]
    hidden.extend((root, *root.children_recursive))
prior = {obj: obj.hide_render for obj in hidden}
try:
    for obj in hidden:
        obj.hide_render = True
    SCENE.camera = bpy.data.objects[camera_name]
    SCENE.render.filepath = str(preview)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
finally:
    for obj, state in prior.items():
        obj.hide_render = state
    SCENE.camera = old_camera
    SCENE.render.filepath = old_path
    bpy.context.view_layer.update()
if not preview.is_file() or preview.stat().st_size == 0:
    raise RuntimeError(f"Preview missing: {preview}")
print({"view": VIEW_NAME, "preview": str(preview), "bytes": preview.stat().st_size,
       "cutaway_roots": cutaway_roots, "camera_restored": SCENE.camera.name})
