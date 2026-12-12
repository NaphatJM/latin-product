"""Final visual material refinement against room_01.jpg (round 3).

Changes only existing Principled BSDF values. No geometry, transforms,
lighting objects, images, or external textures are changed.
"""
from pathlib import Path

import bpy

RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
scene = bpy.context.window.scene
if scene.name != "Room01_Run":
    raise RuntimeError("Expected Room01_Run")
before = (sum(o.type == "EMPTY" for o in scene.objects),
          sum(o.type == "MESH" for o in scene.objects))
if before != (11, 200):
    raise RuntimeError(f"Unexpected scene structure: {before}")

COLORS = {
    # The render's pale peach floor is substantially darker in the reference.
    "Floor_Walnut_0": (0.080, 0.033, 0.014),
    "Floor_Walnut_1": (0.107, 0.046, 0.021),
    "Floor_Walnut_2": (0.065, 0.026, 0.011),
    "Floor_Walnut_3": (0.125, 0.055, 0.026),
    "Floor_Walnut_4": (0.091, 0.038, 0.017),
    # The blinds are warm cream, with a deeper folded lower edge.
    "Roman_Shade_Cream": (0.69, 0.61, 0.43),
    "Roman_Shade_Fold": (0.48, 0.40, 0.26),
    "Bed_Brown_Piping": (0.105, 0.061, 0.034),
}

for name, color in COLORS.items():
    mat = bpy.data.materials.get(name)
    if mat is None:
        raise RuntimeError(f"Missing expected material {name}")
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        raise RuntimeError(f"Missing Principled shader {name}")
    mat.diffuse_color = (*color, 1.0)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    if name.startswith("Floor_Walnut_"):
        bsdf.inputs["Roughness"].default_value = 0.53

lamp = bpy.data.materials.get("Downlight_Face")
if lamp is None:
    raise RuntimeError("Missing downlight material")
shader = next(n for n in lamp.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
shader.inputs["Emission Color"].default_value = (1.0, 0.96, 0.84, 1.0)
shader.inputs["Emission Strength"].default_value = 1.25

after = (sum(o.type == "EMPTY" for o in scene.objects),
         sum(o.type == "MESH" for o in scene.objects))
if after != before:
    raise RuntimeError("Scene geometry changed unexpectedly")
checkpoint = RUN / "checkpoints" / "materials_refine_03.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"scene": scene.name, "material_colors_updated": len(COLORS),
       "downlight_emission_updated": True, "roots": after[0],
       "meshes": after[1], "checkpoint": str(checkpoint)})
