import bpy, math, os
from mathutils import Vector

OUT = r"D:\\YWC21\\latin-product\\output\\batch_20261212_01\\room_03"
ITEMS = {
 'bed_01':('40000000-0000-4000-8000-000000000009',(1.45,2.05,0),.05),
 'desk_01':('40000000-0000-4000-8000-00000000000a',(3.05,3.48,0),0),
 'office_chair_01':('40000000-0000-4000-8000-00000000000b',(3.70,2.75,0),-.25),
 'rug_round_01':('40000000-0000-4000-8000-00000000000c',(2.75,1.25,.015),0),
 'wall_collage':('40000000-0000-4000-8000-00000000000d',(.06,2.82,1.55),math.pi/2),
 'monitor_left':('40000000-0000-4000-8000-00000000000e',(2.70,3.40,1.05),0),
 'monitor_right':('40000000-0000-4000-8000-00000000000f',(3.45,3.40,1.03),0),
 'keyboard_setup':('40000000-0000-4000-8000-000000000010',(3.05,3.15,.84),0),
 'storage_foreground':('40000000-0000-4000-8000-000000000011',(.22,1.10,0),0),
 'ceiling_lamp':('40000000-0000-4000-8000-000000000012',(2.15,2.25,2.60),0),
}
M={}
def mat(n,c,metal=0,rough=.55,emit=None):
 m=bpy.data.materials.get('RM03_'+n) or bpy.data.materials.new('RM03_'+n); m.diffuse_color=(*c,1); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*c,1); bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
 if emit: bs.inputs['Emission Color'].default_value=(*emit,1); bs.inputs['Emission Strength'].default_value=2
 return m
M.update({
 'white':mat('white',(.82,.82,.78),rough=.75),'sheet':mat('sheet',(.92,.91,.85),rough=.9),'dark':mat('dark',(.025,.03,.035),rough=.4),'wood':mat('wood',(.22,.12,.06),rough=.6),'desk':mat('desk',(.9,.88,.82),rough=.65),'gray':mat('gray',(.32,.34,.33),rough=.6),'black':mat('black',(.008,.008,.01),rough=.35),'screen':mat('screen',(.04,.12,.16),rough=.25,emit=(.04,.15,.18)),'blue':mat('blue',(.10,.24,.32),rough=.5),'lamp':mat('lamp',(.95,.85,.55),rough=.3,emit=(1,.55,.18))})
def clean(asset):
 for o in list(bpy.context.scene.objects):
  if o.get('asset_id')==asset: bpy.data.objects.remove(o,do_unlink=True)
def collection():
 c=bpy.data.collections.get('Furniture')
 if not c: c=bpy.data.collections.new('Furniture'); bpy.context.scene.collection.children.link(c)
 return c
def root(asset,cat):
 clean(asset); oid,pos,rz=ITEMS[asset]; o=bpy.data.objects.new(asset,None); collection().objects.link(o); o.location=pos; o.rotation_euler[2]=rz
 o['object_id']=oid; o['asset_id']=asset; o['category']=cat; o['editable']=True; return o
def finish(o,x):
 x.parent=o; return x
def box(p,n,loc,dim,ma,bev=.025):
 bpy.ops.mesh.primitive_cube_add(location=(0,0,0)); x=bpy.context.object; x.name='RM03_'+n; x.location=loc; x.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); x.data.materials.append(M[ma]); finish(p,x)
 if bev: mod=x.modifiers.new('soft_edges','BEVEL'); mod.width=bev; mod.segments=2
 return x
def cyl(p,n,loc,r,d,ma,verts=32):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d,location=(0,0,0)); x=bpy.context.object; x.name='RM03_'+n; x.location=loc; x.data.materials.append(M[ma]); finish(p,x); return x
def sph(p,n,loc,sc,ma):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=(0,0,0)); x=bpy.context.object; x.name='RM03_'+n; x.location=loc; x.scale=sc; x.data.materials.append(M[ma]); finish(p,x); return x
def tor(p,n,loc,major,minor,ma,rot=(0,0,0)):
 bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=32,minor_segments=8,location=(0,0,0),rotation=rot); x=bpy.context.object; x.name='RM03_'+n; x.location=loc; x.data.materials.append(M[ma]); finish(p,x); return x
def bed():
 p=root('bed_01','bed'); box(p,'headboard',(0,.99,.75),(1.68,.10,1.35),'dark',.035); box(p,'frame',(0,0,.25),(1.78,2.22,.30),'wood',.04); box(p,'mattress',(0,0,.55),(1.68,2.12,.38),'sheet',.09); box(p,'duvet',(0,-.08,.78),(1.73,1.80,.28),'sheet',.12); box(p,'throw',(0,.38,.96),(1.72,.36,.12),'gray',.06)
 for x in (-.48,.42): sph(p,'pillow',(x,.73,1.03),(.42,.27,.14),'sheet')
 box(p,'blanket_fold',(.25,-.65,.90),(.75,.46,.08),'white',.05)
def desk():
 p=root('desk_01','desk'); box(p,'top',(0,0,.78),(1.62,.68,.10),'desk',.035)
 for x in (-.68,.68):
  for y in (-.24,.24): box(p,'leg',(x,y,.39),(.08,.08,.70),'desk',.02)
 box(p,'drawer',(-.35,.12,.62),(.55,.35,.14),'white',.02); box(p,'rear_rail',(0,.27,.47),(1.45,.06,.08),'white',.02); tor(p,'cable_loop',(.48,.27,.30),.16,.025,'black',rot=(math.pi/2,0,0))
def chair():
 p=root('office_chair_01','chair'); box(p,'seat',(0,0,.68),(.58,.56,.14),'white',.10); b=box(p,'back',(0,.20,1.10),(.57,.13,.72),'white',.10); b.rotation_euler[0]=-.12
 for x in (-.37,.37): box(p,'arm',(x,.04,.92),(.08,.40,.08),'black',.03)
 cyl(p,'post',(0,0,.38),.07,.55,'black'); cyl(p,'basehub',(0,0,.10),.13,.08,'black')
 for a in range(5):
  ang=a*2*math.pi/5; x=.30*math.cos(ang); y=.30*math.sin(ang); arm=box(p,'star_base',(x/2,y/2,.10),(.62,.055,.05),'black',.02); arm.rotation_euler[2]=ang; sph(p,'caster',(x,y,.05),(.07,.07,.05),'black')
def rug():
 p=root('rug_round_01','rug'); cyl(p,'black_rug',(0,0,.02),.88,.035,'black'); cyl(p,'white_center',(0,0,.043),.32,.012,'white'); tor(p,'infinity_left',(-.11,0,.058),.13,.035,'black',rot=(0,0,0)); tor(p,'infinity_right',(.11,0,.058),.13,.035,'black',rot=(0,0,0))
def collage():
 p=root('wall_collage','wall_collage');
 for i,(y,z,w,h,c) in enumerate([(-.42,.35,.24,.30,'dark'),(-.08,.42,.20,.26,'white'),(.25,.28,.28,.20,'gray'),(.45,.03,.18,.28,'dark'),(-.33,-.05,.16,.18,'white'),(.02,-.20,.22,.22,'dark'),(.36,-.25,.16,.17,'white'),(-.05,.08,.12,.12,'blue')]): box(p,'card_%02d'%i,(.015,y,z),(.025,w,h),c,.008)
def monitor(asset,w,h):
 p=root(asset,'monitor'); box(p,'bezel',(0,0,0),(w,.07,h),'black',.025); box(p,'screen',(0,-.041,.01),(w-.08,.012,h-.08),'screen',.008); box(p,'stand',(0,.02,-.24),(.07,.07,.42),'black',.015); box(p,'base',(0,.02,-.44),(.34,.20,.05),'black',.02)
def keyboard():
 p=root('keyboard_setup','keyboard'); box(p,'keyboard',(0,0,0),(.82,.28,.055),'black',.025)
 for r in range(3):
  for j in range(10): box(p,'key_%d_%d'%(r,j),(-.31+j*.07,-.085+r*.07,.034),(.05,.045,.012),'white',.006)
 box(p,'mouse',(.48,.03,.04),(.11,.16,.05),'gray',.025)
def storage():
 p=root('storage_foreground','storage'); box(p,'cabinet',(0,0,.54),(.46,1.10,1.02),'white',.04); box(p,'door',(.01,-.56,.56),(.38,.025,.78),'gray',.015); box(p,'bin',(0,.08,.38),(.34,.34,.24),'white',.04); box(p,'handle',(.01,-.59,.56),(.12,.025,.025),'dark',.01)
def lamp():
 p=root('ceiling_lamp','lamp'); cyl(p,'shade',(0,0,0),.20,.08,'white'); cyl(p,'emissive',(0,0,-.05),.14,.015,'lamp'); tor(p,'rim',(0,0,-.08),.18,.018,'dark')
def main():
 bpy.context.window.scene=bpy.data.scenes.get('Room03_Batch') or bpy.context.scene
 bed(); desk(); chair(); rug(); collage(); monitor('monitor_left',.78,.52); monitor('monitor_right',.48,.38); keyboard(); storage(); lamp()
 os.makedirs(os.path.join(OUT,'checkpoints'),exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'checkpoints','furniture.blend'),copy=True)
 roots=[o for o in bpy.context.scene.objects if o.get('asset_id') in ITEMS]; meshes=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.parent and o.parent.get('asset_id') in ITEMS]
 print('FURNITURE_DONE',len(roots),len(meshes),[o.get('asset_id') for o in roots])
if __name__=='__main__': main()
