
"""Run inside Blender after QA. Set EXPORT_DIR to an absolute run directory."""
import bpy
import uuid
from pathlib import Path

out = Path(EXPORT_DIR).resolve()  # supplied by caller in Blender Python globals
out.mkdir(parents=True, exist_ok=True)
blend = out / 'room.blend'
glb = out / 'room.glb'
if blend.exists() or glb.exists():
    raise FileExistsError('Refusing to overwrite final deliverables')
scene = bpy.context.scene
roots = [o for o in scene.objects if 'asset_id' in o]
if not roots:
    raise ValueError('No tagged asset roots')
ids = [o['asset_id'] for o in roots]
if any(not isinstance(i, str) or not i for i in ids) or len(ids) != len(set(ids)):
    raise ValueError('Invalid or duplicate asset_id')
object_ids = [o.get('object_id') for o in roots]
if any(not isinstance(i, str) for i in object_ids) or len(object_ids) != len(set(object_ids)):
    raise ValueError('Missing or duplicate object_id')
for object_id in object_ids:
    try:
        uuid.UUID(object_id)
    except ValueError as exc:
        raise ValueError(f'Invalid object_id: {object_id}') from exc
for root in roots:
    if root.parent is not None:
        raise ValueError(f'Asset root must be top-level: {root.name}')
    if not isinstance(root.get('category'), str) or not root.get('category') or 'editable' not in root:
        raise ValueError(f'Missing metadata: {root.name}')
    if not any(o.type == 'MESH' for o in [root, *root.children_recursive]):
        raise ValueError(f'No mesh in asset: {root.name}')
selected = {o for root in roots for o in [root, *root.children_recursive]}
if any(o.type not in {'MESH', 'EMPTY', 'CURVE', 'SURFACE', 'FONT'} for o in selected):
    raise ValueError('Unexpected object type inside asset hierarchy')
if any(o.type in {'MESH', 'CURVE', 'SURFACE', 'FONT'} and o not in selected for o in scene.objects):
    raise ValueError('Untagged geometry remains in scene')
layer = bpy.context.view_layer
if any(o.name not in layer.objects or o.hide_select or not o.visible_get() for o in selected):
    raise ValueError('Asset hierarchy contains inaccessible/hidden objects; resolve before export')
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    raise ValueError('Switch to Object Mode before export')
# Pack existing image resources for portable authoring file.
bpy.ops.file.pack_all()
# Save a copy, preserving the current live file path.
if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(blend), copy=True):
    raise RuntimeError('Blend save failed')
old_selection = list(bpy.context.selected_objects)
old_active = layer.objects.active
try:
    bpy.ops.object.select_all(action='DESELECT')
    for obj in selected:
        obj.select_set(True)
    if 'FINISHED' not in bpy.ops.export_scene.gltf(filepath=str(glb), export_format='GLB', use_active_scene=True, use_selection=True, export_extras=True, export_yup=True, export_cameras=False, export_lights=False, export_animations=False):
        raise RuntimeError('GLB export failed')
finally:
    bpy.ops.object.select_all(action='DESELECT')
    for obj in old_selection:
        if obj.name in layer.objects:
            obj.select_set(True)
    layer.objects.active = old_active
if not glb.is_file() or glb.stat().st_size == 0:
    raise RuntimeError('GLB output missing or empty')
print(f'Saved {blend} and {glb}; asset roots: {len(roots)}')

