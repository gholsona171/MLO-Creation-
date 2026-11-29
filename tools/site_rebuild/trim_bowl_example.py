"""Rockstar's drawables cut back where the lot now runs out to the road (Antonio 2026-11-29, on the road end and the drive: "There should be
no grass. Let's just make it all the way open ... delete the stone wall completely", hedge along the road, picked B of
review/hedge_concepts.png). Each listed model keeps its own placement; our copy (same name) replaces it with faces taken out:
  ch2_04_vbsign02  the Bowl drive's planter along Vinewood Park Dr's north side. Its low stone wall stub west of its first cross wall goes
                   (every wall face whose centre lies west of WALL_X), and so does that cross wall (FIN: it runs north from (910.4,
                   538.9) over the lot, which now lies lower: it floated; rig 2026-11-29), and its grass,
                   edging, palm bed and overlays inside site_plan.FRONT go (bisected on FRONT's east line, x = X1, first): the lot's
                   blacktop (site_outline) runs from there to the curve, with our hedge (roadworks.py) where the stub stood. The wall
                   east of it and the hedges on it stay as Rockstar built them; our hedge's east end closes that wall's west end.
  ch2_roadsb_42    Vinewood Park Dr / Marlowe Dr: its curb (im_kerbs03) inside the drive mouth (site_plan.MOUTH, the drive's road
                   side grown MOUTH_GROW) goes, so the lot's blacktop runs flat onto the road's gutter and asphalt (the drive's road
                   edge is the gutter's: site_outline.asphalt_edge).
Every LOD level of each model. Textures stay as Rockstar shipped them (Sollumz's import marks them).
Run: blender -b --python trim.py -- <model>      (build.sh runs every site_plan.TRIM model)
Input ../vanilla/models/<model>.ydr + its placement (../vanilla/models.tsv, kind 'trim'). Output ../site/trim/<model>.ydr"""
import bpy, bmesh, sys
from pathlib import Path
from mathutils import Vector
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T)); import site_plan as SP
M_ = T.parent; SRC = M_ / 'vanilla' / 'models'; OUT = M_ / 'site' / 'trim'; OUT.mkdir(parents=True, exist_ok=True)
from bl_ext.user_default.sollumz.sollumz_properties import LODLevel
name = sys.argv[sys.argv.index('--') + 1]
assert name in SP.TRIM, f'{name}: not a site_plan.TRIM model'
WALL_X = 910.2                                  # ch2_04_vbsign02: wall faces centred west of this go (the stub's: x <= 909.2; the fin's >= 910.6)
FIN = [(910.2, 538.8), (911.4, 538.8), (913.1, 547.3), (911.6, 547.3)]   # ... and the cross wall's (it stands on the lot, x 910.4-912.9 y 538.9-547)
WALLS = ('ch2_04_rsn_mc_wall', 'hc_leaking_conct')               # (diffuse names, lower case, prefix)
HEDGES = ('rsn_am_hedge',)
CURB = ('im_kerbs03',)
MOUTH_GROW = 0.6
pos = None
for r in (M_ / 'vanilla' / 'models.tsv').read_text().splitlines():
    a, kind, x, y, z = r.split('\t')
    if a == name and kind == 'trim': pos = Vector((float(x), float(y), float(z)))
assert pos is not None, f'{name}: not in models.tsv as trim'
(OUT / f'{name}.ydr').unlink(missing_ok=True)
X1 = max(x for x, _ in SP.FRONT)                 # (Blender's Python has no shapely: site_plan's own pure-Python tests)
in_front = lambda x, y: SP.inpoly(x, y, SP.FRONT)
in_mouth = lambda x, y: SP.inpoly(x, y, SP.MOUTH) or SP.seg_dist(x, y, SP.MOUTH) <= MOUTH_GROW


def diffuse(mat):
    if mat is None or not mat.node_tree: return ''
    nd = mat.node_tree.nodes.get('DiffuseSampler')
    return (nd.image.name if nd and nd.image else '').lower()


def starts(t, keys): return any(t.startswith(k) for k in keys)


bpy.ops.wm.read_homefile(use_empty=True)
assert 'FINISHED' in bpy.ops.sollumz.import_assets(directory=str(SRC), files=[{'name': name + '.ydr'}])
root = next(o for o in bpy.data.objects if o.sollum_type == 'sollumz_drawable' and o.parent is None); root.name = name
gone = 0
for ob in [o for o in root.children_recursive if o.type == 'MESH' and o.sollum_type == 'sollumz_drawable_model']:
    mw = ob.matrix_world; inv = mw.inverted(); inv3 = inv.to_3x3()
    W = lambda co: mw @ co + pos
    for level in LODLevel:
        lod = ob.sz_lods.get_lod(level); me = lod.mesh if lod else None
        if me is None or not me.vertices: continue
        tex = [diffuse(m) for m in me.materials]
        bm = bmesh.new(); bm.from_mesh(me)
        if name == 'ch2_04_vbsign02':
            cut = [f for f in bm.faces if not starts(tex[f.material_index], WALLS + HEDGES)
                   and min(W(v.co).x for v in f.verts) < X1 < max(W(v.co).x for v in f.verts)]
            if cut:
                geom = list({e for f in cut for e in f.edges}) + cut + list({v for f in cut for v in f.verts})
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=inv @ (Vector((X1, 0, 0)) - pos), plane_no=(inv3 @ Vector((1, 0, 0))).normalized())
            dead = []
            for f in bm.faces:
                t = tex[f.material_index]; c = sum((W(v.co) for v in f.verts), Vector()) / len(f.verts)
                if starts(t, HEDGES): continue
                if ((c.x < WALL_X and c.y > 530) or SP.inpoly(c.x, c.y, FIN)) if starts(t, WALLS) else in_front(c.x, c.y): dead.append(f)
        else:
            dead = [f for f in bm.faces if starts(tex[f.material_index], CURB)
                    and in_mouth(*(sum((W(v.co) for v in f.verts), Vector()) / len(f.verts)).xy)]
        if dead: bmesh.ops.delete(bm, geom=dead, context='FACES'); gone += len(dead)
        bm.to_mesh(me); bm.free()
assert gone, f'{name}: nothing trimmed'
bpy.ops.object.select_all(action='DESELECT'); root.select_set(True); bpy.context.view_layer.objects.active = root
assert 'FINISHED' in bpy.ops.sollumz.export_assets(directory=str(OUT), use_custom_settings=True, target_formats={'NATIVE'}, target_versions={'GEN8'}, limit_to_selected=True)
print('TRIM_PASS', name, gone, flush=True)
