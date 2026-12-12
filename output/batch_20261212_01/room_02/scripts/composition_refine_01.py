"""Reduce ceiling crop and high-key washout after first room_02 render."""

from pathlib import Path

import bpy
from mathutils import Vector


RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
scene = bpy.context.scene
if scene.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch")
camera = bpy.data.objects["Room02_Reference_Camera"]
camera.location = (1.10, -0.48, 1.49)
camera.rotation_euler = (Vector((1.34, 2.25, 0.96)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 24.5
scene.camera = camera
bpy.data.objects["Room02_Window_Daylight"].data.energy = 115
bpy.data.objects["Room02_Front_Soft_Fill"].data.energy = 75
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.42
scene.view_settings.exposure = -0.45
scene.render.filepath = str(RUN / "previews" / "reference_02.png")
bpy.context.view_layer.update()
checkpoint = RUN / "checkpoints" / "composition_refine_01.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"camera": camera.name, "lens_mm": camera.data.lens, "checkpoint": str(checkpoint)})
