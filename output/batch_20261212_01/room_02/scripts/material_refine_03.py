"""Final room_02 material and exposure refinement; geometry remains untouched."""
from pathlib import Path

import bpy

RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
SCENE = bpy.context.window.scene
if SCENE.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch")
if (sum(o.type == "EMPTY" for o in SCENE.objects), sum(o.type == "MESH" for o in SCENE.objects)) != (15, 685):
    raise RuntimeError("Unexpected room structure")


def set_color(name, color, roughness=None):
    material = bpy.data.materials.get(name)
    if material is None or not material.use_nodes:
        raise RuntimeError(f"Missing material: {name}")
    material.diffuse_color = (*color, 1.0)
    node = material.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*color, 1.0)
    if roughness is not None:
        node.inputs["Roughness"].default_value = roughness


for name, color in {
    "R02_Ash_0": (0.62, 0.55, 0.43),
    "R02_Ash_1": (0.68, 0.60, 0.48),
    "R02_Ash_2": (0.58, 0.50, 0.39),
    "R02_Ash_3": (0.70, 0.62, 0.50),
    "R02_Ash_4": (0.64, 0.57, 0.46),
}.items():
    set_color(name, color, 0.82)

set_color("R02_Duvet_Ivory", (0.76, 0.72, 0.64), 0.96)
set_color("R02_Duvet_Grid", (0.59, 0.55, 0.48), 0.98)
set_color("R02_Sheet", (0.79, 0.76, 0.69), 0.96)
set_color("R02_Pillow", (0.78, 0.75, 0.68), 0.96)
set_color("R02_Curtain_Voile", (0.90, 0.89, 0.84), 0.98)
set_color("R02_Curtain_Fold", (0.78, 0.77, 0.70), 0.98)

SCENE.view_settings.exposure = -0.95
SCENE.view_settings.gamma = 1.0

checkpoint = RUN / "checkpoints" / "material_refine_03.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
mesh_count = sum(o.type == "MESH" for o in SCENE.objects)
materialed = sum(o.type == "MESH" and len(o.data.materials) > 0 for o in SCENE.objects)
print({"checkpoint": str(checkpoint), "mesh_count": mesh_count, "materialed": materialed,
       "exposure": SCENE.view_settings.exposure})
