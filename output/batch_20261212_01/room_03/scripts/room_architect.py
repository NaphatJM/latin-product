"""Build the isolated room_03 shell in Blender Z-up coordinates."""
from pathlib import Path
import bpy

RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_03")
SCENE_NAME = "Room03_Batch"
scene = bpy.data.scenes.get(SCENE_NAME) or bpy.data.scenes.new(SCENE_NAME)
bpy.context.window.scene = scene
shell = bpy.data.collections.get("Room03_RoomShell")
if shell is None:
    shell = bpy.data.collections.new("Room03_RoomShell")
if shell.name not in [c.name for c in scene.collection.children]:
    scene.collection.children.link(shell)

def mat(name, color, rough=0.8):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*color,1); p.inputs["Roughness"].default_value=rough
    return m
gray=mat("Room03_Gray_Wall",(0.22,0.23,0.22)); carpet=mat("Room03_Carpet",(0.12,0.105,0.09)); ceilmat=mat("Room03_Ceiling",(0.35,0.35,0.32)); black=mat("Room03_Night_Glass",(0.005,0.008,0.01),0.3); white=mat("Room03_Window_Frame",(0.75,0.75,0.72)); shutter=mat("Room03_Shutter",(0.65,0.66,0.63))
specs={"room_floor":("room_floor","room_shell",(2.1,2.2,0),(4.2,4.4,0.08),carpet),"room_left_wall":("room_left_wall","room_shell",(0,2.2,1.325),(0.08,4.4,2.65),gray),"room_back_wall":("room_back_wall","room_shell",(2.1,4.4,1.325),(4.2,0.08,2.65),gray),"room_right_wall":("room_right_wall","room_shell",(4.2,2.2,1.325),(0.08,4.4,2.65),gray),"room_ceiling":("room_ceiling","room_shell",(2.1,2.2,2.65),(4.2,4.4,0.08),ceilmat),"window_rear_tall":("window_rear_tall","window",(1.35,4.35,1.52),(0.72,0.10,1.82),black),"window_right":("window_right","window",(3.25,4.34,1.68),(1.75,0.10,1.42),white),"shutter_right":("shutter_right","window_covering",(3.25,4.25,2.03),(1.82,0.07,1.25),shutter)}
ids={"room_floor":"40000000-0000-4000-8000-000000000001","room_left_wall":"40000000-0000-4000-8000-000000000002","room_back_wall":"40000000-0000-4000-8000-000000000003","room_right_wall":"40000000-0000-4000-8000-000000000004","room_ceiling":"40000000-0000-4000-8000-000000000005","window_rear_tall":"40000000-0000-4000-8000-000000000006","window_right":"40000000-0000-4000-8000-000000000007","shutter_right":"40000000-0000-4000-8000-000000000008"}
def root(aid,cat,loc):
    o=bpy.data.objects.get("Room03_"+aid) or bpy.data.objects.new("Room03_"+aid,None); o.location=loc; o["object_id"]=ids[aid]; o["asset_id"]=aid; o["category"]=cat; o["editable"]=True
    if o.name not in shell.objects: shell.objects.link(o)
    for c in list(o.children): bpy.data.objects.remove(c,do_unlink=True)
    return o
def box(parent,name,loc,scale,material):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name="Room03_"+name; o.scale=(scale[0]/2,scale[1]/2,scale[2]/2); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material)
    for c in list(o.users_collection): c.objects.unlink(o)
    shell.objects.link(o); o.parent=parent; return o
for aid,(name,cat,loc,size,material) in specs.items():
    rootobj=root(aid,cat,loc); x,y,z=loc; sx,sy,sz=size
    if aid=="room_back_wall":
        box(rootobj,"BackLeft",(x-1.5,y,z),(1.2,.08,sz),gray)
        box(rootobj,"BackRight",(x+1.5,y,z),(1.8,.08,sz),gray)
        box(rootobj,"BackTop",(x,y,z+1.0),(1.2,.08,.65),gray)
    elif aid=="room_right_wall":
        box(rootobj,"RightFront",(x,y-1.15,z),(.08,2.3,sz),gray)
        box(rootobj,"RightRear",(x,y+1.15,z),(.08,2.3,sz),gray)
        box(rootobj,"RightTop",(x,y+1.0,z+1.0),(.08,2.0,.65),gray)
    else:
        box(rootobj,name,(x,y,z),(sx,sy,sz),material)
    if aid=="room_floor":
        for i in range(11):
            box(rootobj,f"CarpetPanel{i}",(x-1.8+i*.36,y,.045),(.34,sy-.1,.02),carpet)
    if aid=="window_rear_tall":
        box(rootobj,"NightGlass",(x,y-.01,z),(.58,.04,1.65),black)
        box(rootobj,"FrameL",(x-.34,y-.03,z),(.06,.08,1.8),white)
        box(rootobj,"FrameR",(x+.34,y-.03,z),(.06,.08,1.8),white)
        box(rootobj,"FrameTop",(x,y-.03,z+.87),(.75,.08,.06),white)
        box(rootobj,"FrameBottom",(x,y-.03,z-.87),(.75,.08,.06),white)
    if aid=="window_right":
        box(rootobj,"Glass",(x,y-.01,z),(1.6,.04,1.25),black)
        box(rootobj,"Top",(x,y-.03,z+.68),(1.85,.08,.07),white)
        box(rootobj,"Bottom",(x,y-.03,z-.68),(1.85,.08,.07),white)
        box(rootobj,"Left",(x-.84,y-.03,z),(.07,.08,1.4),white)
        box(rootobj,"Right",(x+.84,y-.03,z),(.07,.08,1.4),white)
    if aid=="shutter_right":
        for i in range(13):
            box(rootobj,f"Slat{i}",(x,y-.05,z-.55+i*.09),(1.8,.04,.055),shutter)
scene["coordinate_system"]="blender_z_up_relative"; scene["front_direction"]="negative_y"; bpy.context.view_layer.update()
checkpoint=RUN/"checkpoints"/"architecture.blend"; bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint),copy=True)
print({"scene":scene.name,"roots":len(specs),"mesh_count":sum(o.type=='MESH' for o in scene.objects),"checkpoint":str(checkpoint)})
