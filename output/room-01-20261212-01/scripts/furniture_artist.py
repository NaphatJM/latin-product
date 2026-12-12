"""Model the single visible upholstered bed in Room01_Run through Blender MCP.

The bed shell hidden by the duvet is inferred. The white bed silhouette, two
pillows, and brown piping are observed in the reference photograph.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
spec = next(item for item in json.loads((RUN / "blueprint.json").read_text(encoding="utf-8"))["objects"] if item["asset_id"] == "bed_01")
scene = bpy.context.window.scene
if scene.name != "Room01_Run":
    raise RuntimeError("Expected dedicated Room01_Run scene")
if any(o.get("asset_id") == "bed_01" for o in scene.objects):
    raise RuntimeError("Bed root already exists; refusing to replace existing work")

furniture = bpy.data.collections.get("Furniture")
if furniture is None:
    furniture = bpy.data.collections.new("Furniture")
if furniture.name not in scene.collection.children:
    scene.collection.children.link(furniture)

root = bpy.data.objects.new("Bed_01", None)
furniture.objects.link(root)
root.location = spec["position"]
root["object_id"] = spec["object_id"]
root["asset_id"] = spec["asset_id"]
root["category"] = "furniture"
root["editable"] = True


def pbr(name, color, roughness):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = 0
    return mat


linen = pbr("Bed_Warm_White_Linen", (0.88, 0.87, 0.83), 0.94)
linen_side = pbr("Bed_Shaded_Fold_Linen", (0.79, 0.78, 0.75), 0.97)
pillow_mat = pbr("Bed_Pillow_Ivory", (0.93, 0.92, 0.89), 0.92)
frame_mat = pbr("Bed_Hidden_Warm_Upholstery", (0.71, 0.69, 0.64), 0.87)
trim_mat = pbr("Bed_Brown_Piping", (0.16, 0.12, 0.085), 0.72)


def parent_part(obj, mat):
    obj.parent = root
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def box(name, loc, dimensions, mat, bevel=0.0):
    mesh = bpy.data.meshes.new(name + "Mesh")
    hx, hy, hz = (d / 2 for d in dimensions)
    vertices = [(x * hx, y * hy, z * hz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    furniture.objects.link(obj)
    parent_part(obj, mat)
    obj.location = loc
    if bevel:
        mod = obj.modifiers.new("Soft upholstery edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def path(name, points, material, radius=0.009):
    curve = bpy.data.curves.new(name + "Curve", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 12
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, co in zip(spline.points, points):
        p.co = (*co, 1)
    obj = bpy.data.objects.new(name, curve)
    furniture.objects.link(obj)
    parent_part(obj, material)
    # Mesh conversion preserves a self-contained glTF export.
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    result = bpy.context.view_layer.objects.active
    result.select_set(False)
    return result


# Hidden support is modeled for completeness but is subdued below the linens.
box("Bed_Support_Frame", (0, 0, 0.25), (1.51, 2.25, 0.42), frame_mat, 0.055)
for x in (-0.61, 0.61):
    for y in (-0.96, 0.96):
        box(f"Bed_Low_Leg_{x}_{y}", (x, y, 0.07), (0.09, 0.10, 0.14), trim_mat, 0.014)
box("Bed_Mattress", (0, -0.04, 0.54), (1.57, 2.25, 0.24), pillow_mat, 0.085)
box("Bed_Soft_Headboard", (0, 1.16, 0.72), (1.54, 0.12, 0.78), frame_mat, 0.07)


# White fitted sheet exposed around the pillows, with a small rolled edge.
box("Bed_Upper_Sheet", (0, 0.35, 0.655), (1.58, 0.99, 0.035), linen, 0.022)
path("Sheet_Rolled_Edge", [(-0.78, 0.66, 0.68), (0, 0.645, 0.687), (0.78, 0.66, 0.68)], linen_side, 0.012)


# Duvet: softly wrinkled sampled top surface and three draped sides. Foot and
# side skirts fall below mattress level; the brown piping follows their hems.
nx, ny = 24, 28
verts, faces = [], []
for i in range(nx + 1):
    x = -0.82 + 1.64 * i / nx
    for j in range(ny + 1):
        y = -1.20 + 1.90 * j / ny
        edge = max(0.0, (abs(x) - 0.70) / 0.12)
        wave = 0.013 * math.sin(13 * x + 4 * y) + 0.009 * math.cos(19 * y - 5 * x)
        z = 0.685 + 0.022 * math.cos(2.2 * x) + wave - 0.03 * edge
        verts.append((x, y, z))
for i in range(nx):
    for j in range(ny):
        a = i * (ny + 1) + j
        faces.append((a, a + (ny + 1), a + (ny + 2), a + 1))


def add_skirt(edge_points, z0, waviness):
    start = len(verts)
    for k, (x, y, ztop) in enumerate(edge_points):
        zbottom = z0 + waviness * math.sin(k * 1.7)
        verts.extend(((x, y, ztop), (x * 1.035, y - 0.025 if y < 0 else y, zbottom)))
    for k in range(len(edge_points) - 1):
        a = start + 2 * k
        faces.append((a, a + 2, a + 3, a + 1))


left = [verts[j] for j in range(ny + 1)]
right = [verts[nx * (ny + 1) + j] for j in range(ny + 1)]
foot = [verts[i * (ny + 1)] for i in range(nx + 1)]
add_skirt(left, 0.11, 0.017)
add_skirt(right, 0.11, 0.017)
add_skirt(foot, 0.10, 0.015)
mesh = bpy.data.meshes.new("DuvetDrapedMesh")
mesh.from_pydata(verts, [], faces)
mesh.update()
duvet = bpy.data.objects.new("Duvet_Draped_Soft_Folds", mesh)
furniture.objects.link(duvet)
parent_part(duvet, linen)
for poly in mesh.polygons:
    poly.use_smooth = True
solidify = duvet.modifiers.new("Linen cloth thickness", "SOLIDIFY")
solidify.thickness = 0.018

path("Duvet_Foot_Brown_Hem", [(x * 1.035, -1.225, 0.10 + 0.015 * math.sin(i * 1.7)) for i, (x, _, _) in enumerate(foot)], trim_mat, 0.016)
for side_name, edge in (("Left", left), ("Right", right)):
    path(f"Duvet_{side_name}_Brown_Hem", [(x * 1.035, y - 0.025 if y < 0 else y, 0.11 + 0.017 * math.sin(i * 1.7)) for i, (x, y, _) in enumerate(edge)], trim_mat, 0.011)


def pillow(name, cx):
    # Rounded superellipse rings make an actual puffy pillow, not a box.
    n = 48
    rings = []
    for zz, width in ((-0.09, 0.50), (-0.045, 0.92), (0.0, 1.0), (0.065, 0.86), (0.105, 0.40)):
        ring = []
        for k in range(n):
            t = 2 * math.pi * k / n
            sx = math.copysign(abs(math.cos(t)) ** 0.65, math.cos(t))
            sy = math.copysign(abs(math.sin(t)) ** 0.65, math.sin(t))
            ring.append((cx + 0.36 * width * sx, 0.91 + 0.27 * width * sy,
                         0.75 + zz + 0.012 * math.sin(2 * t)))
        rings.append(ring)
    v = [p for ring in rings for p in ring]
    f = []
    for ridx in range(len(rings) - 1):
        for k in range(n):
            a = ridx * n + k
            b = ridx * n + (k + 1) % n
            f.append((a, b, b + n, a + n))
    f.append(tuple(reversed(range(n))))
    f.append(tuple((len(rings) - 1) * n + k for k in range(n)))
    m = bpy.data.meshes.new(name + "Mesh")
    m.from_pydata(v, [], f)
    m.update()
    o = bpy.data.objects.new(name, m)
    furniture.objects.link(o)
    parent_part(o, pillow_mat)
    for face in m.polygons:
        face.use_smooth = True
    ring = rings[2]
    path(name + "_Brown_Piping", ring + [ring[0]], trim_mat, 0.008)


pillow("Left_Pillow", -0.38)
pillow("Right_Pillow", 0.38)

bpy.context.view_layer.update()
checkpoint = RUN / "checkpoints" / "furniture.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"root": root.name, "object_id": root["object_id"],
       "mesh_parts": sum(o.type == "MESH" for o in root.children_recursive),
       "checkpoint": str(checkpoint), "scene": scene.name})
