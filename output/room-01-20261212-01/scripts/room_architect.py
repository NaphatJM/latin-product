"""Build the reference bedroom architecture in an isolated Blender scene.

Blender frame: x left-to-right, y camera-to-back, z up. Room size is relative.
Run with Blender MCP: exec(open(SCRIPT_PATH, encoding='utf-8').read()).
"""
import json
import math
from pathlib import Path

import bpy

RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
BLUEPRINT = json.loads((RUN / "blueprint.json").read_text(encoding="utf-8"))
ITEMS = {item["asset_id"]: item for item in BLUEPRINT["objects"]}
OWNED = (
    "room_floor", "room_left_wall", "room_back_wall", "room_right_wall",
    "room_ceiling", "window_back", "window_right", "shade_back",
    "shade_right", "ceiling_lights",
)

scene = bpy.data.scenes.get("Room01_Run")
if scene is None:
    scene = bpy.data.scenes.new("Room01_Run")
bpy.context.window.scene = scene
shell = bpy.data.collections.get("RoomShell")
if shell is None or shell.name not in scene.collection.children:
    shell = bpy.data.collections.new("RoomShell")
    scene.collection.children.link(shell)

# Idempotence: replace only architectural roots owned by this script.
for obj in list(shell.objects):
    if obj.get("asset_id") in OWNED:
        for child in list(obj.children_recursive):
            bpy.data.objects.remove(child, do_unlink=True)
        bpy.data.objects.remove(obj, do_unlink=True)


def material(name, color, roughness=0.75, metallic=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1.0)
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Metallic"].default_value = metallic
    return m


wall = material("Room_Warm_White", (0.81, 0.79, 0.76))
accent = material("Room_Stripe_Mauve", (0.72, 0.66, 0.69))
wood = [material(f"Floor_Walnut_{i}", c, 0.48) for i, c in enumerate((
    (0.27, 0.14, 0.08), (0.32, 0.18, 0.11), (0.24, 0.12, 0.07),
    (0.36, 0.20, 0.12), (0.30, 0.17, 0.10),
))]
trim = material("Room_Skirting_Walnut", (0.25, 0.13, 0.08), 0.52)
ceiling_white = material("Ceiling_White", (0.89, 0.88, 0.86))
frame = material("Window_White_Frame", (0.88, 0.89, 0.88), 0.35)
glass = material("Window_Pale_Glass", (0.76, 0.85, 0.88), 0.20)
shade = material("Roman_Shade_Cream", (0.82, 0.79, 0.65), 0.94)
shade_fold = material("Roman_Shade_Fold", (0.69, 0.65, 0.53), 0.95)
lamp = material("Downlight_Face", (0.96, 0.96, 0.91), 0.3)


def root(asset_id):
    spec = ITEMS[asset_id]
    o = bpy.data.objects.new(asset_id, None)
    shell.objects.link(o)
    o.empty_display_type = "PLAIN_AXES"
    o.empty_display_size = 0.13
    o.location = spec["position"]
    o.rotation_euler[2] = spec["rotation_z_rad"]
    o["object_id"] = spec["object_id"]
    o["asset_id"] = asset_id
    o["category"] = spec["category"]
    o["editable"] = True
    return o


def box(parent, name, loc, size, mat, bevel=0.0):
    x, y, z = (v / 2 for v in size)
    verts = [(-x,-y,-z),(-x,-y,z),(-x,y,-z),(-x,y,z),
             (x,-y,-z),(x,-y,z),(x,y,-z),(x,y,z)]
    faces = [(0,4,6,2),(1,3,7,5),(0,1,5,4),
             (2,6,7,3),(0,2,3,1),(4,5,7,6)]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    shell.objects.link(o)
    o.parent = parent
    o.location = loc
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Soft_Edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        o.modifiers.new("Weighted_Normals", "WEIGHTED_NORMAL")
    return o


def cylinder(parent, name, loc, radius, depth, mat, vertices=24):
    vertices3d = []
    for z in (-depth/2, depth/2):
        for i in range(vertices):
            a = i * 2 * math.pi / vertices
            vertices3d.append((radius * math.cos(a), radius * math.sin(a), z))
    faces = []
    faces.append(tuple(range(vertices-1,-1,-1)))
    faces.append(tuple(range(vertices,2*vertices)))
    for i in range(vertices):
        j = (i+1) % vertices
        faces.append((i,j,j+vertices,i+vertices))
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices3d, [], faces)
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    shell.objects.link(o)
    o.parent = parent
    o.location = loc
    mesh.materials.append(mat)
    return o


# Floor: individual staggered boards give the large foreground a real seam pattern.
floor = root("room_floor")
board_w = 0.175
for col in range(24):
    x = -2.1 + board_w * (col + 0.5)
    cuts = [0.0, 1.65 + 0.35*((col % 3)-1), 3.2 + 0.22*((col % 4)-2), 4.8]
    for seg in range(3):
        y0, y1 = cuts[seg], cuts[seg+1]
        if y1 <= y0: continue
        box(floor, f"Floor_Plank_{col:02d}_{seg}",
            (x, (y0+y1)/2 - 2.4, -0.026),
            (board_w - 0.004, y1-y0 - 0.008, 0.052),
            wood[(col*3+seg) % len(wood)], bevel=0.002)

# Left striped wall and pale mauve stripes on its inward face.
left = root("room_left_wall")
box(left, "Left_Wall_Solid", (0,0,0), (0.08,4.8,2.65), wall)
for i in range(64):
    yy = -2.4 + (i + 0.5)*4.8/64
    box(left, f"Mauve_Stripe_{i:02d}", (0.042,yy,0),
        (0.003,0.028,2.64), accent)
box(left, "Left_Skirting", (0.061,0,-1.27), (0.035,4.8,0.15), trim, bevel=0.008)

# Wall with a true opening, rather than a full box behind the glazing.
back = root("room_back_wall")
bx0, bx1, bz0, bz1 = 1.30, 2.80, 1.09, 2.56
for name, cx, cz, sx, sz in (
    ("Back_Left_Pier", bx0/2, 1.325, bx0, 2.65),
    ("Back_Right_Pier", (bx1+4.2)/2, 1.325, 4.2-bx1, 2.65),
    ("Back_Sill_Parapet", (bx0+bx1)/2, bz0/2, bx1-bx0, bz0),
    ("Back_Lintel", (bx0+bx1)/2, (bz1+2.65)/2, bx1-bx0, 2.65-bz1),
):
    box(back, name, (cx-2.1,0,cz-1.325), (sx,0.08,sz), wall)
box(back, "Back_Skirting", (0,-0.06,-1.27), (4.2,0.035,0.15), trim, bevel=0.008)

right = root("room_right_wall")
ry0, ry1, rz0, rz1 = 2.23, 4.01, 1.09, 2.56
for name, cy, cz, sy, sz in (
    ("Right_Front_Pier", ry0/2,1.325,ry0,2.65),
    ("Right_Rear_Pier", (ry1+4.8)/2,1.325,4.8-ry1,2.65),
    ("Right_Sill_Parapet", (ry0+ry1)/2,rz0/2,ry1-ry0,rz0),
    ("Right_Lintel", (ry0+ry1)/2,(rz1+2.65)/2,ry1-ry0,2.65-rz1),
):
    box(right, name, (0,cy-2.4,cz-1.325), (0.08,sy,sz), wall)
box(right, "Right_Skirting", (-0.06,0,-1.27), (0.035,4.8,0.15), trim, bevel=0.008)

ceiling = root("room_ceiling")
box(ceiling, "Ceiling_Slab", (0,0,0.035), (4.2,4.8,0.07), ceiling_white)


def window(asset_id, width, inward):
    r = root(asset_id)
    box(r, asset_id+"_Glass", (0,inward*0.008,0),
        (width-0.10,0.022,0.70), glass)
    for xx in (-width/2+0.035, width/2-0.035):
        box(r, asset_id+"_Jamb", (xx,inward*0.035,0),
            (0.07,0.11,0.79), frame, bevel=0.007)
    for zz in (-0.36,0.36):
        box(r, asset_id+"_Rail", (0,inward*0.035,zz),
            (width,0.11,0.07), frame, bevel=0.007)
    box(r, asset_id+"_Mullion", (0,inward*0.055,0),
        (0.055,0.09,0.72), frame, bevel=0.005)
    box(r, asset_id+"_Sill", (0,inward*0.09,-0.43),
        (width+0.12,0.19,0.055), frame, bevel=0.005)
    return r


window("window_back", 1.50, -1)
window("window_right", 1.78, 1)


def roman_shade(asset_id, width):
    r = root(asset_id)
    box(r, asset_id+"_Fabric", (0,0,0),
        (width,0.018,1.12), shade, bevel=0.007)
    # Subtle horizontal creases and double-layer lower hem.
    for idx, zz in enumerate((-0.39,-0.15,0.18,0.48)):
        box(r, f"{asset_id}_Fold_{idx}", (0,-0.014,zz),
            (width,0.035,0.018), shade_fold, bevel=0.004)
    box(r, asset_id+"_Lower_Band", (0,-0.019,-0.47),
        (width,0.026,0.17), shade, bevel=0.01)
    box(r, asset_id+"_Center_Join", (0,-0.018,0),
        (0.018,0.008,1.10), shade_fold)
    box(r, asset_id+"_Top_Rail", (0,0,0.57),
        (width+0.05,0.06,0.05), shade, bevel=0.004)
    return r


roman_shade("shade_back", 1.60)
roman_shade("shade_right", 1.88)

lights = root("ceiling_lights")
for idx, (x,y) in enumerate(((1.45,1.1),(2.85,3.7))):
    cylinder(lights, f"Downlight_{idx+1}_Rim",
             (x-2.1,y-2.4,-0.018), 0.075,0.016,frame)
    cylinder(lights, f"Downlight_{idx+1}_Lens",
             (x-2.1,y-2.4,-0.032), 0.055,0.01,lamp)

scene["blueprint_path"] = str(RUN / "blueprint.json")
scene["coordinate_system"] = "blender_z_up_relative"
scene["front_direction"] = "negative_y"
bpy.context.view_layer.update()

checkpoint = RUN / "checkpoints" / "architecture.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"scene": scene.name, "roots": [o.name for o in shell.objects if o.get("asset_id") in OWNED],
       "mesh_count": sum(o.type == "MESH" for o in shell.objects), "checkpoint": str(checkpoint)})
