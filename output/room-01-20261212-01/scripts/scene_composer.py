"""Compose the supplied bedroom in the dedicated Room01_Run scene.

Only camera, lighting and render settings are changed. Existing assets remain
editable and retain their blueprint transforms and metadata.
"""
from pathlib import Path

import bpy
from mathutils import Vector


RUN = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
scene = bpy.context.window.scene
if scene.name != "Room01_Run":
    raise RuntimeError("Expected dedicated Room01_Run scene")
expected_roots = {
    "room_floor", "room_left_wall", "room_back_wall", "room_right_wall",
    "room_ceiling", "window_back", "window_right", "shade_back",
    "shade_right", "ceiling_lights", "bed_01",
}
existing_roots = {o.get("asset_id") for o in scene.objects if o.get("asset_id")}
if existing_roots != expected_roots:
    raise RuntimeError(f"Asset root mismatch: {existing_roots ^ expected_roots}")

collection = bpy.data.collections.get("Room01_Camera_Lights")
if collection is None:
    collection = bpy.data.collections.new("Room01_Camera_Lights")
if collection.name not in scene.collection.children:
    scene.collection.children.link(collection)


def aim(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def camera(name, position, target, lens):
    obj = bpy.data.objects.get(name)
    if obj is None:
        data = bpy.data.cameras.new(name + "_Data")
        obj = bpy.data.objects.new(name, data)
        collection.objects.link(obj)
    obj.location = position
    obj.data.type = "PERSP"
    obj.data.lens = lens
    obj.data.clip_start = 0.04
    obj.data.clip_end = 100
    aim(obj, target)
    return obj


def area(name, position, target, power, width, height):
    obj = bpy.data.objects.get(name)
    if obj is None:
        data = bpy.data.lights.new(name + "_Data", "AREA")
        obj = bpy.data.objects.new(name, data)
        collection.objects.link(obj)
    obj.location = position
    obj.data.energy = power
    obj.data.shape = "RECTANGLE"
    obj.data.size = width
    obj.data.size_y = height
    aim(obj, target)
    return obj


main = camera("Run01_Reference_Camera", (0.72, -0.72, 1.60),
              (2.62, 3.18, 1.37), 19.0)
top = camera("Run01_Top_Camera", (2.1, 2.4, 8.4),
             (2.1, 2.4, 0.0), 35.0)
scene.camera = main

# Bright image window light is approximated without inventing an exterior view.
area("Run01_Back_Window_Key", (2.05, 4.67, 1.65), (2.2, 2.1, 0.9),
     255, 1.6, 1.2)
area("Run01_Right_Window_Fill", (4.03, 3.12, 1.65), (2.0, 2.65, 0.9),
     245, 1.85, 1.2)
area("Run01_Ceiling_Softbox", (2.0, 2.25, 2.52), (2.3, 2.5, 0.1),
     105, 2.4, 2.2)

scene.world = bpy.data.worlds.get("Room01_Ambient") or bpy.data.worlds.new("Room01_Ambient")
scene.world.use_nodes = True
background = scene.world.node_tree.nodes.get("Background")
background.inputs["Color"].default_value = (0.8, 0.84, 0.9, 1.0)
background.inputs["Strength"].default_value = 0.30

scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 960
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.render.filepath = str(RUN / "previews" / "composed_01.png")
bpy.context.view_layer.update()

checkpoint = RUN / "checkpoints" / "composition.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
result = bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
if "FINISHED" not in result:
    raise RuntimeError("Composition checkpoint save failed")

result = bpy.ops.render.render(write_still=True)
preview = RUN / "previews" / "composed_01.png"
if not preview.is_file() or preview.stat().st_size == 0:
    raise RuntimeError("Reference-view render missing")

# A second top view records spatial layout without changing the final camera.
scene.camera = top
scene.render.resolution_x = 640
scene.render.resolution_y = 640
scene.render.filepath = str(RUN / "previews" / "top_01.png")
bpy.ops.render.render(write_still=True)
scene.camera = main
scene.render.resolution_x = 960
scene.render.resolution_y = 640
scene.render.filepath = str(preview)
print({"camera": main.name, "camera_position": tuple(main.location),
       "preview": str(preview), "top": str(RUN / "previews" / "top_01.png"),
       "checkpoint": str(checkpoint), "roots": len(existing_roots)})
