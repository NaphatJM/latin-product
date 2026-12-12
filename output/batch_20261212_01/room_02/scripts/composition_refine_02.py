"""Frame the rear sheers higher in room_02 without hiding geometry."""

from pathlib import Path

import bpy
from mathutils import Vector


RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
scene = bpy.context.scene
if scene.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch")
camera = bpy.data.objects["Room02_Reference_Camera"]
camera.location = (1.10, -0.48, 1.49)
camera.rotation_euler = (Vector((1.34, 2.25, 0.58)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 25.5
scene.camera = camera
scene.view_settings.exposure = -0.65
scene.render.filepath = str(RUN / "previews" / "reference_03.png")
bpy.context.view_layer.update()
checkpoint = RUN / "checkpoints" / "composition_refine_02.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"camera": camera.name, "lens_mm": camera.data.lens, "checkpoint": str(checkpoint)})
