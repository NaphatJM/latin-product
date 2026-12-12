"""Refine only room_02's observed foreground plant silhouette."""
import math
from pathlib import Path
import bpy
from mathutils import Vector

RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
scene = bpy.context.scene
if scene.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch")
root = next(o for o in scene.objects if o.get("asset_id") == "plant_foreground")
if root.parent is not None or root.get("object_id") != "30000000-0000-4000-8000-00000000000b":
    raise RuntimeError("Plant root identity or hierarchy changed")
before = sum(o.type == "MESH" for o in scene.objects)
for child in list(root.children):
    if "Leaf_" in child.name or "Stem_" in child.name:
        bpy.data.objects.remove(child, do_unlink=True)
materials = [bpy.data.materials.get(f"R02_Leaf_{i}") for i in range(4)]
stem_mat = bpy.data.materials.get("R02_Leaf_0")

def mesh_leaf(name, direction, length, width, material):
    d = Vector(direction).normalized(); side = Vector((-d.y, d.x, 0.0)).normalized()
    base = Vector((0.0, 0.0, 0.34)); verts = []; rings = 7
    for i in range(rings):
        t = i / (rings - 1); center = base + d * (length * t) + Vector((0,0,0.16*math.sin(math.pi*t)))
        half = width * math.sin(math.pi*t) ** 0.55 * 0.5
        verts.extend((center-side*half, center, center+side*half))
    faces = []
    for i in range(rings-1):
        a=i*3; b=(i+1)*3; faces.extend(((a,b,b+1,a+1),(a+1,b+1,b+2,a+2)))
    mesh=bpy.data.meshes.new(name+"_Mesh"); mesh.from_pydata(verts,[],faces); mesh.materials.append(material)
    obj=bpy.data.objects.new(name,mesh); bpy.data.collections["Room02_Furniture"].objects.link(obj); obj.parent=root
    solid=obj.modifiers.new("Leaf thickness","SOLIDIFY"); solid.thickness=0.012
    bevel=obj.modifiers.new("Leaf edge softness","BEVEL"); bevel.width=0.008; bevel.segments=2
    return obj

def stem(name, direction):
    d=Vector(direction).normalized(); bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=0.012,depth=0.50,location=(0,0,0.56))
    obj=bpy.context.object; obj.name=name; obj.data.materials.append(stem_mat); obj.parent=root; obj.location=(0,0,0.34); obj.rotation_mode="QUATERNION"; obj.rotation_quaternion=Vector((0,0,1)).rotation_difference(d); return obj

directions=[(-.95,-.2,.55),(-.75,.25,.75),(-.55,.65,.75),(-.25,.9,.7),(.05,1,.62),(.35,.85,.78),(.65,.6,.72),(.95,.25,.58),(.98,-.1,.6),(.72,-.55,.7),(.35,-.85,.68),(-.1,-.98,.62),(-.45,-.78,.74),(-.8,-.55,.58)]
for i,direction in enumerate(directions):
    stem(f"R02_Foreground_Plant_Stem_Refined_{i}",direction)
    mesh_leaf(f"R02_Foreground_Plant_Leaf_Refined_{i}",direction,.42+.06*(i%4),.22+.035*(i%3),materials[i%4])
scene["room02_plant_refinement"]="dense broad leaf silhouette; inferred species"
bpy.context.view_layer.update(); checkpoint=RUN/"checkpoints"/"plant_refine_03.blend"
if checkpoint.exists(): raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint),copy=True)
after=sum(o.type=="MESH" for o in scene.objects)
print({"root":root.name,"before_meshes":before,"after_meshes":after,"plant_children":len(root.children),"checkpoint":str(checkpoint)})
