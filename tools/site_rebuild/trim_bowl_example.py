"""Rockstar's drawables cut back where the lot now runs out to the road (Antonio 2026-11-29, on the road end and the drive: "There should be
no grass. Let's just make it all the way open ... delete the stone wall completely"; then, drawing a line on the shot: "end the bushes
and the wall and everything ... right before the asphalt begins", and "make this whole thing into a driveway"). Each listed model
keeps its own placement; our copy (same name) replaces it with faces taken out:
  ch2_04_vbsign02  the Bowl drive's planter along Vinewood Park Dr's north side: everything of it west of X1 (site_plan.FRONT's east
                   line, his line) within Y_SPAN goes - stone walls, hedges, grass, palm bed, edging, overlays - every face crossing
                   the line bisected on it first. The cut ends of its walls and of its (opaque) hedge are closed with a cap in their
                   own material (the convex outline, in the line's plane, of the section's vertices on it), so the planter ends square
                   there. The lot's blacktop (site_outline FRONT) runs from the line to the curve.
  ch2_roadsb_42    Vinewood Park Dr / Marlowe Dr: its curb (im_kerbs03) and the gutter strip at its foot (im_road_edge_002, 0.6 m,
                   nearly flat, but textured like a curb) inside the mouth (site_plan.MOUTH, grown MOUTH_GROW: Marlowe
                   Dr's edge from the drive's south flare to the road end) go, so the lot's blacktop runs flat onto the road's gutter
                   (site_outline.asphalt_edge).
Every LOD level of each model. Textures stay as Rockstar shipped them (Sollumz's import marks them). Blender's Python has no shapely:
site_plan's own pure-Python polygon tests.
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
X1 = max(x for x, _ in SP.FRONT)                 # ch2_04_vbsign02: cut on this line (world x) ...
Y_SPAN = (525.0, 552.0)                          # ... within these y (the planter's end by the road end)
CAPS = [('ch2_04_rsn_mc_wall', 'hc_leaking_conct'), ('rsn_am_hedge_02',)]   # (diffuse names, lower case, prefix): capped groups
NO_CAP = ('rsn_am_hedge_02rsn_am_hedge_02_mipfixed',)                        # (the hedge's alpha fringe: no cap)
CURB = ('im_kerbs03', 'im_road_edge_002')          # the curb and the curb-like gutter strip at its foot
MOUTH_GROW = 0.6
CAP_UV = 2.0                                        # metres per texture repeat on a cap
pos = None
for r in (M_ / 'vanilla' / 'models.tsv').read_text().splitlines():
    a, kind, x, y, z = r.split('\t')
    if a == name and kind == 'trim': pos = Vector((float(x), float(y), float(z)))
assert pos is not None, f'{name}: not in models.tsv as trim'
(OUT / f'{name}.ydr').unlink(missing_ok=True)
in_mouth = lambda x, y: SP.inpoly(x, y, SP.MOUTH) or SP.seg_dist(x, y, SP.MOUTH) <= MOUTH_GROW


def diffuse(mat):
    if mat is None or not mat.node_tree: return ''
    nd = mat.node_tree.nodes.get('DiffuseSampler')
    return (nd.image.name if nd and nd.image else '').lower()


def starts(t, keys): return any(t.startswith(k) for k in keys)


def hull(pts):
    """convex hull (counter-clockwise) of [(u, v, item)] by monotone chain."""
    pts = sorted(pts, key=lambda p: (p[0], p[1])); out = []
    for seq in (pts, pts[::-1]):
        part = []
        for p in seq:
            while len(part) >= 2 and (part[-1][0] - part[-2][0]) * (p[1] - part[-2][1]) - (part[-1][1] - part[-2][1]) * (p[0] - part[-2][0]) <= 0: part.pop()
            part.append(p)
        out += part[:-1]
    return out


bpy.ops.wm.read_homefile(use_empty=True)
assert 'FINISHED' in bpy.ops.sollumz.import_assets(directory=str(SRC), files=[{'name': name + '.ydr'}])
root = next(o for o in bpy.data.objects if o.sollum_type == 'sollumz_drawable' and o.parent is None); root.name = name
gone, capped = 0, 0
for ob in [o for o in root.children_recursive if o.type == 'MESH' and o.sollum_type == 'sollumz_drawable_model']:
    mw = ob.matrix_world; inv = mw.inverted(); inv3 = inv.to_3x3()
    W = lambda co: mw @ co + pos
    for level in LODLevel:
        lod = ob.sz_lods.get_lod(level); me = lod.mesh if lod else None
        if me is None or not me.vertices: continue
        tex = [diffuse(m) for m in me.materials]
        bm = bmesh.new(); bm.from_mesh(me)
        if name == 'ch2_04_vbsign02':
            near = lambda f: all(Y_SPAN[0] < W(v.co).y < Y_SPAN[1] for v in f.verts)
            cut = [f for f in bm.faces if near(f) and min(W(v.co).x for v in f.verts) < X1 < max(W(v.co).x for v in f.verts)]
            if cut:
                geom = list({e for f in cut for e in f.edges}) + cut + list({v for f in cut for v in f.verts})
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=inv @ (Vector((X1, 0, 0)) - pos), plane_no=(inv3 @ Vector((1, 0, 0))).normalized())
            dead = [f for f in bm.faces if near(f) and (sum((W(v.co) for v in f.verts), Vector()) / len(f.verts)).x < X1]
            if dead: bmesh.ops.delete(bm, geom=dead, context='FACES'); gone += len(dead)
            bm.verts.ensure_lookup_table()
            for keys in CAPS:                                             # the cut ends: one cap per group, facing west
                on = {}
                for f in bm.faces:
                    t = tex[f.material_index]
                    if not near(f) or not starts(t, keys) or starts(t, NO_CAP): continue
                    for v in f.verts:
                        if abs(W(v.co).x - X1) < 2e-3: on[v] = f.material_index
                if len(on) < 3: continue
                ring = hull([(W(v.co).y, W(v.co).z, v) for v in on])
                if len(ring) < 3: continue
                cap = bm.faces.new([p[2] for p in ring]); cap.material_index = next(iter(on.values())); cap.normal_update()
                if (mw.to_3x3() @ cap.normal).x > 0: cap.normal_flip()
                for uv in bm.loops.layers.uv.values():                     # (a new face has no mapping and no vertex colour: it drew flat)
                    for lp in cap.loops: w = W(lp.vert.co); lp[uv].uv = (w.y / CAP_UV, -w.z / CAP_UV)
                for lay in list(bm.loops.layers.color.values()) + list(bm.loops.layers.float_color.values()):
                    for lp in cap.loops:
                        c = [q[lay] for q in lp.vert.link_loops if q.face is not cap and q.face.material_index == cap.material_index]
                        if c: lp[lay] = tuple(sum(k[i] for k in c) / len(c) for i in range(4))
                capped += 1
        else:
            dead = [f for f in bm.faces if starts(tex[f.material_index], CURB)
                    and in_mouth(*(sum((W(v.co) for v in f.verts), Vector()) / len(f.verts)).xy)]
            if dead: bmesh.ops.delete(bm, geom=dead, context='FACES'); gone += len(dead)
        bm.to_mesh(me); bm.free()
assert gone, f'{name}: nothing trimmed'
bpy.ops.object.select_all(action='DESELECT'); root.select_set(True); bpy.context.view_layer.objects.active = root
assert 'FINISHED' in bpy.ops.sollumz.export_assets(directory=str(OUT), use_custom_settings=True, target_formats={'NATIVE'}, target_versions={'GEN8'}, limit_to_selected=True)
print('TRIM_PASS', name, gone, 'capped', capped, flush=True)
