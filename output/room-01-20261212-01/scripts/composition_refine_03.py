"""Final composition refinement from visual QA: wall context and soft blinds."""
from pathlib import Path

import bpy
from mathutils import Vector


RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
scene = bpy.context.window.scene
if scene.name != "Room01_Run":
    raise RuntimeError("Expected Room01_Run")
expected = 11, 200
actual = (sum(o.type == "EMPTY" for o in scene.objects),
          sum(o.type == "MESH" for o in scene.objects))
if actual != expected:
    raise RuntimeError(f"Unexpected asset counts: {actual}")

camera = bpy.data.objects["Run01_Reference_Camera"]
camera.location = (0.78, -0.62, 1.56)
camera.rotation_euler = (
    Vector((2.66, 3.16, 1.34)) - camera.location
).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 23.8
scene.camera = camera

# The preceding previews showed a sharp triangular shadow on the right blind.
# Keep window-shaped soft illumination but disable their cast shadows.
for name, energy in (
    ("Run01_Back_Window_Key", 125),
    ("Run01_Right_Window_Fill", 125),
):
    light = bpy.data.objects[name].data
    light.energy = energy
    light.use_shadow = False
    light.size = 2.2
    light.size_y = 1.6
bpy.data.objects["Run01_Ceiling_Softbox"].data.energy = 80
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.30
scene.view_settings.exposure = -0.25

preview = RUN / "previews" / "composed_04.png"
checkpoint = RUN / "checkpoints" / "composition_refine_03.blend"
if preview.exists() or checkpoint.exists():
    raise FileExistsError("Final composition outputs already exist")
scene.render.resolution_x = 900
scene.render.resolution_y = 600
scene.render.resolution_percentage = 100
scene.render.filepath = str(preview)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
bpy.ops.render.render(write_still=True)
if not preview.is_file() or preview.stat().st_size == 0:
    raise RuntimeError("Final composition preview missing")
print({"preview": str(preview), "checkpoint": str(checkpoint),
       "camera": tuple(camera.location), "lens_mm": camera.data.lens,
       "asset_counts": actual})
