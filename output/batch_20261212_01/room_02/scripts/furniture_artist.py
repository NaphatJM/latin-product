"""Build room_02's observed furniture as separate editable roots.

Local geometry uses the blueprint's Blender Z-up frame. Execute only in
Room02_Batch through the native Blender MCP connection.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


RUN = Path(r"D:\YWC21\latin-product\output\batch_20261212_01\room_02")
specs = {item["asset_id"]: item for item in json.loads(
    (RUN / "blueprint.json").read_text(encoding="utf-8"))["objects"]}
scene = bpy.context.scene
if scene.name != "Room02_Batch":
    raise RuntimeError("Expected Room02_Batch, preserving all other scenes")
owned = ("bed_01", "desk_01", "chair_01", "plant_foreground",
         "laptop_01", "desk_art", "desk_plant", "foreground_surface")
furniture = bpy.data.collections.get("Room02_Furniture")
if furniture is None:
    furniture = bpy.data.collections.new("Room02_Furniture")
if furniture.name not in scene.collection.children:
    scene.collection.children.link(furniture)

for obj in list(furniture.objects):
    if obj.get("asset_id") in owned:
        for child in list(obj.children_recursive):
            bpy.data.objects.remove(child, do_unlink=True)
        bpy.data.objects.remove(obj, do_unlink=True)


def pbr(name, color, roughness=0.78, metallic=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


linen = pbr("R02_Duvet_Ivory", (0.79, 0.77, 0.70), 0.96)
grid = pbr("R02_Duvet_Grid", (0.67, 0.65, 0.59), 0.96)
sheet = pbr("R02_Sheet", (0.87, 0.86, 0.82), 0.94)
pillow_mat = pbr("R02_Pillow", (0.84, 0.82, 0.76), 0.91)
wood = pbr("R02_Bed_Blonde_Wood", (0.59, 0.43, 0.28), 0.64)
white = pbr("R02_Desk_White", (0.88, 0.88, 0.85), 0.48)
chair_mat = pbr("R02_Chair_Ivory", (0.76, 0.73, 0.67), 0.92)
chair_wood = pbr("R02_Chair_Legs", (0.60, 0.46, 0.31), 0.68)
metal = pbr("R02_Laptop_Silver", (0.58, 0.60, 0.60), 0.36, 0.45)
screen = pbr("R02_Laptop_Screen", (0.10, 0.12, 0.13), 0.28)
black = pbr("R02_Frame_Black", (0.075, 0.068, 0.061), 0.58)
paper = pbr("R02_Art_Paper", (0.78, 0.77, 0.70), 0.96)
art_tone = pbr("R02_Art_Abstract", (0.40, 0.35, 0.29), 0.91)
basket = pbr("R02_Woven_Basket", (0.48, 0.34, 0.19), 0.95)
basket_light = pbr("R02_Woven_Highlight", (0.60, 0.45, 0.28), 0.94)
soil = pbr("R02_Soil", (0.14, 0.12, 0.08), 1.0)
leaf_mats = [pbr(f"R02_Leaf_{i}", c, 0.48) for i, c in enumerate(
    ((0.055, 0.20, 0.075), (0.09, 0.26, 0.10),
     (0.12, 0.30, 0.12), (0.08, 0.23, 0.11)))]


def root(asset_id):
    item = specs[asset_id]
    obj = bpy.data.objects.new("R02_" + asset_id, None)
    furniture.objects.link(obj)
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


def mesh_part(owner, name, verts, faces, mat, bevel=0.0, smooth=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("R02_" + name, mesh)
    furniture.objects.link(obj)
    obj.parent = owner
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Soft_Edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("Weighted_Normals", "WEIGHTED_NORMAL")
    if smooth:
        for polygon in mesh.polygons:
            polygon.use_smooth = True
    return obj


def box(owner, name, center, size, mat, bevel=0.0):
    x, y, z = center
    hx, hy, hz = (v/2 for v in size)
    verts = [(x-hx,y-hy,z-hz),(x+hx,y-hy,z-hz),
             (x+hx,y+hy,z-hz),(x-hx,y+hy,z-hz),
             (x-hx,y-hy,z+hz),(x+hx,y-hy,z+hz),
             (x+hx,y+hy,z+hz),(x-hx,y+hy,z+hz)]
    faces = [(0,3,2,1),(0,1,5,4),(1,2,6,5),
             (2,3,7,6),(3,0,4,7),(4,5,6,7)]
    return mesh_part(owner, name, verts, faces, mat, bevel)


def curve_tube(owner, name, points, radius, mat):
    curve = bpy.data.curves.new(name + "_Curve", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points)-1)
    for p, xyz in zip(spline.points, points):
        p.co = (*xyz, 1)
    obj = bpy.data.objects.new("R02_" + name, curve)
    furniture.objects.link(obj)
    obj.parent = owner
    obj.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj.select_set(False)
    return obj


def tapered_leg(owner, name, start, end, r0, r1, mat, vertices=12):
    a, b = Vector(start), Vector(end)
    axis = (b-a).normalized()
    u = axis.cross(Vector((0,0,1)))
    if u.length < 1e-6:
        u = axis.cross(Vector((1,0,0)))
    u.normalize()
    v = axis.cross(u).normalized()
    verts = []
    for center, radius in ((a,r0),(b,r1)):
        verts.extend(tuple(center + radius*(math.cos(i*2*math.pi/vertices)*u+
                                           math.sin(i*2*math.pi/vertices)*v))
                     for i in range(vertices))
    faces = [tuple(reversed(range(vertices))),
             tuple(range(vertices,2*vertices))]
    faces.extend((i,(i+1)%vertices,(i+1)%vertices+vertices,i+vertices)
                 for i in range(vertices))
    return mesh_part(owner,name,verts,faces,mat,smooth=True)


bed = root("bed_01")
# Inferred support is kept simple beneath the visible bedding.
box(bed,"Bed_Frame",(0,0,0.20),(1.00,2.72,0.27),wood,0.025)
for side in (-1,1):
    box(bed,f"Bed_Side_Rail_{side}",(side*0.48,0,0.24),
        (0.055,2.70,0.18),wood,0.008)
for x in (-0.44,0.44):
    for y in (-1.24,1.24):
        box(bed,f"Bed_Foot_{x}_{y}",(x,y,0.11),(0.065,0.065,0.22),wood,0.008)
box(bed,"Bed_Head_Post_L",(-0.49,1.33,0.53),(0.07,0.07,0.88),wood,0.006)
box(bed,"Bed_Head_Post_R",(0.49,1.33,0.53),(0.07,0.07,0.88),wood,0.006)
for i,z in enumerate((0.38,0.52,0.66,0.80)):
    box(bed,f"Headboard_Slat_{i}",(0,1.34,z),(0.95,0.055,0.065),wood,0.004)
box(bed,"Mattress",(0,-0.03,0.41),(0.95,2.55,0.26),sheet,0.06)
box(bed,"Fitted_Sheet",(0,-0.05,0.56),(0.94,2.51,0.036),sheet,0.014)

# A wavy quad sheet with draped side skirts and irregular ridge profile.
nx,ny=12,28
def duvet_z(x,y):
    return (0.63 + 0.025*math.sin(9*y+2.0*x) +
            0.018*math.sin(19*y-7*x) +
            0.055*math.exp(-((y-0.45)**2)/0.16) +
            0.012*math.cos(12*x+5*y))
verts=[]
for j in range(ny+1):
    y=-1.34+j*2.25/ny
    for i in range(nx+1):
        x=-0.49+i*0.98/nx
        verts.append((x,y,duvet_z(x,y)))
faces=[]
for j in range(ny):
    for i in range(nx):
        a=j*(nx+1)+i
        faces.append((a,a+1,a+nx+2,a+nx+1))
for side in (0,nx):
    idx=[]
    for j in range(ny+1):
        y=-1.34+j*2.25/ny
        idx.append(len(verts));verts.append(((-0.51 if side==0 else 0.51),y,
                                              0.18+0.018*math.sin(9*y)))
    for j in range(ny):
        a=j*(nx+1)+side
        faces.append((a,(j+1)*(nx+1)+side,idx[j+1],idx[j]))
foot_idx=[]
for i in range(nx+1):
    x=-0.49+i*0.98/nx
    foot_idx.append(len(verts));verts.append((x,-1.37,0.17+0.022*math.cos(i*1.7)))
for i in range(nx):
    faces.append((i,foot_idx[i],foot_idx[i+1],i+1))
duvet=mesh_part(bed,"Duvet_Rumpled_Drape",verts,faces,linen,smooth=True)
solid=duvet.modifiers.new("Fabric_Thickness","SOLIDIFY")
solid.thickness=0.012
for j in range(1,ny,2):
    y=-1.34+j*2.25/ny
    points=[(-0.485+i*0.97/12,y,duvet_z(-0.485+i*0.97/12,y)+0.006)
            for i in range(13)]
    curve_tube(bed,f"Duvet_Thin_Grid_Row_{j}",points,0.0018,grid)
for i in range(2,nx,2):
    x=-0.49+i*0.98/nx
    points=[(x,-1.33+j*2.23/28,duvet_z(x,-1.33+j*2.23/28)+0.006)
            for j in range(29)]
    curve_tube(bed,f"Duvet_Thin_Grid_Column_{i}",points,0.0018,grid)

def pillow(name,cx,cy):
    rings=7;segments=16;v=[];f=[]
    for k in range(rings):
        t=-math.pi/2+k*math.pi/(rings-1)
        zz=0.65+0.105*math.sin(t)
        rx=0.34*max(0.10,math.cos(t))**0.45
        ry=0.24*max(0.10,math.cos(t))**0.45
        for n in range(segments):
            a=2*math.pi*n/segments
            v.append((cx+rx*math.cos(a),cy+ry*math.sin(a),
                      zz+0.012*math.sin(3*a+t)))
    for k in range(rings-1):
        for n in range(segments):
            a=k*segments+n;b=k*segments+(n+1)%segments
            f.append((a,b,b+segments,a+segments))
    f.extend([tuple(reversed(range(segments))),
              tuple((rings-1)*segments+n for n in range(segments))])
    return mesh_part(bed,name,v,f,pillow_mat,smooth=True)
pillow("Pillow_Rear",0.05,1.02)
pillow("Pillow_Front",-0.14,0.74)

desk=root("desk_01")
box(desk,"Desk_Top",(0,0,0.755),(0.83,1.20,0.05),white,0.012)
for x in (-0.36,0.36):
    for y in (-0.54,0.54):
        box(desk,f"Desk_Leg_{x}_{y}",(x,y,0.36),(0.068,0.068,0.72),white,0.007)
for y in (-0.49,0.49):
    box(desk,f"Desk_Apron_{y}",(0,y,0.68),(0.70,0.045,0.12),white,0.004)
box(desk,"Desk_Cabinet",(0.27,0.30,0.34),(0.27,0.32,0.62),white,0.014)
for z in (0.45,0.60):
    box(desk,f"Desk_Drawer_Front_{z}",(0.27,0.13,z),(0.24,0.012,0.14),white,0.004)

chair=root("chair_01")
for x in (-0.22,0.22):
    for y in (-0.22,0.22):
        tapered_leg(chair,f"Chair_Tapered_Leg_{x}_{y}",
                    (x*0.65,y*0.7,0.45),(x*1.18,y*1.18,0.01),
                    0.035,0.018,chair_wood)
box(chair,"Chair_Seat_Cushion",(0,0,0.46),(0.51,0.52,0.095),chair_mat,0.08)
# Continuous curved bucket back and sides, not a rectangular box.
v=[];f=[];cols=18;rows=10
for j in range(rows+1):
    t=j/rows;z=0.46+0.39*t
    for i in range(cols+1):
        a=-math.pi*0.08+i*(math.pi*1.16)/cols
        x=0.28*math.cos(a)
        y=0.08+0.25*math.sin(a)+0.065*t*t
        v.append((x,y,z+0.015*math.sin(a)))
for j in range(rows):
    for i in range(cols):
        a=j*(cols+1)+i;f.append((a,a+1,a+cols+2,a+cols+1))
shell=mesh_part(chair,"Chair_Curved_Bucket_Shell",v,f,chair_mat,smooth=True)
shell.modifiers.new("Chair_Shell_Thickness","SOLIDIFY").thickness=0.032

def plant(owner,scale,prefix,small=False):
    basket_height=0.33*scale
    n=20;verts=[]
    for z,r in ((0,0.24*scale),(basket_height,0.28*scale)):
        verts.extend((r*math.cos(i*2*math.pi/n),r*math.sin(i*2*math.pi/n),z)
                     for i in range(n))
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh_part(owner,prefix+"_Woven_Pot",verts,faces,basket,smooth=True)
    for k in range(9):
        z=0.035*scale+k*0.034*scale
        points=[(0.245*scale*math.cos(i*2*math.pi/24),
                 0.245*scale*math.sin(i*2*math.pi/24),z) for i in range(25)]
        curve_tube(owner,prefix+f"_Basket_Weave_{k}",points,0.0035*scale,basket_light)
    box(owner,prefix+"_Soil",(0,0,basket_height),(0.42*scale,0.42*scale,0.012*scale),soil)
    count=9 if small else 15
    for k in range(count):
        angle=2*math.pi*k/count
        reach=(0.21+0.13*(k%3)/2)*scale
        height=(0.60+0.19*(k%4)/3)*scale
        start=Vector((0.05*math.cos(angle),0.05*math.sin(angle),basket_height))
        end=Vector((reach*math.cos(angle),reach*math.sin(angle),height))
        curve_tube(owner,prefix+f"_Stem_{k}",[start,(start+end)/2,end],
                   0.007*scale,leaf_mats[0])
        width=(0.10 if small else 0.16)*scale
        tangent=Vector((-math.sin(angle),math.cos(angle),0))
        blade=[]
        for j in range(7):
            t=j/6
            center=start.lerp(end,t)
            center.z += 0.07*scale*math.sin(math.pi*t)
            w=width*math.sin(math.pi*t)
            blade.extend([tuple(center+tangent*w),tuple(center-tangent*w)])
        faces=[(2*j,2*j+1,2*j+3,2*j+2) for j in range(6)]
        obj=mesh_part(owner,prefix+f"_Leaf_{k}",blade,faces,
                      leaf_mats[k%len(leaf_mats)],smooth=True)
        obj.modifiers.new("Leaf_Thickness","SOLIDIFY").thickness=0.004*scale

large_plant=root("plant_foreground")
plant(large_plant,1.0,"Foreground_Plant")

laptop=root("laptop_01")
box(laptop,"Laptop_Base",(0,0,0.018),(0.38,0.28,0.025),metal,0.005)
box(laptop,"Laptop_Keyboard",(0,-0.015,0.033),(0.32,0.17,0.003),black,0.002)
box(laptop,"Laptop_Screen_Shell",(0,0.13,0.16),(0.38,0.018,0.28),metal,0.004)
box(laptop,"Laptop_Dark_Display",(0,0.119,0.16),(0.34,0.004,0.24),screen,0.002)
for i in range(7):
    box(laptop,f"Laptop_Key_Row_{i}",(0,-0.09+i*0.027,0.036),
        (0.30,0.004,0.001),metal)

art=root("desk_art")
box(art,"Art_Black_Frame",(0,0,0.30),(0.38,0.055,0.60),black,0.007)
box(art,"Art_Mat_Board",(0,-0.03,0.30),(0.32,0.007,0.52),paper)
for i in range(5):
    x=-0.1+i*0.045
    box(art,f"Art_Abstract_Mark_{i}",(x,-0.035,0.20+0.055*(i%3)),
        (0.025,0.002,0.10+0.035*(i%2)),art_tone,0.003)

small_plant=root("desk_plant")
plant(small_plant,0.45,"Desk_Plant",True)

surface=root("foreground_surface")
box(surface,"Partial_White_Surface",(0,0,0),(0.40,0.38,0.055),white,0.006)
box(surface,"Abstract_Book_Cover",(0,0,0.035),(0.30,0.28,0.015),black,0.002)
box(surface,"Abstract_Book_Pages",(0,0,0.043),(0.27,0.25,0.006),paper)

bpy.context.view_layer.update()
expected=set(owned)
roots=[o for o in furniture.objects if o.get("asset_id") in expected]
if len(roots)!=len(expected) or {o["asset_id"] for o in roots}!=expected:
    raise RuntimeError("Furniture roots incomplete")
if len({o["object_id"] for o in roots})!=len(expected):
    raise RuntimeError("Furniture object UUID collision")
checkpoint=RUN/"checkpoints"/"furniture.blend"
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint),copy=True)
print({"scene":scene.name,"furniture_roots":len(roots),
       "furniture_meshes":sum(o.type=="MESH" for o in furniture.objects),
       "total_roots":sum(o.type=="EMPTY" for o in scene.objects),
       "total_meshes":sum(o.type=="MESH" for o in scene.objects),
       "checkpoint":str(checkpoint)})
