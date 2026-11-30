"""The real props (../vanilla/life: life_props.ps1) as Blender collections with their own textures, saved to out/props.blend (render.py links it),
and a labelled contact sheet of them, every one seen from its -y side (the side a heading of 0 turns to the south) slightly from the right
and above, so fronts and pivots are read off the real model, never guessed. out/sheet_<n>.png
Run: blender -b --python propkit.py -- [sheet]"""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector
T = Path(__file__).resolve().parent; V = T.parent / 'vanilla' / 'life'; OUT = T / 'out'; IMG = {}
bpy.ops.wm.read_homefile(use_empty=True); sc = bpy.context.scene
def img(n):
    n = n.lower().removesuffix('.dds')
    if n not in IMG: p = V / 'tex' / f'{n}.dds'; IMG[n] = bpy.data.images.load(str(p)) if p.exists() else None
    return IMG[n]
def simple(m):
    """Sollumz's shader material -> a plain Principled one with the same diffuse (glass / emissive / cutout kept)."""
    sh = (getattr(getattr(m, 'shader_properties', None), 'filename', '') or getattr(getattr(m, 'shader_properties', None), 'name', '') or m.name).lower()
    tex = None
    for nd in m.node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.name.lower().startswith('diffuse'): tex = (img(nd.image.name) if nd.image else None)
    if tex is None:
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image and not nd.name.lower().startswith(('bump', 'spec')): tex = img(nd.image.name) or tex
    k = 'P ' + sh + ' ' + (tex.name if tex else m.name)
    if k in bpy.data.materials: return bpy.data.materials[k]
    n = bpy.data.materials.new(k); n.use_nodes = True; nt = n.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .35 if 'spec' in sh else .55
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = tex; nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if any(s in sh for s in ('cutout', 'decal', 'alpha', 'glass')): nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
        if 'emissive' in sh: nt.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 2.5
    else: b.inputs['Base Color'].default_value = (.3, .3, .3, 1)
    if 'glass' in sh: b.inputs['Alpha'].default_value = .35; b.inputs['Roughness'].default_value = .05
    n['bb_shader'] = sh; return n
COL = {}
for p in sorted(list(V.glob('*.ydr')) + list(V.glob('*.yft'))):
    before = set(bpy.data.objects)
    try: bpy.ops.sollumz.import_assets(directory=str(V), files=[{'name': p.name}])
    except Exception as e: print('IMPORT_FAIL', p.name, str(e)[-200:]); continue
    new = [o for o in bpy.data.objects if o not in before]; c = bpy.data.collections.new(p.stem); sc.collection.children.link(c); n = 0
    bpy.context.view_layer.update()
    for o in new:
        if o.type == 'MESH' and 'BOUND' not in str(o.sollum_type).upper() and len(o.data.polygons) and not o.name.startswith('.'):
            me = o.data; mw = o.matrix_world.copy()
            q = bpy.data.objects.new(p.stem, me.copy()); q.data.transform(mw); n += 1; c.objects.link(q)
            for i, m in enumerate(q.data.materials):
                if m: q.data.materials[i] = simple(m)
    for o in new: bpy.data.objects.remove(o)
    if n: COL[p.stem] = c
    else: print('NO_MESH', p.name)
print('PROPKIT', len(COL))
for i in bpy.data.images:
    if i.filepath: i.filepath = str(Path(bpy.path.abspath(i.filepath)))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'props.blend'))
if 'sheet' in sys.argv:
    for c in COL.values(): sc.collection.children.unlink(c)
    names = sorted(COL); N = 30; sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 1800, 1500; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .37, .4, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.2
    sc.view_settings.view_transform = 'Standard'
    l = bpy.data.lights.new('s', 'SUN'); l.energy = 2.5; lo = bpy.data.objects.new('s', l); sc.collection.objects.link(lo); lo.rotation_euler = (.6, .3, .2)
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 13.2; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    for s in range(0, len(names), N):
        tmp = []
        for i, nm in enumerate(names[s:s + N]):
            pts = [v.co for o in COL[nm].objects for v in o.data.vertices]; lo_ = Vector([min(p[k] for p in pts) for k in range(3)]); hi = Vector([max(p[k] for p in pts) for k in range(3)])
            R = max((hi - lo_).length, .05); f = 1.75 / R; cx, cz = (i % 6) * 2.2, -(i // 6) * 2.2; e = bpy.data.objects.new('e', None); e.instance_type = 'COLLECTION'; e.instance_collection = COL[nm]; sc.collection.objects.link(e)
            import mathutils; M = mathutils.Matrix.Translation((cx, 0, cz)) @ mathutils.Matrix.Rotation(math.radians(18), 4, 'X') @ mathutils.Matrix.Rotation(math.radians(-25), 4, 'Z') @ mathutils.Matrix.Scale(f, 4) @ mathutils.Matrix.Translation(-(lo_ + hi) / 2); e.matrix_world = M; tmp.append(e)
            t = bpy.data.curves.new('t', 'FONT'); t.body = nm; t.size = .13; t.align_x = 'CENTER'; to = bpy.data.objects.new('t', t); sc.collection.objects.link(to); to.location = (cx, -2, cz - 1.06); to.rotation_euler = (math.pi / 2, 0, 0); tmp.append(to)
        co.location = (5.5, -20, -4.4); co.rotation_euler = (math.pi / 2, 0, 0); sc.render.filepath = str(OUT / f'sheet_{s // N}.png'); bpy.ops.render.render(write_still=True)
        for o in tmp: bpy.data.objects.remove(o)
print('SHEETS_DONE')
