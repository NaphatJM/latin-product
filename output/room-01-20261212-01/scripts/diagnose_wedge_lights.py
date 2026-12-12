"""Isolate each window light in disposable renders, restoring settings."""
from pathlib import Path

import bpy

scene = bpy.context.scene
assert scene.name == "Room01_Run"
run = Path(r"D:\YWC21\latin-product\output\room-01-20261212-01")
lights = [bpy.data.objects[name] for name in (
    "Run01_Back_Window_Key", "Run01_Right_Window_Fill", "Run01_Ceiling_Softbox"
)]
old = [light.hide_render for light in lights]
old_path = scene.render.filepath
old_percentage = scene.render.resolution_percentage
try:
    scene.render.resolution_percentage = 60
    for name, enabled in (
        ("diagnostic_back_key_only.png", 0),
        ("diagnostic_right_fill_only.png", 1),
    ):
        target = run / "previews" / name
        if target.exists():
            raise FileExistsError(target)
        for index, light in enumerate(lights):
            light.hide_render = index != enabled
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
        print("diagnostic", name, target.stat().st_size)
finally:
    for light, hidden in zip(lights, old):
        light.hide_render = hidden
    scene.render.filepath = old_path
    scene.render.resolution_percentage = old_percentage
