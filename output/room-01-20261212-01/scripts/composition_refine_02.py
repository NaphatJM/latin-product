"""Second visual refinement: bed prominence and softened blind shadows."""
from pathlib import Path

import bpy
from mathutils import Vector

RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
scene = bpy.context.window.scene
if scene.name != "Room01_Run":
    raise RuntimeError("Expected Room01_Run")

camera = bpy.data.objects["Run01_Reference_Camera"]
camera.location = (0.47, -0.06, 1.53)
camera.rotation_euler = (Vector((2.73, 3.00, 1.33)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 23.5
scene.camera = camera

bpy.data.objects["Run01_Back_Window_Key"].data.energy = 105
bpy.data.objects["Run01_Right_Window_Fill"].data.energy = 105
bpy.data.objects["Run01_Ceiling_Softbox"].data.energy = 80
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.32
scene.view_settings.exposure = -0.25

preview = RUN / "previews" / "composed_03.png"
checkpoint = RUN / "checkpoints" / "composition_refine_02.blend"
if preview.exists() or checkpoint.exists():
    raise FileExistsError("Second refinement outputs already exist")
scene.render.filepath = str(preview)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
bpy.ops.render.render(write_still=True)
if not preview.is_file() or preview.stat().st_size == 0:
    raise RuntimeError("Third preview missing")
print({"preview": str(preview), "checkpoint": str(checkpoint),
       "camera_location": tuple(camera.location), "lens_mm": camera.data.lens})
