"""The site cut out of the distance models (LOD / SLOD) that site_clear.py had to leave in place (lod_list.py lists them,
lod_extract.ps1 pulls their dictionaries). Every face of a listed model whose centre lies where site_clear.py clears (the site +
site_plan.CLEAR_MARGIN) is deleted, except
  * ground off the site (in the CLEAR_MARGIN strip: facing up, within GROUND_UP of Rockstar's ground there, grade.raw_z): a land
    SLOD keeps its surface round the site, or far views would show a gap. On the site itself everything goes, ground too: the
    Vinewood Bowl's seat rows, stage floors and car-park tops ARE its old ground (they pass the facing-up test), and the site's
    own drawn ground (ground.py, drawn as far as the land SLOD it replaces: site_meta.LOD_DIST) covers it at every range;
  * the standing power poles (within POLE_R in plan of a kept pole).
The hills' own LODs / SLODs ('land' in lod_targets.tsv) are cut like terrain.py cuts the hills: along the site's outline, everything inside it
taken out, the cut edge on the new grade; so past the detailed hills' range the rough copies end where our ground starts. Any land face left over
the site fails the step.
Models with nothing over the site are left alone; a dictionary is written only when one of its models changed (the others in it go
through unchanged). Textures stay as Rockstar shipped them (Sollumz's import marks them): shared ones in Rockstar's dictionaries, any the dictionary carries inside it
embedded again (forcing them all out leaves those faces untextured).
Run: blender -b --python lod_cut.py -- <dictionary name>       (lod_all.sh runs every dictionary)
Input ../vanilla/lod/<dictionary>.ydd + targets.tsv + ../site/lod_targets.tsv. Output ../site/lodcut/<dictionary>.ydd"""
import bpy, bmesh, sys, math
from pathlib import Path
from mathutils import Vector, Quaternion
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T))
import site_plan as SP, grade as GR
M_ = T.parent; SRC = M_ / 'vanilla' / 'lod'; OUT = M_ / 'site' / 'lodcut'; OUT.mkdir(parents=True, exist_ok=True)
from bl_ext.user_default.sollumz.sollumz_properties import LODLevel
GROUND_UP, POLE_R = 1.0, 0.6
POLES = [(p[0], p[1]) for p in SP.poles() if not p[4]]
def by_pole(x, y): return any(math.hypot(x - px, y - py) <= POLE_R for px, py in POLES)
def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xFFFFFFFF; h = (h + (h << 10)) & 0xFFFFFFFF; h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF; h ^= h >> 11; return (h + (h << 15)) & 0xFFFFFFFF
def hash_of(name):
    n = name.lower().split('.')[0]
    return int(n[5:13], 16) if n.startswith('hash_') else joaat(n)

EDGE = .05
S = SP.SITE; BOX = (min(p[0] for p in S), max(p[0] for p in S), min(p[1] for p in S), max(p[1] for p in S)); CUTS = []
for i in range(len(S)):
    (ax, ay), (bx_, by_) = S[i], S[(i + 1) % len(S)]
    CUTS.append((Vector((ax, ay, 0.0)), Vector((by_ - ay, -(bx_ - ax), 0.0)).normalized(), (min(ax, bx_) - 1, max(ax, bx_) + 1, min(ay, by_) - 1, max(ay, by_) + 1)))
def reaches(P_, box): return min(q.x for q in P_) <= box[1] and max(q.x for q in P_) >= box[0] and min(q.y for q in P_) <= box[3] and max(q.y for q in P_) >= box[2]
def samples(P_):
    """points over a face in plan (its corners' blends)."""
    out = []
    for k in range(1, len(P_) - 1):
        a, b, c = P_[0], P_[k], P_[k + 1]
        for i in range(1, 6):
            for j in range(1, 6 - i): u, v = i / 6, j / 6; q = a * (1 - u - v) + b * u + c * v; out.append((q.x, q.y))
    return out


dname = sys.argv[sys.argv.index('--') + 1]
LAND = set()
place = {}                                                           # drawable hash -> (position, rotation) of its one placement
for r in (M_ / 'site' / 'lod_targets.tsv').read_text().splitlines():
    a, x, y, z, qx, qy, qz, qw, kind = r.split('\t')
    if kind == 'land': LAND.add(hash_of(a))
    place[hash_of(a)] = (Vector((float(x), float(y), float(z))), Quaternion((float(qw), float(qx), float(qy), float(qz))).conjugated())   # (ymap stores the conjugate)
mine = {int(h, 16) for t, d, h in (r.split('\t') for r in (SRC / 'targets.tsv').read_text().splitlines()) if d == dname}
(OUT / f'{dname}.ydd').unlink(missing_ok=True)
bpy.ops.wm.read_homefile(use_empty=True)
assert 'FINISHED' in bpy.ops.sollumz.import_assets(directory=str(SRC), files=[{'name': dname + '.ydd'}])
cut = {}
for dr in [o for o in bpy.data.objects if o.sollum_type == 'sollumz_drawable']:
    h = hash_of(dr.name)
    if h not in mine: continue
    pos, rot = place[h]; n = 0
    for ob in [o for o in dr.children_recursive if o.type == 'MESH' and o.sollum_type == 'sollumz_drawable_model']:
        loc = dr.matrix_world.inverted() @ ob.matrix_world                # model -> drawable frame, then the entity's placement
        W = lambda co: pos + rot @ (loc @ co); r3 = rot.to_matrix() @ loc.to_3x3()
        for level in LODLevel:
            lod = ob.sz_lods.get_lod(level); me = lod.mesh if lod else None
            if me is None or not me.polygons: continue
            bm = bmesh.new(); bm.from_mesh(me); dead = []
            if h in LAND:
                if not any(reaches([W(v.co) for v in f.verts], BOX) for f in bm.faces): bm.free(); continue
                inv = loc.inverted(); ri = rot.conjugated()
                for co, no, bx in CUTS:
                    faces = [f for f in bm.faces if reaches([W(v.co) for v in f.verts], bx)]
                    if not faces: continue
                    geom = list({e for f in faces for e in f.edges}) + faces + list({v for f in faces for v in f.verts})
                    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=inv @ (ri @ (co - pos)), plane_no=(inv.to_3x3() @ (ri @ no)).normalized())
                dead = [f for f in bm.faces if SP.on_site(*W(f.calc_center_median()).xy)]
                if dead:
                    bmesh.ops.delete(bm, geom=dead, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); n += len(dead)
                    for v in bm.verts:
                        w = W(v.co)
                        if SP.seg_dist(w.x, w.y, SP.SITE) <= EDGE: w.z = GR.grade_z(w.x, w.y); v.co = inv @ (ri @ (w - pos))
                    left = [f for f in bm.faces if any(SP.on_site(*q) and SP.seg_dist(*q, SP.SITE) > .3 for q in samples([W(v.co) for v in f.verts]))]
                    assert not left, f'{dr.name}: {len(left)} land faces still over the site'
                    bm.to_mesh(me)
                bm.free(); continue
            for f in bm.faces:
                c = W(f.calc_center_median())
                if not SP.near_site(c.x, c.y) or by_pole(c.x, c.y): continue
                up = (r3 @ f.normal).normalized().z > 0.7
                if up and not SP.on_site(c.x, c.y) and c.z < GR.raw_z(c.x, c.y) + GROUND_UP: continue   # ground round the site
                dead.append(f)
            if dead:
                bmesh.ops.delete(bm, geom=dead, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
                bm.to_mesh(me); n += len(dead)
            bm.free()
    if n: cut[dr.name] = n
print('LOD_CUT_STATS', dname, cut, flush=True)
if not cut: print('LOD_CUT_UNCHANGED', dname, flush=True); sys.exit(0)
root = next(o for o in bpy.data.objects if o.sollum_type == 'sollumz_drawable_dictionary')
bpy.ops.object.select_all(action='DESELECT'); root.select_set(True); bpy.context.view_layer.objects.active = root
assert 'FINISHED' in bpy.ops.sollumz.export_assets(directory=str(OUT), use_custom_settings=True, target_formats={'NATIVE'}, target_versions={'GEN8'}, limit_to_selected=True)
assert (OUT / f'{dname}.ydd').exists(), 'export wrote no .ydd'
print('LOD_CUT_PASS', dname, sum(cut.values()), 'faces in', len(cut), 'models', flush=True)
