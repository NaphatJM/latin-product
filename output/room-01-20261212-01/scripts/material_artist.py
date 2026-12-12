"""Tune reference-matched, glTF-compatible PBR materials in Room01_Run.

Only Principled BSDF material parameters are changed. The photograph is the
sole color source; values are approximate because exposure/white balance are
unknown. No external images or procedural shaders are used.
"""
from pathlib import Path

import bpy

RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
scene = bpy.context.window.scene
if scene.name != "Room01_Run":
    raise RuntimeError("Expected dedicated Room01_Run scene")

# Colors are scene-linear approximations chosen against the supplied photo.
# Each floor tone remains a distinct material, yielding plank variation in GLB.
PALETTE = {
    "Room_Warm_White": ((0.78, 0.77, 0.76), 0.90, 0.0),
    "Room_Stripe_Mauve": ((0.69, 0.64, 0.67), 0.92, 0.0),
    "Floor_Walnut_0": ((0.235, 0.116, 0.061), 0.48, 0.0),
    "Floor_Walnut_1": ((0.274, 0.137, 0.073), 0.47, 0.0),
    "Floor_Walnut_2": ((0.202, 0.095, 0.048), 0.51, 0.0),
    "Floor_Walnut_3": ((0.295, 0.153, 0.085), 0.46, 0.0),
    "Floor_Walnut_4": ((0.255, 0.126, 0.068), 0.49, 0.0),
    "Room_Skirting_Walnut": ((0.19, 0.087, 0.044), 0.53, 0.0),
    "Ceiling_White": ((0.86, 0.85, 0.83), 0.93, 0.0),
    "Window_White_Frame": ((0.88, 0.89, 0.88), 0.42, 0.0),
    "Window_Pale_Glass": ((0.78, 0.86, 0.87), 0.19, 0.0),
    "Roman_Shade_Cream": ((0.82, 0.79, 0.68), 0.96, 0.0),
    "Roman_Shade_Fold": ((0.71, 0.67, 0.55), 0.97, 0.0),
    "Downlight_Face": ((0.98, 0.97, 0.92), 0.31, 0.0),
    "Bed_Warm_White_Linen": ((0.89, 0.88, 0.85), 0.96, 0.0),
    "Bed_Shaded_Fold_Linen": ((0.77, 0.76, 0.73), 0.97, 0.0),
    "Bed_Pillow_Ivory": ((0.94, 0.93, 0.91), 0.93, 0.0),
    "Bed_Hidden_Warm_Upholstery": ((0.69, 0.66, 0.61), 0.89, 0.0),
    "Bed_Brown_Piping": ((0.16, 0.105, 0.068), 0.75, 0.0),
}

scene_materials = {slot.material.name for obj in scene.objects if obj.type == "MESH"
                   for slot in obj.material_slots if slot.material}
missing = set(PALETTE) - scene_materials
if missing:
    raise RuntimeError(f"Expected scene materials missing: {sorted(missing)}")

for name, (color, roughness, metallic) in PALETTE.items():
    material = bpy.data.materials[name]
    material.use_nodes = True
    bsdf = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        raise RuntimeError(f"Principled BSDF missing: {name}")
    material.diffuse_color = (*color, 1.0)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

# The windows appear mostly overexposed. A subtle glTF-supported emission helps
# retain that appearance without copying or inventing an exterior photograph.
glass = bpy.data.materials["Window_Pale_Glass"]
glass_bsdf = next(n for n in glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
glass_bsdf.inputs["Emission Color"].default_value = (0.45, 0.54, 0.55, 1.0)
glass_bsdf.inputs["Emission Strength"].default_value = 0.18

checkpoint = RUN / "checkpoints" / "materials.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"scene": scene.name, "materials_tuned": len(PALETTE),
       "checkpoint": str(checkpoint), "textures": "none; source photo only"})
