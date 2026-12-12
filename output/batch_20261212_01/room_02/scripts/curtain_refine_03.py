"""Final targeted room_02 curtain refinement in the existing isolated scene.

Only meshes parented to curtain_back are changed. The root identity, rod,
window, room shell and all furniture remain untouched.
"""
import math
from pathlib import Path

import bpy


RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
scene = bpy.context.scene
if scene.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch")
checkpoint = RUN / "checkpoints" / "curtain_refine_03.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
if not (RUN / "checkpoints" / "pre_refinement_03.blend").is_file():
    raise RuntimeError("Missing pre-refinement checkpoint")

roots = [obj for obj in scene.objects if "asset_id" in obj]
if len(roots) != 15:
    raise RuntimeError("Expected 15 editable roots before curtain refinement")
root = next(obj for obj in roots if obj["asset_id"] == "curtain_back")
identity = (root["object_id"], root["asset_id"], root["category"], root["editable"])
before_meshes = sum(obj.type == "MESH" for obj in scene.objects)
owned_names = {obj.name for obj in root.children_recursive}
if "Voile_Panel_1" not in owned_names or "Voile_Panel_2" not in owned_names:
    raise RuntimeError("Curtain panels missing")

# Rigid box pleats are the source of the evenly ribbed appearance.
for obj in list(root.children):
    if obj.name.startswith("Panel_") and "_Pleat_" in obj.name:
        bpy.data.objects.remove(obj, do_unlink=True)

voile = bpy.data.materials["R02_Curtain_Voile"]
hem_mat = bpy.data.materials["R02_Curtain_Fold"]
collection = next(c for c in root.users_collection if c.name == "Room02_RoomShell")


def curtain_surface(panel, u, v):
    """Local (x, y, z) on a continuous, gently folded fabric panel."""
    start, end = (-1.14, -0.02) if panel == 1 else (0.02, 1.14)
    x = start + (end - start) * u
    # Aperiodic fold spacing avoids the previous mechanical vertical ribs.
    phase = 2 * math.pi * (4.25*u + 0.15*u*u) + panel*0.37
    amplitude = 0.017 + 0.017*(1-v)
    y = amplitude*math.sin(phase + 0.11*math.sin(v*math.pi))
    y += 0.006*math.sin(2*math.pi*(1.35*u + 0.12*v))
    # The top remains attached; the lower hem hangs with broad soft variation.
    hem = -0.025*math.sin(math.pi*u)**2 + 0.014*math.sin(2*math.pi*(1.7*u+0.13*panel))
    hem += -0.009*math.sin(2*math.pi*(0.8*u+panel*0.11))
    z = -0.64 + 1.28*v + (1-v)**2 * hem
    return x, y, z


def new_mesh(name, vertices, faces, material):
    mesh = bpy.data.meshes.new(name + "_SoftDrapeMesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    return mesh


for panel in (1, 2):
    obj = bpy.data.objects[f"Voile_Panel_{panel}"]
    if obj.parent != root:
        raise RuntimeError("Curtain panel ownership changed")
    nx, nz = 56, 28
    verts = [curtain_surface(panel, ix/nx, iz/nz)
             for iz in range(nz+1) for ix in range(nx+1)]
    faces = []
    for iz in range(nz):
        for ix in range(nx):
            a = iz*(nx+1)+ix
            faces.append((a,a+1,a+nx+2,a+nx+1))
    old = obj.data
    obj.data = new_mesh(obj.name, verts, faces, voile)
    if old.users == 0:
        bpy.data.meshes.remove(old)

    # Thin fabric hems follow the same surface instead of forming a zigzag.
    band_verts = []
    for iz in (0.0, 0.026):
        for ix in range(nx+1):
            x,y,z = curtain_surface(panel, ix/nx, iz)
            band_verts.append((x,y-0.002,z))
    band_faces = [(i,i+1,nx+i+2,nx+i+1) for i in range(nx)]
    mesh = new_mesh(f"Voile_Hem_{panel}",band_verts,band_faces,hem_mat)
    hem_obj = bpy.data.objects.new(f"Voile_Hem_{panel}",mesh)
    collection.objects.link(hem_obj)
    hem_obj.parent = root

bpy.context.view_layer.update()
after_roots = [obj for obj in scene.objects if "asset_id" in obj]
after_meshes = sum(obj.type == "MESH" for obj in scene.objects)
if len(after_roots) != 15 or (root["object_id"], root["asset_id"],
                             root["category"],root["editable"]) != identity:
    raise RuntimeError("Root identity or count changed")
for obj in scene.objects:
    if obj.type == "MESH":
        ancestor = obj.parent
        while ancestor is not None and ancestor not in after_roots:
            ancestor = ancestor.parent
        if ancestor is None:
            raise RuntimeError(f"Orphan mesh: {obj.name}")

bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"root":root.name,"identity":identity,"meshes_before":before_meshes,
       "meshes_after":after_meshes,"delta":after_meshes-before_meshes,
       "curtain_children":len(root.children),"checkpoint":str(checkpoint)})
