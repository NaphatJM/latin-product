"""Owner-approved extra visual refinement: framing and right-blind fill.

The former right window fill caused a triangular illumination artifact on the
flat blind. This pass moves that contribution into a broad interior bounce.
Diagnostic top/isometric cutaways temporarily hide occluding room geometry;
the hiding is restored before the final checkpoint.
"""
from pathlib import Path

import bpy
from mathutils import Vector


RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
SCENE = bpy.context.window.scene
if SCENE.name != "Room01_Run":
    raise RuntimeError("Expected isolated Room01_Run scene")
ASSET_COUNTS = (sum(o.type == "EMPTY" for o in SCENE.objects),
                sum(o.type == "MESH" for o in SCENE.objects))
if ASSET_COUNTS != (11, 200):
    raise RuntimeError(f"Unexpected asset structure: {ASSET_COUNTS}")

PREVIEWS = {
    "reference": RUN / "previews" / "reference_refine_04.png",
    "isometric": RUN / "previews" / "isometric_refine_04.png",
    "top_cutaway": RUN / "previews" / "top_cutaway_refine_04.png",
    "right_shade": RUN / "previews" / "closeup_shade_right_04.png",
    "left_wall": RUN / "previews" / "closeup_left_wall_04.png",
}
CHECKPOINT = RUN / "checkpoints" / "composition_refine_04.blend"
if CHECKPOINT.exists() or any(p.exists() for p in PREVIEWS.values()):
    raise FileExistsError("Refusing to overwrite refinement outputs")

def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def camera(name, location, target, lens):
    obj = bpy.data.objects.get(name)
    if obj is None:
        data = bpy.data.cameras.new(name + "_Data")
        obj = bpy.data.objects.new(name, data)
        bpy.data.collections["Room01_Camera_Lights"].objects.link(obj)
    obj.location = location
    obj.data.lens = lens
    obj.data.clip_start = 0.04
    obj.data.clip_end = 100
    aim(obj, target)
    return obj


reference = bpy.data.objects["Run01_Reference_Camera"]
reference.location = (0.78, -0.62, 1.56)
aim(reference, (2.15, 3.16, 1.34))
reference.data.lens = 21.0

# Retire the problematic grazing fill and use a broad front-side bounce.
old_fill = bpy.data.objects["Run01_Right_Window_Fill"]
old_fill.data.energy = 0.0
bounce = bpy.data.objects.get("Run01_Right_Interior_Bounce")
if bounce is None:
    data = bpy.data.lights.new("Run01_Right_Interior_Bounce_Data", "AREA")
    bounce = bpy.data.objects.new("Run01_Right_Interior_Bounce", data)
    bpy.data.collections["Room01_Camera_Lights"].objects.link(bounce)
bounce.location = (2.35, 1.20, 2.15)
bounce.data.shape = "RECTANGLE"
bounce.data.size = 3.8
bounce.data.size_y = 2.8
bounce.data.energy = 48.0
bounce.data.use_shadow = False
aim(bounce, (4.10, 3.12, 2.10))

iso = camera("Run01_Iso_Cutaway_Camera", (-2.8, -3.5, 5.7),
             (2.15, 2.65, 0.9), 30.0)
top = camera("Run01_Top_Camera", (2.1, 2.4, 8.4),
             (2.1, 2.4, 0.0), 35.0)
right_close = camera("Run01_Right_Shade_Closeup", (2.4, 1.7, 1.9),
                     (4.10, 3.12, 1.98), 44.0)
left_close = camera("Run01_Left_Wall_Closeup", (1.65, 1.45, 1.45),
                    (0.0, 2.05, 1.45), 40.0)

ceiling = bpy.data.objects["room_ceiling"]
left_wall = bpy.data.objects["room_left_wall"]
cutaway_ceiling = [ceiling, *ceiling.children_recursive]
cutaway_left = [left_wall, *left_wall.children_recursive]
saved_visibility = {obj: obj.hide_render for obj in (*cutaway_ceiling, *cutaway_left)}

SCENE.render.resolution_x = 900
SCENE.render.resolution_y = 600
SCENE.render.resolution_percentage = 100
SCENE.render.image_settings.file_format = "PNG"

def render(path, active_camera, hidden=()):
    for obj in saved_visibility:
        obj.hide_render = saved_visibility[obj]
    for obj in hidden:
        obj.hide_render = True
    SCENE.camera = active_camera
    SCENE.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"Preview missing: {path}")


try:
    render(PREVIEWS["reference"], reference)
    render(PREVIEWS["isometric"], iso, (*cutaway_ceiling, *cutaway_left))
    render(PREVIEWS["top_cutaway"], top, cutaway_ceiling)
    render(PREVIEWS["right_shade"], right_close)
    render(PREVIEWS["left_wall"], left_close)
finally:
    for obj, visibility in saved_visibility.items():
        obj.hide_render = visibility
    SCENE.camera = reference
    SCENE.render.filepath = str(PREVIEWS["reference"])
    bpy.context.view_layer.update()

if (sum(o.type == "EMPTY" for o in SCENE.objects),
    sum(o.type == "MESH" for o in SCENE.objects)) != ASSET_COUNTS:
    raise RuntimeError("Asset geometry changed during composition")
bpy.ops.wm.save_as_mainfile(filepath=str(CHECKPOINT), copy=True)
print({"previews": [str(p) for p in PREVIEWS.values()],
       "checkpoint": str(CHECKPOINT), "asset_counts": ASSET_COUNTS,
       "final_camera": reference.name, "old_right_fill_energy": old_fill.data.energy,
       "new_right_bounce_energy": bounce.data.energy})
