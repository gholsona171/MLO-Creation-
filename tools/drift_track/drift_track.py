"""The drift track (drift_plan.py) as ONE model, jy_drift_track (Antonio, Nov 29 2026: "connect all those props together as one thing so
we don't hit that ... item limit"): one entity, nothing in it moves or counts as a prop.
  * tyre wall: Rockstar's prop_tyre_wall_01 repeated round the track (their textures stay embedded as shipped), its own three detail
    levels; the close one thinned (THIN) - 37 full copies would be 106k triangles;
  * cones: Rockstar's prop_roadcone01a on the islands (their texture dictionary prop_roadcone: the archetype names it);
  * the islands: a low concrete disc with a red / white kerb, rideable; the track's white edge line; tyre marks (soft, fading out);
  * collision embedded: one block per tyre piece (rubber), the islands' low domes (concrete), a post per cone. The blacktop itself is
    site_col.py's.
Run: blender -b --python drift_track.py     Input ../vanilla/props/*.ydr (prop_extract.ps1)   Output ../site/drift/jy_drift_track.ydr + drift_info.json"""
import bpy, bmesh, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T))
import drift_plan as DP, pave_ground as PG, vanilla_tex as VT
M_ = T.parent; SRC = M_ / 'vanilla' / 'props'; OUT = M_ / 'site' / 'drift'
W = Path(r'C:\Users\anton\Documents\Codex\2026-10-10\our-goal-is-to-build-machine\work'); sys.path.insert(0, str(W))
bad = DP.check(); assert not bad, bad
bpy.ops.wm.read_homefile(use_empty=True)
coll = bpy.data.collections.new('Collection'); bpy.context.scene.collection.children.link(coll)
import v13_kit as K, v13_materials as VM
from mlo_surface import dds
from bl_ext.user_default.sollumz.sollumz_properties import LODLevel, SollumType
from bl_ext.user_default.sollumz.tools.blenderhelper import create_empty_object
from bl_ext.user_default.sollumz.ydr.shader_materials import create_shader
from bl_ext.user_default.sollumz.ybn.collision_materials import create_collision_material_from_index
from bl_ext.user_default.sollumz.tools.boundhelper import convert_objs_to_single_composite
OUT.mkdir(parents=True, exist_ok=True)
for f in OUT.glob('*'):
    if f.is_file(): f.unlink()
NAME, TXD, THIN = 'jy_drift_track', 'prop_roadcone', 0.45
O = Vector((DP.CX, DP.MY, 47.15)); LIFT = 0.03                             # (the blacktop is drawn LIFT over the paving height: pave.py)
gz = lambda x, y: PG.pave_z(x, y) + LIFT
LODS = (LODLevel.HIGH, LODLevel.MEDIUM, LODLevel.LOW)


def colmat(word):
    for i in range(0, 200):
        try: m = create_collision_material_from_index(i)
        except Exception: break
        if word in m.name.upper(): return m
        bpy.data.materials.remove(m)
    raise KeyError(word)


# ---- Rockstar's props: every level's meshes in the prop's own space
def prop(name):
    have = set(bpy.data.objects)
    assert 'FINISHED' in bpy.ops.sollumz.import_assets(directory=str(SRC), files=[{'name': name + '.ydr'}])
    new = [o for o in bpy.data.objects if o not in have]; out = {}
    for o in new:
        if o.type != 'MESH' or o.sollum_type != 'sollumz_drawable_model': continue
        for lv in LODS:
            lod = o.sz_lods.get_lod(lv)
            if lod and lod.mesh and lod.mesh.polygons:
                me = lod.mesh.copy(); me.transform(o.matrix_world); out.setdefault(lv, []).append(me)
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    assert LODLevel.HIGH in out, (name, list(out)); return out


def thin(me, ratio):
    o = bpy.data.objects.new('thin', me); coll.objects.link(o); md = o.modifiers.new('d', 'DECIMATE'); md.ratio = ratio
    md.use_collapse_triangulate = True
    dep = bpy.context.evaluated_depsgraph_get(); r = bpy.data.meshes.new_from_object(o.evaluated_get(dep), preserve_all_data_layers=True, depsgraph=dep)
    bpy.data.objects.remove(o, do_unlink=True); return r


def join(meshes, name):
    obs = []
    for me in meshes: o = bpy.data.objects.new(name, me); coll.objects.link(o); obs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; me = o.data; me.name = name; bpy.data.objects.remove(o, do_unlink=True); return me


tyre, cone = prop('prop_tyre_wall_01'), prop('prop_roadcone01a')
full = sum(len(m.polygons) for m in tyre[LODLevel.HIGH])
tyre[LODLevel.HIGH] = [thin(m, THIN) if len(m.polygons) > 200 else m for m in tyre[LODLevel.HIGH]]
thinned = sum(len(m.polygons) for m in tyre[LODLevel.HIGH])
PL = []                                                                    # (which, matrix)
for x, y, h in DP.tyres():
    a = math.radians(h); ux, uy = math.cos(a) * DP.PIECE / 2, math.sin(a) * DP.PIECE / 2
    z0, z1 = gz(x - ux, y - uy), gz(x + ux, y + uy)
    PL.append((tyre, Matrix.Translation(Vector((x, y, (z0 + z1) / 2 - .02)) - O) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(-math.atan2(z1 - z0, DP.PIECE), 4, 'Y')))
KH = 0.10                                                                  # the islands' height
for k, (x, y) in enumerate(DP.cones()):
    PL.append((cone, Matrix.Translation(Vector((x, y, gz(x, y) + KH - .006)) - O) @ Matrix.Rotation(k * 1.1, 4, 'Z')))
levels = {}
for lv in LODS:
    ms = []
    for src, mat in PL:
        use = src.get(lv) or (src.get(LODLevel.MEDIUM) if lv == LODLevel.LOW else None) or src[LODLevel.HIGH]
        for me in use: c = me.copy(); c.transform(mat); ms.append(c)
    levels[lv] = join(ms, f'{NAME}_props_{lv.name}')

# ---- our own parts: islands, kerbs, the edge line, tyre marks
TEX = OUT / 'tex'; TEX.mkdir(exist_ok=True); VM.TEX = TEX
rng = np.random.default_rng(14)


def noise(n, passes):
    a = rng.normal(0, 1, (n, n)).astype(np.float32)
    for _ in range(passes): a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return a / a.std()


def flat(name, rgb, var):
    px = np.ones((512, 512, 4), np.float32); g = noise(512, 3)
    for c in range(3): px[..., c] = np.clip(rgb[c] * (1 + var * g), 0, 1)
    nrm = np.ones((64, 64, 4), np.float32); nrm[..., :2] = .5
    return VM.material(name, name, px, nrm, np.full((8, 8, 4), .25, np.float32), .2, .15, 25, raw=True)


RED, WHITE, CONC = flat('jy_kerb_red', (.50, .03, .03), .06), flat('jy_kerb_white', (.72, .72, .70), .04), flat('jy_island', (.30, .30, .29), .08)
mk = np.zeros((512, 256, 4), np.float32); mk[..., :3] = .018               # one tyre mark: soft edges, tread streaks, patchy along its run
u = np.abs(np.linspace(-1, 1, 256)); edge = np.clip((1 - u) / .28, 0, 1); rows = noise(512, 2)
streak = 1 - .35 * np.clip(noise(512, 1)[0, :256], 0, 1.5); patch = np.clip(.72 + .22 * noise(512, 24)[:, :1], .25, 1)
mk[..., 3] = np.clip(edge[None, :] * streak[None, :] * patch * (.75 + .08 * rows[:, :256]), 0, 1) * .8
DECAL = create_shader('decal.sps'); DECAL.name = 'jy_tyre_mark'; DECAL['preserve_authored_uv'] = True
nd = DECAL.node_tree.nodes['DiffuseSampler']; nd.image = dds('jy_tyre_mark_d', mk, TEX, False, 'BC3_UNORM'); nd.texture_properties.embedded = True
LINE = create_shader('decal.sps'); LINE.name = 'jy_track_line'; LINE['preserve_authored_uv'] = True
im = bpy.data.images.load(str(VT.path(VT.PAINT['white']))); im.name = 'jy_track_line_d.dds'; im.pack()
nd = LINE.node_tree.nodes['DiffuseSampler']; nd.image = im; nd.texture_properties.embedded = True
MATS = [CONC, RED, WHITE, LINE, DECAL]; CO, RE, WH, LI, DE = range(5)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap 0'); alpha = {}        # alpha: vertex -> fade


def quad(pts, mi, uvs, fade=None):
    vs = [bm.verts.new(Vector(p) - O) for p in pts]; f = bm.faces.new(vs); f.material_index = mi
    for lp, uv in zip(f.loops, uvs): lp[uvl].uv = uv
    if fade:
        for v, a in zip(vs, fade): alpha[v] = a
    return f


def ribbon(line, w, mi, dz, u0, u1, rep, fade=0.0):
    """a strip w wide along line, draped dz over the blacktop; texture u0..u1 across, one repeat every rep m; alpha fades in / out."""
    L = DP.length(line); s = 0.0; n = len(line); nor = []
    for i in range(n):
        a, b = line[max(i - 1, 0)], line[min(i + 1, n - 1)]; d = math.dist(a, b) or 1; nor.append((-(b[1] - a[1]) / d, (b[0] - a[0]) / d))
    P = lambda i, k: (line[i][0] + nor[i][0] * k, line[i][1] + nor[i][1] * k)
    Z = lambda q: (*q, gz(*q) + dz)
    for i in range(n - 1):
        d = math.dist(line[i], line[i + 1]); s1 = s + d
        f = [min(1.0, t / fade, (L - t) / fade) if fade else 1.0 for t in (s, s1)]
        quad([Z(P(i, -w / 2)), Z(P(i, w / 2)), Z(P(i + 1, w / 2)), Z(P(i + 1, -w / 2))][::-1], mi,
             [(u0, s / rep), (u1, s / rep), (u1, s1 / rep), (u0, s1 / rep)][::-1], [f[0], f[0], f[1], f[1]][::-1])
        s = s1


ribbon(DP.open_path(DP.R), .15, LI, .014, *VT.PAINT_UV['line'], 4.0)
k = 0
for m in DP.marks():                                                       # a car's two rear wheels, 1.5 m apart
    for side in (-.75, .75):
        off = []
        for i in range(len(m)):
            a, b = m[max(i - 1, 0)], m[min(i + 1, len(m) - 1)]; d = math.dist(a, b) or 1
            off.append((m[i][0] - (b[1] - a[1]) / d * side, m[i][1] + (b[0] - a[0]) / d * side))
        ribbon(off, .30, DE, .004 + .00015 * k, 0.0, 1.0, 5.0, fade=1.8); k += 1
for c in DP.CIRCLES:                                                       # an island: kerb blocks round a flat top
    N, r0, r1, r2 = 48, DP.ISLAND - .40, DP.ISLAND - .10, DP.ISLAND; z = gz(*c)
    at = lambda r, i, h: (c[0] + r * math.cos(2 * math.pi * i / N), c[1] + r * math.sin(2 * math.pi * i / N), z + h)
    for i in range(N):
        kc = RE if (i // 2) % 2 else WH; t = i * .4
        quad([at(r0, i, KH), at(r1, i, KH), at(r1, i + 1, KH), at(r0, i + 1, KH)], kc, [(t, 0), (t, .3), (t + .4, .3), (t + .4, 0)])
        quad([at(r1, i, KH), at(r2, i, -.05), at(r2, i + 1, -.05), at(r1, i + 1, KH)], kc, [(t, .3), (t, .5), (t + .4, .5), (t + .4, .3)])
        pa, pb = at(r0, i, KH), at(r0, i + 1, KH)
        vs = [bm.verts.new(Vector(q) - O) for q in (pa, pb, (*c, z + KH))]; f = bm.faces.new(vs); f.material_index = CO
        for lp, q in zip(f.loops, (pa, pb, (*c, 0))): lp[uvl].uv = (q[0] / 2, q[1] / 2)
for f in bm.faces:
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
bm.verts.index_update(); fade_i = {v.index: a for v, a in alpha.items()}
own = bpy.data.meshes.new(NAME + '_own'); bm.to_mesh(own); bm.free()
for m in MATS: own.materials.append(m)
for nm in ('Color 1',):
    at_ = own.color_attributes.new(nm, 'BYTE_COLOR', 'CORNER')
    for lp, cd in zip(own.loops, at_.data): cd.color = (1.0, 0.0, 1.0, fade_i.get(lp.vertex_index, 1.0))     # (R natural, G artificial ambient: none)

# ---- the drawable
root = create_empty_object(SollumType.DRAWABLE); root.name = NAME
if not root.users_collection: coll.objects.link(root)


def model(name, meshes):
    o = bpy.data.objects.new(name, meshes[LODLevel.HIGH]); coll.objects.link(o); o.parent = root; o.sollum_type = SollumType.DRAWABLE_MODEL
    for lv, me in meshes.items(): o.sz_lods.get_lod(lv).mesh = me
    o.sz_lods.active_lod_level = LODLevel.HIGH; return o


model(NAME + '_props', levels); model(NAME + '_own', {lv: own for lv in LODS})
dp = root.drawable_properties; dp.lod_dist_high, dp.lod_dist_med, dp.lod_dist_low = 90.0, 180.0, 9998.0

# ---- collision
RUB, CMC = colmat('RUBBER'), colmat('CONCRETE'); cols = []
for (x, y, h), (_, mat) in zip(DP.tyres(), PL):
    b = K.box((-DP.PIECE / 2 - .03, -.45, -.3), (DP.PIECE / 2 + .03, .45, 1.5), RUB, name='col'); b.data.transform(mat); cols.append(b)
for x, y in DP.cones():
    z = gz(x, y) + KH; b = K.box((x - .12, y - .12, z - .05), (x + .12, y + .12, z + .88), RUB, name='col'); b.data.transform(Matrix.Translation(-O)); cols.append(b)
for c in DP.CIRCLES:
    cb = bmesh.new(); z = gz(*c) - LIFT; N = 24
    ring = lambda r, hh: [cb.verts.new(Vector((c[0] + r * math.cos(2 * math.pi * i / N), c[1] + r * math.sin(2 * math.pi * i / N), z + hh)) - O) for i in range(N)]
    a, b = ring(DP.ISLAND + .05, -.05), ring(DP.ISLAND - .15, KH + LIFT); mid = cb.verts.new(Vector((*c, z + KH + LIFT)) - O)
    for i in range(N): j = (i + 1) % N; cb.faces.new([a[i], a[j], b[j], b[i]]); cb.faces.new([b[i], b[j], mid])
    me = bpy.data.meshes.new('col_island'); bmesh.ops.triangulate(cb, faces=cb.faces[:]); cb.to_mesh(me); cb.free(); me.materials.append(CMC)
    o = bpy.data.objects.new('col', me); coll.objects.link(o); cols.append(o)
bound = convert_objs_to_single_composite(cols, SollumType.BOUND_GEOMETRYBVH, 'General (Default)'); bound.parent = root
bpy.ops.object.select_all(action='DESELECT'); root.select_set(True); bpy.context.view_layer.objects.active = root
assert 'FINISHED' in bpy.ops.sollumz.export_assets(directory=str(OUT), use_custom_settings=True, target_formats={'NATIVE'}, target_versions={'GEN8'}, limit_to_selected=True)
pts = [v.co for me in (levels[LODLevel.HIGH], own) for v in me.vertices]
lo, hi = [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]
json.dump({'bb_lo': lo, 'bb_hi': hi, 'origin': list(O), 'txd': TXD}, open(OUT / 'drift_info.json', 'w'), indent=1)
f = OUT / f'{NAME}.ydr'; assert f.exists() and f.stat().st_size > 100000, 'no model written'
if '--save' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'tex' / 'drift.blend'))
print('DRIFT_TRACK_PASS', {'tyre tris': (full, thinned), 'props': {lv.name: len(me.polygons) for lv, me in levels.items()}, 'own faces': len(own.polygons),
                           'collision': len(cols), 'bytes': f.stat().st_size, 'size': [round(b - a, 1) for a, b in zip(lo, hi)]}, flush=True)
