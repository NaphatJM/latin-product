"""Temporary light isolation renders; restore all scene settings afterward."""
from pathlib import Path

import bpy

run = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
scene = bpy.context.scene
assert scene.name == "Room01_Run"
names = (
    "Run01_Back_Window_Key",
    "Run01_Right_Window_Fill",
    "Run01_Ceiling_Softbox",
)
lights = [bpy.data.objects[name] for name in names]
original = [(light.hide_render, light.data.use_shadow) for light in lights]
old_path = scene.render.filepath
old_percentage = scene.render.resolution_percentage
try:
    scene.render.resolution_percentage = 60
    for filename, disabled in (
        ("diagnostic_no_softbox.png", (2,)),
        ("diagnostic_no_window_lights.png", (0, 1)),
    ):
        target = run / "previews" / filename
        if target.exists():
            raise FileExistsError(target)
        for index, light in enumerate(lights):
            light.hide_render = index in disabled
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
        print("diagnostic", filename, target.stat().st_size)
finally:
    for light, (hidden, shadow) in zip(lights, original):
        light.hide_render = hidden
        light.data.use_shadow = shadow
    scene.render.filepath = old_path
    scene.render.resolution_percentage = old_percentage
