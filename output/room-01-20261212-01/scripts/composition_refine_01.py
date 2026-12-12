"""Refine camera framing and lighting after inspecting composed_01.png."""
from pathlib import Path

import bpy
from mathutils import Vector


RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
scene = bpy.context.window.scene
if scene.name != "Room01_Run":
    raise RuntimeError("Expected Room01_Run")

camera = bpy.data.objects["Run01_Reference_Camera"]
camera.location = (0.66, -0.10, 1.55)
camera.rotation_euler = (Vector((2.60, 3.06, 1.35)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 20.5
scene.camera = camera

for name, energy in (
    ("Run01_Back_Window_Key", 175),
    ("Run01_Right_Window_Fill", 170),
    ("Run01_Ceiling_Softbox", 75),
):
    bpy.data.objects[name].data.energy = energy
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.23

preview = RUN / "previews" / "composed_02.png"
checkpoint = RUN / "checkpoints" / "composition_refine_01.blend"
if preview.exists() or checkpoint.exists():
    raise FileExistsError("Refined outputs already exist")
scene.render.filepath = str(preview)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
bpy.ops.render.render(write_still=True)
if not preview.is_file() or preview.stat().st_size == 0:
    raise RuntimeError("Refined preview missing")
print({"preview": str(preview), "checkpoint": str(checkpoint),
       "camera_location": tuple(camera.location), "lens_mm": camera.data.lens})
