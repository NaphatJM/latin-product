"""Build the observed architecture of room_02 in an isolated Blender scene.

Coordinates: x left-to-right, y camera-to-rear-window, z up. Relative only.
Execute through Blender MCP, never against the existing room_01 scene.
"""
import json
import math
from pathlib import Path

import bpy


RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
BLUEPRINT = json.loads((RUN / "blueprint.json").read_text(encoding="utf-8"))
SPECS = {item["asset_id"]: item for item in BLUEPRINT["objects"]}
OWNED = (
    "room_floor", "room_left_wall", "room_back_wall", "room_right_wall",
    "room_ceiling", "window_back", "curtain_back",
)

scene = bpy.data.scenes.get("Room02_Batch")
if scene is None:
    scene = bpy.data.scenes.new("Room02_Batch")
bpy.context.window.scene = scene
shell = bpy.data.collections.get("Room02_RoomShell")
if shell is None:
    shell = bpy.data.collections.new("Room02_RoomShell")
if shell.name not in scene.collection.children:
    scene.collection.children.link(shell)

# Idempotence is scoped strictly to these seven architectural roots.
for obj in list(shell.objects):
    if obj.get("asset_id") in OWNED:
        for child in list(obj.children_recursive):
            bpy.data.objects.remove(child, do_unlink=True)
        bpy.data.objects.remove(obj, do_unlink=True)


def pbr(name, rgb, roughness=0.78, alpha=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, alpha)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Alpha"].default_value = alpha
    return mat


wall_mat = pbr("R02_Warm_White", (0.82, 0.805, 0.77))
rear_mat = pbr("R02_Back_White", (0.78, 0.79, 0.77))
ceiling_mat = pbr("R02_Ceiling", (0.87, 0.87, 0.84))
trim_mat = pbr("R02_Skirting", (0.72, 0.70, 0.64))
frame_mat = pbr("R02_Window_Frame", (0.90, 0.91, 0.90), 0.38)
glass_mat = pbr("R02_Window_Light", (0.78, 0.84, 0.83), 0.19)
voile_mat = pbr("R02_Curtain_Voile", (0.91, 0.91, 0.86), 0.91, 0.77)
voile_fold_mat = pbr("R02_Curtain_Fold", (0.81, 0.82, 0.78), 0.91, 0.84)
wood = [
    pbr(f"R02_Ash_{i}", color, 0.69)
    for i, color in enumerate(((0.65, 0.60, 0.52), (0.69, 0.64, 0.55),
                               (0.63, 0.59, 0.51), (0.72, 0.67, 0.59),
                               (0.66, 0.63, 0.56)))
]


def root(asset_id):
    item = SPECS[asset_id]
    obj = bpy.data.objects.new(asset_id, None)
    shell.objects.link(obj)
    obj.empty_display_type = "CUBE"
    obj.empty_display_size = 0.08
    obj.location = item["position"]
    obj.rotation_euler.z = item["rotation_z_rad"]
    obj["object_id"] = item["object_id"]
    obj["asset_id"] = asset_id
    obj["category"] = item["category"]
    obj["editable"] = True
    obj["source_visibility"] = item["visibility"]
    return obj


def mesh_part(owner, name, verts, faces, mat, bevel=0.0):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    shell.objects.link(obj)
    obj.parent = owner
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Soft_Edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("Weighted_Normals", "WEIGHTED_NORMAL")
    return obj


def box(owner, name, center, size, mat, bevel=0.0):
    x, y, z = center
    a, b, c = (v / 2 for v in size)
    verts = [(x-a,y-b,z-c),(x+a,y-b,z-c),(x+a,y+b,z-c),(x-a,y+b,z-c),
             (x-a,y-b,z+c),(x+a,y-b,z+c),(x+a,y+b,z+c),(x-a,y+b,z+c)]
    faces = [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
    return mesh_part(owner, name, verts, faces, mat, bevel)


floor = root("room_floor")
box(floor, "Floor_Substrate", (0,0,-0.036), (2.55,3.80,0.072), wood[0])
# Small diagonally jointed panels approximate the pale herringbone boards in
# the photograph without relying on nonportable procedural shader textures.
nx, ny = 13, 20
dx, dy = 2.55 / nx, 3.80 / ny
for ix in range(nx):
    for iy in range(ny):
        x0, y0 = -1.275 + ix*dx, -1.90 + iy*dy
        x1, y1 = x0+dx, y0+dy
        middle_x, middle_y = (x0+x1)/2, (y0+y1)/2
        if (ix+iy) % 2:
            polygons = [((x0,y0),(x1,y0),(x0,y1)),
                        ((x1,y0),(x1,y1),(x0,y1))]
        else:
            polygons = [((x0,y0),(x1,y0),(x1,y1)),
                        ((x0,y0),(x1,y1),(x0,y1))]
        for side, points in enumerate(polygons):
            verts = [(x,y,0.004) for x,y in points]
            mesh_part(floor, f"Ash_Chevron_{ix:02d}_{iy:02d}_{side}",
                      verts, [(0,1,2)], wood[(ix*3+iy+side)%len(wood)])

left = root("room_left_wall")
box(left, "Left_Wall", (0,0,0), (0.08,3.80,2.50), wall_mat)
box(left, "Left_Skirting", (0.07,0,-1.19), (0.035,3.80,0.13), trim_mat, 0.005)

right = root("room_right_wall")
box(right, "Right_Wall", (0,0,0), (0.08,3.80,2.50), wall_mat)
box(right, "Right_Skirting", (-0.07,0,-1.19), (0.035,3.80,0.13), trim_mat, 0.005)

back = root("room_back_wall")
# Actual wall opening x=0.185..2.365, z=0.93..2.41.
x0, x1, z0, z1 = 0.185, 2.365, 0.93, 2.41
for name,cx,cz,sx,sz in (
    ("Back_Left_Pier",x0/2,1.25,x0,2.50),
    ("Back_Right_Pier",(x1+2.55)/2,1.25,2.55-x1,2.50),
    ("Back_Parapet",(x0+x1)/2,z0/2,x1-x0,z0),
    ("Back_Lintel",(x0+x1)/2,(z1+2.50)/2,x1-x0,2.50-z1),
):
    box(back,name,(cx-1.275,0,cz-1.25),(sx,0.08,sz),rear_mat)
box(back,"Back_Skirting",(0,-0.065,-1.19),(2.55,0.035,0.13),trim_mat,0.005)

ceiling = root("room_ceiling")
box(ceiling,"Ceiling_Slab",(0,0,0.035),(2.55,3.80,0.07),ceiling_mat)

window = root("window_back")
box(window,"Window_Translucent_Glass",(0,0,0),(2.07,0.018,1.39),glass_mat)
for x in (-1.055,1.055):
    box(window,"Window_Jamb_"+str(x),(x,-0.045,0),(0.07,0.12,1.48),frame_mat,0.004)
for z in (-0.71,0.71):
    box(window,"Window_Rail_"+str(z),(0,-0.045,z),(2.18,0.12,0.07),frame_mat,0.004)
box(window,"Window_Mullion",(0,-0.07,0),(0.06,0.10,1.43),frame_mat,0.004)
box(window,"Window_Sill",(0,-0.16,-0.76),(2.28,0.25,0.055),frame_mat,0.006)

curtain = root("curtain_back")
for panel in range(2):
    start = -1.14 if panel == 0 else 0.02
    end = -0.02 if panel == 0 else 1.14
    segments = 36
    rings = 12
    verts = []
    for iz in range(rings+1):
        z = -0.64 + 1.28*iz/rings
        for ix in range(segments+1):
            u=ix/segments
            x=start+(end-start)*u
            y=0.018*math.sin(u*math.pi*9+iz*0.22)+0.012*math.sin(u*math.pi*3)
            # Uneven soft hem, while keeping each panel continuous.
            zz=z+0.009*math.sin(u*math.pi*5) * (1-iz/rings)
            verts.append((x,y,zz))
    faces=[]
    for iz in range(rings):
        for ix in range(segments):
            a=iz*(segments+1)+ix
            faces.append((a,a+1,a+1+segments+1,a+segments+1))
    cloth=mesh_part(curtain,f"Voile_Panel_{panel+1}",verts,faces,voile_mat)
    for face in cloth.data.polygons:
        face.use_smooth=True
    # Sewn subtle pleat ridges, visibly separate from the broad translucent panel.
    for stripe in range(1,9):
        u=stripe/9
        x=start+(end-start)*u
        box(curtain,f"Panel_{panel+1}_Pleat_{stripe}",(x,-0.008,0),
            (0.006,0.010,1.28),voile_fold_mat)
box(curtain,"Curtain_Rod",(0,0.02,0.65),(2.32,0.045,0.035),frame_mat,0.004)

scene["blueprint_path"] = str(RUN / "blueprint.json")
scene["coordinate_system"] = "blender_z_up_relative"
scene["front_direction"] = "negative_y"
bpy.context.view_layer.update()

checkpoint = RUN / "checkpoints" / "architecture.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"scene":scene.name,"roots":OWNED,"mesh_count":sum(o.type=="MESH" for o in scene.objects),"checkpoint":str(checkpoint)})
