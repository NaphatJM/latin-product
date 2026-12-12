"""Apply approved camera and lighting pass, then checkpoint before rendering."""
from pathlib import Path

import bpy
from mathutils import Vector


RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
SCENE = bpy.context.window.scene
if SCENE.name != "Room01_Run":
    raise RuntimeError("Expected Room01_Run")
counts = (sum(o.type == "EMPTY" for o in SCENE.objects),
          sum(o.type == "MESH" for o in SCENE.objects))
if counts != (11, 200):
    raise RuntimeError(f"Unexpected asset counts: {counts}")
checkpoint = RUN / "checkpoints" / "composition_refine_04.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)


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


reference = camera("Run01_Reference_Camera", (0.78, -0.62, 1.56),
                   (2.15, 3.16, 1.34), 21.0)
camera("Run01_Iso_Cutaway_Camera", (-2.8, -3.5, 5.7),
       (2.15, 2.65, 0.9), 30.0)
camera("Run01_Top_Camera", (2.1, 2.4, 8.4),
       (2.1, 2.4, 0.0), 35.0)
camera("Run01_Right_Shade_Closeup", (2.4, 1.7, 1.9),
       (4.10, 3.12, 1.98), 44.0)
camera("Run01_Left_Wall_Closeup", (1.65, 1.45, 1.45),
       (0.0, 2.05, 1.45), 40.0)

# A front-side fill avoids grazing the shade through the window opening.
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

SCENE.camera = reference
SCENE.render.resolution_x = 900
SCENE.render.resolution_y = 600
SCENE.render.resolution_percentage = 100
SCENE.render.image_settings.file_format = "PNG"
SCENE.render.filepath = str(RUN / "previews" / "reference_refine_04.png")
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"checkpoint": str(checkpoint), "camera": reference.name,
       "old_fill_energy": old_fill.data.energy,
       "bounce_energy": bounce.data.energy, "asset_counts": counts})
