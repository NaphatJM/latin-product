"""Room 02 final composition checkpoint; geometry and materials are read-only."""
from pathlib import Path

import bpy

RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
SCENE = bpy.context.scene
if SCENE.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch")
roots = [obj for obj in SCENE.objects if "asset_id" in obj]
if len(roots) != 15 or sum(obj.type == "MESH" for obj in SCENE.objects) != 685:
    raise RuntimeError("Unexpected final room_02 asset structure")
checkpoint = RUN / "checkpoints" / "final_composition_03.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), copy=True)
print({"checkpoint": str(checkpoint), "roots": len(roots), "meshes": 685})
