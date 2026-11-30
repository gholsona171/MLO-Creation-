"""The site's drawn ground: the whole site (site_plan.SITE) draped over the new grade (grade.grade_z) on a 1 m world grid (the
collision's own cells, ground_col.py; the outline's fine cells, grade.edge_lattice, in their 1/k m cells), each grid cell clipped exactly to the site's outline. Rockstar's own
ground under it is lowered out of sight by terrain.py.
  * GRASS (site_plan.SITE off the paved lot: the banks and the Bowl's old seating slope), LIFT m over the grade: the same 4-layer
    ground shader on the Bowl's own hillside textures (VERGE: the brush grass, the red grass and the dry ground of ch2_04_land07),
    blended by smooth world-space noise. A cell the paved lot's edge crosses gets the grass whole, and the lot's piece over it.
  * BLACKTOP (site_plan.LOT, LOT_LIFT m over the grade; Antonio 2026-11-27 "Build all of it"): the game's 4-layer ground shader
    (terrain_cb_w_4lyr_pxm_spm) on Rockstar's freshly laid tarmac (LAYERS, as the Graveyard yard's blacktop, MLO-Creation
    tools/site_rebuild/pave.py): the new road tarmac as the base, soft broad patches of two other fresh blacktops, which layer shows
    painted into vertex colour 2 from smooth noise in world space so nothing repeats. Height maps flat: no relief, no cracks.
    Vertex colour 1 = (1, 0, 1): G is the artificial night ambient, 0 on Rockstar's ground (a 1 there glows at night).
    The collision under it is TARMAC (site_plan.LOT_MATERIAL, site_col.py).
  * PAINT (lot_plan.paint(): stall lines, the pull-throughs, the show pad's border, arrows, the club's keep-clear boxes): Rockstar's
    crisp car-park markings (decal.sps on im_carparkmarkings01, white and yellow), PAINT_Z over the blacktop, cut into 1 m pieces
    so it follows the ground.
No collision of its own (ground_col.py is the site's collision). Nothing is drawn under the club's walls (its floor
covers that). Drawables: one per 40 m tile (bb_ground_<i>_<j>); their textures in one dictionary, bb_ground.ytd (ytd_build.ps1),
named by every tile as its textureDictionary (site_meta.py). Rockstar's DDS files are copied byte for byte under our names.
Run: blender -b --python ground.py     Output ../site/ground/*.ydr + ground_info.json + tex/compressed/*.dds (for ytd_build.ps1)"""
import bpy, bmesh, sys, json, math, shutil, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T))
import site_plan as SP, grade as GR, concept_v3 as C, lot_plan as LP
M_ = T.parent; OUT = M_ / 'site' / 'ground'; VTEX = M_ / 'tex' / 'vanilla'
W = Path(r'C:\Users\anton\Documents\Codex\2026-10-10\our-goal-is-to-build-machine\work'); sys.path.insert(0, str(W))
bpy.ops.wm.read_homefile(use_empty=True)
coll = bpy.data.collections.new('Collection'); bpy.context.scene.collection.children.link(coll)
import v13_kit as K
from mlo_surface import dds
from bl_ext.user_default.sollumz.ydr.shader_materials import create_shader
if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir(parents=True); TEX = OUT / 'tex'; (TEX / 'compressed').mkdir(parents=True)
CELL, TILE, LIFT, LOT_LIFT, UVS = 1.0, 40.0, 0.02, 0.035, 6.0   # (1 m cells, the collision's own; 6 m per texture repeat)
OFF = json.load(open(T.parent / 'site' / 'grade.json'))['origin'][0] % CELL   # cells ON the grade's lattice (ground_col.py too)
PAINT_Z, PAINT_REP, PAINT_SEG = .015, 4.0, 1.0     # paint over the blacktop; its line strip repeats every 4 m; 1 m pieces
LAYERS = [('cs_rsl_ps_newtarmac_001', 'dc_parking_tarmac_01_n'),                 # 0 base: new road tarmac
          ('tun_tarmac', 'tun_tarmac_n'),                                         # 1 soft patches: the car meet's blacktop
          ('ap1_dc_parking_tarmac_01_dark', 'dc_parking_tarmac_01_n'),            # 2 soft patches: the airport's dark lot tarmac
          ('cs_rsl_ps_newtarmac_001', 'tun_tarmac_n')]                            # 3 (unused corner)
VERGE = [('cs_rsn_tf_bushgrass1a', 'cs_rsn_tf_bushgrass1a_n'),                   # 0 base: the Bowl hillside's brush grass
         ('cs_tf_rsn_redgrass1', 'cs_tf_rsn_redgrass1_n'),                        # 1 broad patches: its red grass
         ('dh_ch02_ground_02', 'dh_ch02_ground_02_n'),                            # 2 broad patches: its dry ground
         ('cs_rsn_tf_bushgrass1a', 'cs_rsn_tf_bushgrass1a_n')]                    # 3 (unused corner)
PAINT_TEX = {'white': 'im_carparkmarkings01_a_bigim_carparkmarkings01_a_big', 'yellow': 'im_carparkmarkings01_bigim_carparkmarkings01_a'}
# where things sit in the markings atlas (measured for the Graveyard yard, MLO-Creation tools/site_rebuild/vanilla_tex.py PAINT_UV)
LINE_U = (852 / 1024, 954 / 1024)                                                 # the line strip's u range (it runs the whole v)
ARROW_UV = (52 / 1024, 215 / 1024, 1 - 532 / 1024, 1 - 1011 / 1024)               # u0, u1, v at the tail, v at the tip
TILE0 = (int(math.floor(min(p[0] for p in SP.SITE) / TILE)), int(math.floor(min(p[1] for p in SP.SITE) / TILE)))   # tile names from the site's SW corner


def copy_tex(src, stem):
    dst = TEX / 'compressed' / f'{stem}.dds'; shutil.copyfile(VTEX / f'{src}.dds', dst)
    im = bpy.data.images.load(str(dst), check_existing=False); im.pack(); return im


def ground_material(name, layers, prefix, bumpiness):
    """the game's 4-layer ground shader with Rockstar's textures (layers: [(diffuse, normal)] x 4), height maps flat."""
    m = create_shader('terrain_cb_w_4lyr_pxm_spm.sps'); m.name = name; m['preserve_authored_uv'] = True
    for k, (dif, nrm) in enumerate(layers):
        for sampler, src, stem in ((f'TextureSampler_layer{k}', dif, f'{prefix}{k}'), (f'BumpSampler_layer{k}', nrm, f'{prefix}{k}_n')):
            im = copy_tex(src, stem); im.colorspace_settings.name = 'sRGB' if sampler.startswith('Texture') else 'Non-Color'
            nd = m.node_tree.nodes[sampler]; nd.image = im; nd.texture_properties.embedded = False
    flat_h = np.full((8, 8, 4), .5, np.float32); flat_h[..., 3] = 1
    for k in range(4):
        nd = m.node_tree.nodes[f'heightMapSamplerLayer{k}']; nd.image = dds('bb_gnd_flat_h', flat_h, TEX, True, 'BC3_UNORM'); nd.texture_properties.embedded = False
    for p, v in {**{f'heightScale{k}': 0.0 for k in range(4)}, **{f'heightBias{k}': 0.0 for k in range(4)}, 'bumpiness': bumpiness,
                 'parallaxSelfShadowAmount': 0.0, 'bumpSelfShadowAmount': .2, 'specularIntensityMult': .02, 'specularFalloffMultSpecMap': 40}.items():
        q = m.node_tree.nodes.get(p); assert q, p; q.set_float(v)
    return m


def paint_material(colour):
    m = create_shader('decal.sps'); m.name = f'BB paint {colour}'; m['preserve_authored_uv'] = True
    im = copy_tex(PAINT_TEX[colour], f'bb_paint_{colour}'); im.colorspace_settings.name = 'sRGB'
    nd = m.node_tree.nodes['DiffuseSampler']; nd.image = im; nd.texture_properties.embedded = False
    q = m.node_tree.nodes.get('specularIntensityMult')
    if q: q.set_float(.1)
    return m


def clip(poly, x0, y0, x1, y1):
    """Sutherland-Hodgman: the polygon clipped to the axis-aligned cell."""
    def edge(pts, inside, cut):
        out = []
        for i in range(len(pts)):
            a, b = pts[i - 1], pts[i]
            if inside(b):
                if not inside(a): out.append(cut(a, b))
                out.append(b)
            elif inside(a): out.append(cut(a, b))
        return out
    lerp_x = lambda xv: (lambda a, b: (xv, a[1] + (b[1] - a[1]) * (xv - a[0]) / (b[0] - a[0])))
    lerp_y = lambda yv: (lambda a, b: (a[0] + (b[0] - a[0]) * (yv - a[1]) / (b[1] - a[1]), yv))
    pts = list(poly)
    for inside, cut in ((lambda p: p[0] >= x0, lerp_x(x0)), (lambda p: p[0] <= x1, lerp_x(x1)),
                        (lambda p: p[1] >= y0, lerp_y(y0)), (lambda p: p[1] <= y1, lerp_y(y1))):
        if not pts: break
        pts = edge(pts, inside, cut)
    return pts


def vnoise(x, y, s, seed):
    gx, gy = x / s, y / s; i, j = math.floor(gx), math.floor(gy); u, v = gx - i, gy - j
    h = lambda a, b: ((a * 73856093) ^ (b * 19349663) ^ (seed * 83492791)) % 1000003 / 1000003
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
def fbm(x, y, s, seed): return .62 * vnoise(x, y, s, seed) + .38 * vnoise(x, y, s / 2.3, seed + 7)
def ss(a, b, t): t = min(1.0, max(0.0, (t - a) / (b - a))); return t * t * (3 - 2 * t)
def blend(x, y):
    """(green, blue) of vertex colour 2: layer 0 = (0, 0), 1 = (0, 1), 2 = (1, 0). Mostly layer 0, soft broad patches of layers 1
    and 2 at most half strength (layer 3 never)."""
    w1 = .5 * ss(.50, .78, fbm(x, y, 29, 1)); w2 = .45 * ss(.52, .80, fbm(x, y, 41, 2))
    return w2, (1 - w2) * w1


LOT = ground_material('BB lot', LAYERS, 'bb_gnd_l', .7); GRASS = ground_material('BB grass', VERGE, 'bb_gnd_g', 1.0)
PAINT = {c: paint_material(c) for c in PAINT_TEX}
MATS = [LOT, GRASS, PAINT['white'], PAINT['yellow']]; MI = {m.name: i for i, m in enumerate(MATS)}
WALL = [SP.W(p)[:2] for p in C.outline(192)]                       # the club's outer wall line (its floor covers what is inside)
def under_walls(pts): return all(SP.inpoly(x, y, WALL) and SP.seg_dist(x, y, WALL) > 0.6 for x, y in pts)
def tkey(x, y): return (int(math.floor(x / TILE)), int(math.floor(y / TILE)))
tiles = {}
def bm_of(key):
    if key not in tiles:
        bm = bmesh.new(); tiles[key] = (bm, bm.loops.layers.uv.new('UVMap'))
    return tiles[key]
def face(key, pts, mi, uvs):
    bm, uvl = bm_of(key)
    f = bm.faces.new([bm.verts.new(Vector(p)) for p in pts]); f.material_index = mi; f.smooth = True
    for lp, uv in zip(f.loops, uvs): lp[uvl].uv = uv


# ---- the ground: every 1 m cell; the grass (the site less the lot) and the blacktop (the lot), each clipped to its outline
def cell_piece(poly, x0, y0, size=CELL):
    vs = []
    for (x, y) in clip(poly, x0, y0, x0 + size, y0 + size):
        if not vs or abs(vs[-1][0] - x) > 1e-5 or abs(vs[-1][1] - y) > 1e-5: vs.append((x, y))
    if len(vs) >= 3 and abs(vs[0][0] - vs[-1][0]) < 1e-5 and abs(vs[0][1] - vs[-1][1]) < 1e-5: vs.pop()
    if len(vs) < 3: return None
    area = 0.5 * sum(vs[k - 1][0] * vs[k][1] - vs[k][0] * vs[k - 1][1] for k in range(len(vs)))
    if abs(area) < 1e-4: return None
    return vs[::-1] if area < 0 else vs


def halves(vs, x0, y0):
    """a cell piece cut on the cell's (x0, y0) - (x0 + 1, y0 + 1) diagonal, where the grade (grade._bilinear) and the collision
    (ground_col.py) fold: [the part with dx >= dy, the part with dx <= dy], each with 3+ corners."""
    out = []
    for sgn in (1, -1):
        f = lambda p: sgn * ((p[0] - x0) - (p[1] - y0))
        pts = []
        for k in range(len(vs)):
            a, b = vs[k - 1], vs[k]; fa, fb = f(a), f(b)
            if (fa >= 0) != (fb >= 0): t = fa / (fa - fb); pts.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            if fb >= 0: pts.append(b)
        clean = []
        for q in pts:
            if not clean or math.dist(clean[-1], q) > 1e-5: clean.append(q)
        if len(clean) > 1 and math.dist(clean[0], clean[-1]) <= 1e-5: clean.pop()
        if len(clean) >= 3 and abs(0.5 * sum(clean[k - 1][0] * clean[k][1] - clean[k][0] * clean[k - 1][1] for k in range(len(clean)))) > 1e-5:
            out.append(clean)
    return out


def triangles(piece, poly):
    """a cell piece as triangles inside poly (constrained Delaunay). Pieces along the outline are concave: as one n-gon they were
    split across the outline, some upside down, and stood over the curb as dark shards (rig, 2026-11-29)."""
    from mathutils.geometry import delaunay_2d_cdt
    if len(piece) == 3: return [piece]
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in piece], [(k, (k + 1) % len(piece)) for k in range(len(piece))], [], 0, 1e-6)
    out = []
    for t in f:
        a, b, c = ((v[k].x, v[k].y) for k in t); ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        mx, my = (a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3
        if abs(ar) > 1e-6 and SP.inpoly(mx, my, piece) and SP.inpoly(mx, my, poly): out.append([a, b, c] if ar > 0 else [a, c, b])
    return out


def lot_whole(x0, y0):
    """the cell lies wholly on the paved lot (no grass needed under it)."""
    return all(SP.on_lot(x, y) for x, y in ((x0, y0), (x0 + CELL, y0), (x0 + CELL, y0 + CELL), (x0, y0 + CELL))) and \
        SP.seg_dist(x0 + CELL / 2, y0 + CELL / 2, SP.LOT) > CELL


def street_cell(x0, y0):
    """a cell the lot's edge crosses at the street: its under-layer is blacktop too (as grass it showed as a hem along the edge and a
    leafy patch by the round end: rig r22)."""
    cx, cy = x0 + CELL / 2, y0 + CELL / 2
    if cx > max(p[0] for p in SP.FRONT): return False
    if not any(SP.on_lot(x, y) for x, y in ((x0, y0), (x0 + CELL, y0), (x0 + CELL, y0 + CELL), (x0, y0 + CELL))) and not (900 < cx < 907 and 520 < cy < 537): return False
    return (900 < cx < 907 and 520 < cy < 537) or any((cx - a) ** 2 + (cy - b) ** 2 < 2.25 for a, b, _ in SP.STREET if b > 485.5)


# ---- the blacktop on the street: it laps the drawn road DRAPE over it, its edge one line (on the 1 m lattice it dipped under the road and came
# up again along Marlowe Dr: a jagged edge, rig 2026-11-30). roadworks.py writes the road's triangles and edge.
DRAPE, RUNUP = 0.02, 0.6
_rt = np.load(M_ / 'site' / 'roadworks' / 'street_tris.npy'); _re = np.load(M_ / 'site' / 'roadworks' / 'street_edge.npy')
_A, _V0, _V1 = _rt[:, 0], _rt[:, 1] - _rt[:, 0], _rt[:, 2] - _rt[:, 0]; _den = _V0[:, 0] * _V1[:, 1] - _V1[:, 0] * _V0[:, 1]; _ok = np.abs(_den) > 1e-9; _dn = np.where(_ok, _den, 1)
STREET_BOX = (_re[:, 0].min() - 1, _re[:, 0].max() + 1, _re[:, 1].min() - 1, _re[:, 1].max() + 1)


def road_z(x, y):
    dx, dy = x - _A[:, 0], y - _A[:, 1]; u = (dx * _V1[:, 1] - _V1[:, 0] * dy) / _dn; w = (_V0[:, 0] * dy - dx * _V0[:, 1]) / _dn
    m = _ok & (u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6); return float((_A[m, 2] + u[m] * _V0[m, 2] + w[m] * _V1[m, 2]).max()) if m.any() else None


def street_dist(x, y): d = np.hypot(_re[:, 0] - x, _re[:, 1] - y); k = int(d.argmin()); return float(d[k]), float(_re[k, 2])
def near_street(x, y, r): return STREET_BOX[0] < x < STREET_BOX[1] and STREET_BOX[2] < y < STREET_BOX[3] and (road_z(x, y) is not None or street_dist(x, y)[0] < r)


def draped(x, y, z):
    """the blacktop's height at (x, y): z off the street, DRAPE over the drawn road on it, running up to that within RUNUP of its edge."""
    r = road_z(x, y)
    if r is not None: return r + DRAPE
    d, ze = street_dist(x, y)
    if d >= RUNUP: return z
    k = 1 - d / RUNUP; k = k * k * (3 - 2 * k); return z + (ze + DRAPE - z) * k


def fine(tri, n=2):
    """a triangle cut n times at its edges' middles."""
    if n == 0: return [tri]
    a, b, c = tri; m = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); ab, bc, ca = m(a, b), m(b, c), m(c, a)
    return [t for s in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)) for t in fine(s, n - 1)]


S = SP.SITE; xs = [p[0] for p in S]; ys = [p[1] for p in S]; cells = {'lot': 0, 'grass': 0}; skipped = 0
for i in range(int(math.floor(min(xs) / CELL)) - 1, int(math.ceil(max(xs) / CELL)) + 1):
    for j in range(int(math.floor(min(ys) / CELL)) - 1, int(math.ceil(max(ys) / CELL)) + 1):
        x0, y0 = i * CELL + OFF, j * CELL + OFF
        for kind, poly, lift, mat in (('grass', S, LIFT, GRASS), ('lot', SP.LOT, LOT_LIFT, LOT)):
            if kind == 'grass' and lot_whole(x0, y0): continue
            whole = cell_piece(poly, x0, y0)
            if whole is None: continue
            if under_walls(whole): skipped += 1; continue
            n = GR.fine_at(x0 + CELL / 2, y0 + CELL / 2) or 1; size = CELL / n
            parts = [(cell_piece(poly, x0 + a * size, y0 + b * size, size), x0 + a * size, y0 + b * size) for a in range(n) for b in range(n)]
            for half in [h_ for vs, xa, ya in parts if vs for h_ in halves(vs, xa, ya)]:      # (each half of a cell is one flat triangle of the grade)
                m_ = LOT if kind == 'grass' and street_cell(x0, y0) else mat
                for tri in triangles(half, poly):
                    tri = [tuple(p) for p in tri]
                    if any(near_street(x, y, RUNUP + CELL) for x, y in tri):
                        c = [sum(p[k] for p in tri) / 3 for k in (0, 1)]
                        if kind == 'grass' and road_z(*c) is not None: continue                        # (nothing under the blacktop on the road)
                        for t in fine(tri): face(tkey(x0, y0), [(x, y, (draped(x, y, GR.grade_z(x, y) + lift) if kind == 'lot' else GR.grade_z(x, y) + lift)) for x, y in t], MI[m_.name], [(x / UVS, y / UVS) for x, y in t])
                        continue
                    face(tkey(x0, y0), [(x, y, GR.grade_z(x, y) + lift) for x, y in tri], MI[m_.name], [(x / UVS, y / UVS) for x, y in tri])
            cells[kind] += 1


# ---- the paint (lot_plan.paint())
def paint_quad(m, cx, cy, L, Wd, ang, uv_of):
    """a painted quad L long (along ang) and Wd wide, cut into PAINT_SEG pieces so it follows the ground; uv_of(s, t) -> (u, v) for
    s along the length (0..1, tail to tip) and t across (0..1)."""
    ca, sa = math.cos(ang), math.sin(ang)
    def P(s, t): return (cx + ca * (s - .5) * L - sa * (t - .5) * Wd, cy + sa * (s - .5) * L + ca * (t - .5) * Wd)
    assert all(SP.on_lot(*P(s, t)) and not under_walls([P(s, t)]) for s in (0, .5, 1) for t in (0, 1)), ('paint off the lot', cx, cy)
    nu = max(1, int(math.ceil(L / PAINT_SEG)))
    for a in range(nu):
        q = [(a / nu, 0), ((a + 1) / nu, 0), ((a + 1) / nu, 1), (a / nu, 1)]
        face(tkey(cx, cy), [(x, y, GR.grade_z(x, y) + LOT_LIFT + PAINT_Z) for x, y in (P(s, t) for s, t in q)], MI[m.name], [uv_of(s, t) for s, t in q])


placed = {'line': 0, 'arrow': 0}
for it in LP.paint():
    if it[0] == 'line':
        _, x0, y0, x1, y1, colour, w = it; L = math.hypot(x1 - x0, y1 - y0)
        paint_quad(PAINT[colour], (x0 + x1) / 2, (y0 + y1) / 2, L, w, math.atan2(y1 - y0, x1 - x0),
                   lambda s, t, L=L: (LINE_U[0] + t * (LINE_U[1] - LINE_U[0]), s * L / PAINT_REP))
    else:
        _, x, y, h, L = it
        paint_quad(PAINT['white'], x, y, L, L * .34, math.radians(h),
                   lambda s, t: (ARROW_UV[0] + t * (ARROW_UV[1] - ARROW_UV[0]), ARROW_UV[2] + s * (ARROW_UV[3] - ARROW_UV[2])))
    placed[it[0]] += 1

# ---- one drawable per tile
info = {}; share = np.zeros(4)
for (ti, tj), (bm, uvl) in sorted(tiles.items()):
    name = f'bb_ground_{ti - TILE0[0]}_{tj - TILE0[1]}'
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name + '_mesh'); bm.to_mesh(me); bm.free()
    for m in MATS: me.materials.append(m)
    used = sorted({p.material_index for p in me.polygons})
    o = bpy.data.objects.new(name + '_mesh', me); coll.objects.link(o)
    vs = [v.co for v in me.vertices]
    origin = Vector(((min(v.x for v in vs) + max(v.x for v in vs)) / 2, (min(v.y for v in vs) + max(v.y for v in vs)) / 2, (min(v.z for v in vs) + max(v.z for v in vs)) / 2))
    me.transform(Matrix.Translation(-origin))
    root, lo, hi = K.new_drawable(name, [o], cols=[], uv=1.0, keep_uv={m.name for m in MATS})
    for ob in root.children_recursive:
        if ob.type != 'MESH' or ob.sollum_type != 'sollumz_drawable_model': continue
        md = ob.data
        for nm in ('Color 1', 'Color 2'):
            if nm not in md.color_attributes: md.color_attributes.new(nm, 'BYTE_COLOR', 'CORNER')
        world = [ob.matrix_world @ v.co + origin for v in md.vertices]
        lot_v = {md.loops[li].vertex_index for p in md.polygons if md.materials[p.material_index].name in (LOT.name, GRASS.name) for li in p.loop_indices}
        c1 = np.ones((len(md.vertices), 4), np.float32)                  # paint: white, full alpha
        c2 = np.zeros((len(md.vertices), 4), np.float32); c2[:, 3] = 1
        for k in lot_v:
            c1[k] = (1.0, 0.0, 1.0, 1.0); g, b = blend(world[k].x, world[k].y); c2[k, 1], c2[k, 2] = g, b
            share[int(g > .5) * 2 + int(b > .5)] += 1
        for nm, c in (('Color 1', c1), ('Color 2', c2)):
            at = md.color_attributes[nm]
            vals = c if at.domain == 'POINT' else c[[lp.vertex_index for lp in md.loops]]
            at.data.foreach_set('color', np.ascontiguousarray(vals, np.float32).ravel())
        for p in md.polygons: p.use_smooth = True
    bpy.ops.object.select_all(action='DESELECT'); root.select_set(True); bpy.context.view_layer.objects.active = root
    assert 'FINISHED' in bpy.ops.sollumz.export_assets(directory=str(OUT), use_custom_settings=True, target_formats={'NATIVE'}, target_versions={'GEN8'}, limit_to_selected=True)
    info[name] = {'origin': list(origin), 'bb_lo': list(lo), 'bb_hi': list(hi), 'faces': len(me.polygons), 'materials': used}
want = {k: sum(1 for it in LP.paint() if it[0] == k) for k in placed}
assert placed == want, (placed, want)
json.dump(info, open(OUT / 'ground_info.json', 'w'), indent=1)
print('GROUND_PASS', len(info), 'tiles', json.dumps(cells), 'cells', skipped, 'cells under the club left out', sum(v['faces'] for v in info.values()), 'triangles;',
      'paint', placed, '; lot layers 0..3 share', [round(float(s), 2) for s in share / max(1, share.sum())], flush=True)
