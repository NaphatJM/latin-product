"""Compose the room_02 camera and soft daylight without changing asset geometry."""

from pathlib import Path

import bpy
from mathutils import Vector


RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
SCENE = bpy.context.scene
if SCENE.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch")
roots = [obj for obj in SCENE.objects if "asset_id" in obj]
if len(roots) != 15 or sum(obj.type == "MESH" for obj in SCENE.objects) != 701:
    raise RuntimeError("Unexpected room_02 asset structure")

collection = bpy.data.collections.get("Room02_Camera_Lights")
if collection is None:
    collection = bpy.data.collections.new("Room02_Camera_Lights")
if collection.name not in SCENE.collection.children:
    SCENE.collection.children.link(collection)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def camera(name, location, target, lens=22, orthographic=False):
    obj = bpy.data.objects.get(name)
    if obj is None:
        data = bpy.data.cameras.new(name + "_Data")
        obj = bpy.data.objects.new(name, data)
        collection.objects.link(obj)
    obj.location = location
    obj.data.type = "ORTHO" if orthographic else "PERSP"
    if orthographic:
        obj.data.ortho_scale = lens
    else:
        obj.data.lens = lens
    obj.data.clip_start = 0.03
    obj.data.clip_end = 100
    aim(obj, target)
    return obj


def area(name, location, target, energy, width, height):
    obj = bpy.data.objects.get(name)
    if obj is None:
        data = bpy.data.lights.new(name + "_Data", "AREA")
        obj = bpy.data.objects.new(name, data)
        collection.objects.link(obj)
    obj.location = location
    obj.data.shape = "RECTANGLE"
    obj.data.size = width
    obj.data.size_y = height
    obj.data.energy = energy
    obj.data.use_shadow = False
    aim(obj, target)
    return obj


reference = camera("Room02_Reference_Camera", (1.18, -0.56, 1.56),
                   (1.28, 2.25, 1.26), lens=23)
camera("Room02_Isometric_Camera", (-3.1, -3.2, 4.7),
       (1.27, 2.05, 0.65), lens=31)
camera("Room02_Top_Camera", (1.275, 1.90, 7.0),
       (1.275, 1.90, 0), lens=4.6, orthographic=True)
SCENE.camera = reference

area("Room02_Window_Daylight", (1.26, 3.53, 1.98),
     (1.25, 1.75, 1.30), energy=145, width=2.05, height=1.45)
area("Room02_Front_Soft_Fill", (1.50, -0.12, 2.05),
     (1.30, 2.20, 0.80), energy=95, width=2.4, height=2.0)

if SCENE.world is None:
    SCENE.world = bpy.data.worlds.new("Room02_World")
else:
    SCENE.world = SCENE.world.copy()
    SCENE.world.name = "Room02_World"
SCENE.world.use_nodes = True
background = SCENE.world.node_tree.nodes.get("Background")
background.inputs["Color"].default_value = (0.88, 0.89, 0.89, 1)
background.inputs["Strength"].default_value = 0.48

SCENE.render.engine = "BLENDER_EEVEE"
SCENE.render.resolution_x = 736
SCENE.render.resolution_y = 736
SCENE.render.resolution_percentage = 100
SCENE.render.image_settings.file_format = "PNG"
SCENE.view_settings.exposure = 0.0
SCENE.render.filepath = str(RUN / "previews" / "reference_01.png")
bpy.context.view_layer.update()

checkpoint = RUN / "checkpoints" / "composition.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"scene": SCENE.name, "camera": reference.name,
       "root_count": len(roots), "mesh_count": 701,
       "checkpoint": str(checkpoint)})
