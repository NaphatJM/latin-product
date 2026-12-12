"""Tune room_02 solid PBR materials from the supplied photograph.

Only material datablocks prefixed R02_ are edited. No external textures are used.
The image is uncalibrated, so colors are visual estimates under unknown light.
"""

from pathlib import Path

import bpy


RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
scene = bpy.context.scene
if scene.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch")
roots = [obj for obj in scene.objects if "asset_id" in obj]
meshes = [obj for obj in scene.objects if obj.type == "MESH"]
if (len(roots), len(meshes)) != (15, 701):
    raise RuntimeError("Room geometry changed before material pass")
if any(not obj.data.materials for obj in meshes):
    raise RuntimeError("Unmaterialed mesh before material pass")

checkpoint = RUN / "checkpoints" / "materials.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)


def tune(name, color, roughness, metallic=0.0, alpha=1.0, emission=0.0):
    mat = bpy.data.materials[name]
    if not mat.name.startswith("R02_") or not mat.use_nodes:
        raise RuntimeError("Unexpected material ownership: " + name)
    bsdf = next((node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        raise RuntimeError("Missing Principled BSDF: " + name)
    mat.diffuse_color = (*color, alpha)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    else:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if alpha < 1.0:
        mat.surface_render_method = "DITHERED"


palette = {
    "R02_Warm_White": ((0.86, 0.85, 0.82), 0.87),
    "R02_Back_White": ((0.82, 0.83, 0.81), 0.88),
    "R02_Ceiling": ((0.89, 0.89, 0.87), 0.91),
    "R02_Skirting": ((0.70, 0.67, 0.60), 0.76),
    "R02_Window_Frame": ((0.91, 0.92, 0.91), 0.48),
    "R02_Window_Light": ((0.93, 0.96, 0.96), 0.34),
    "R02_Ash_0": ((0.72, 0.68, 0.60), 0.71),
    "R02_Ash_1": ((0.76, 0.72, 0.65), 0.71),
    "R02_Ash_2": ((0.69, 0.65, 0.57), 0.71),
    "R02_Ash_3": ((0.78, 0.74, 0.66), 0.71),
    "R02_Ash_4": ((0.73, 0.70, 0.63), 0.71),
    "R02_Bed_Blonde_Wood": ((0.72, 0.58, 0.42), 0.72),
    "R02_Duvet_Ivory": ((0.86, 0.85, 0.81), 0.95),
    "R02_Duvet_Grid": ((0.77, 0.76, 0.72), 0.95),
    "R02_Sheet": ((0.88, 0.87, 0.83), 0.94),
    "R02_Pillow": ((0.85, 0.84, 0.79), 0.92),
    "R02_Desk_White": ((0.91, 0.91, 0.89), 0.52),
    "R02_Chair_Ivory": ((0.83, 0.81, 0.76), 0.92),
    "R02_Chair_Legs": ((0.71, 0.58, 0.43), 0.70),
    "R02_Laptop_Silver": ((0.65, 0.67, 0.67), 0.34),
    "R02_Laptop_Screen": ((0.08, 0.10, 0.11), 0.24),
    "R02_Frame_Black": ((0.065, 0.063, 0.060), 0.51),
    "R02_Art_Paper": ((0.87, 0.85, 0.79), 0.97),
    "R02_Art_Abstract": ((0.43, 0.39, 0.34), 0.92),
    "R02_Woven_Basket": ((0.58, 0.43, 0.27), 0.96),
    "R02_Woven_Highlight": ((0.69, 0.53, 0.34), 0.95),
    "R02_Soil": ((0.13, 0.11, 0.08), 1.0),
    "R02_Leaf_0": ((0.045, 0.17, 0.065), 0.34),
    "R02_Leaf_1": ((0.075, 0.23, 0.085), 0.35),
    "R02_Leaf_2": ((0.105, 0.27, 0.105), 0.36),
    "R02_Leaf_3": ((0.065, 0.20, 0.09), 0.35),
}
for name, (color, roughness) in palette.items():
    tune(name, color, roughness,
         metallic=0.48 if name == "R02_Laptop_Silver" else 0.0,
         emission=0.42 if name == "R02_Window_Light" else 0.0)
tune("R02_Curtain_Voile", (0.94, 0.94, 0.91), 0.96, alpha=0.56)
tune("R02_Curtain_Fold", (0.86, 0.87, 0.84), 0.95, alpha=0.68)

if (sum("asset_id" in obj for obj in scene.objects),
    sum(obj.type == "MESH" for obj in scene.objects)) != (15, 701):
    raise RuntimeError("Material pass changed scene structure")
if any(not obj.data.materials for obj in scene.objects if obj.type == "MESH"):
    raise RuntimeError("Material pass left an unmaterialed mesh")
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"materials_tuned": len(palette) + 2, "roots": 15,
       "meshes": 701, "checkpoint": str(checkpoint),
       "external_textures": 0})
