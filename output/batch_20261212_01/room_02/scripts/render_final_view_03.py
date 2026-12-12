"""Render one final room_02 view per MCP call; restore visibility afterward."""
from pathlib import Path
import bpy

RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
SCENE = bpy.context.scene
if SCENE.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch")
if VIEW_NAME not in {"reference", "isometric", "top_cutaway", "curtain_closeup", "plant_closeup"}:
    raise ValueError(VIEW_NAME)
camera_name = {
    "reference": "Room02_Reference_Camera",
    "isometric": "Room02_Isometric_Camera",
    "top_cutaway": "Room02_Top_Camera",
    "curtain_closeup": "Room02_Reference_Camera",
    "plant_closeup": "Room02_Reference_Camera",
}[VIEW_NAME]
camera = bpy.data.objects[camera_name]
target = RUN / "previews" / f"final_{VIEW_NAME}_03.png"
if target.exists():
    raise FileExistsError(target)
old_camera = SCENE.camera
old_path = SCENE.render.filepath
old_res = (SCENE.render.resolution_x, SCENE.render.resolution_y)
ceiling = bpy.data.objects["room_ceiling"]
left_wall = bpy.data.objects["room_left_wall"]
hide = []
if VIEW_NAME in {"isometric", "top_cutaway"}:
    hide.extend([ceiling, *ceiling.children_recursive])
if VIEW_NAME == "isometric":
    hide.extend([left_wall, *left_wall.children_recursive])
old_visibility = {obj: obj.hide_render for obj in hide}
try:
    for obj in hide:
        obj.hide_render = True
    SCENE.camera = camera
    if VIEW_NAME == "curtain_closeup":
        camera.location = (1.18, 1.9, 1.75)
        camera.rotation_euler = (bpy.data.objects["window_back"].location - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = 55
    elif VIEW_NAME == "plant_closeup":
        camera.location = (1.65, 0.45, 1.35)
        camera.rotation_euler = (bpy.data.objects["R02_plant_foreground"].location - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = 55
    SCENE.render.resolution_x = 736
    SCENE.render.resolution_y = 736
    SCENE.render.resolution_percentage = 100
    SCENE.render.filepath = str(target)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    if not target.is_file() or target.stat().st_size == 0:
        raise RuntimeError(f"Missing {target}")
    print({"view": VIEW_NAME, "path": str(target), "bytes": target.stat().st_size})
finally:
    for obj, value in old_visibility.items():
        obj.hide_render = value
    SCENE.camera = old_camera
    SCENE.render.filepath = old_path
    SCENE.render.resolution_x, SCENE.render.resolution_y = old_res
    bpy.context.view_layer.update()
