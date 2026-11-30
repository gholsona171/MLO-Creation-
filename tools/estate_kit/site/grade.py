"""The estate's new ground: one height field every ground step reads (ground_col.py the collision, ground.py the drawn ground, terrain.py
/ lod_cut.py Rockstar's), so what you see and what you stand on are one. A 1 m lattice (nodes = ground_scan's cell centres).
  * the heights are the approved design's (survey/graded.npz, site_design.py: every piece at its own natural level, 1:3 banks, the hill
    itself against the workshop), sampled at the nodes; at the outline they run into Rockstar's own ground (the collision as it is):
    blended over BLEND m, the EDGE ring (nodes within EDGE m of the outside) held exactly, so the ground meets his without a step.
  * round and under the workshop and the barn (dug into the hill / standing over the drop): the design levels their footprints, but
    the ground stops at their walls (site_plan.HOLES), so the level must not bleed into the land outside: the nodes inside the
    footprint carry the land's own height on from outside (a membrane), and those within CLEAN m outside it take the natural ground
    (the design's smoothing pulled them toward the floor).
  * a terrace (site_design.PAVE) is no lattice at all: grade_z is its level right to its edge (a 1 m lattice sagged there).
  * the workshop's door side (site_plan.APRON): the motor court rises to 8 cm under the floor along that wall over APRON.run m.
  * rim_z: the outline itself carries Rockstar's own collision height (rim.py); ground_mesh.py and terrain.py use it for the vertices on
    the outline, so ours meets his without a step on his rock faces too.
Run: py -3 grade.py      Output ../site/grade.npy + grade_raw.npy + grade.json + ../review/grade.png.   GRADE_PASS + numbers
grade_z(x, y) reads it: each lattice square two flat triangles split on the (i, j) - (i + 1, j + 1) diagonal; Blender-safe."""
import json, math
import numpy as np
from pathlib import Path
T = Path(__file__).resolve().parent; M = T.parent
EDGE, BLEND, CLEAN = 1.0, 2.0, 1.6


def solve(Z, free):
    """the membrane: every free node's height the mean of its 4 neighbours (fixed ones as given)."""
    from scipy import sparse
    from scipy.sparse.linalg import spsolve
    Z = Z.copy(); ny, nx = Z.shape; k = -np.ones(Z.shape, int); n = int(free.sum()); k[free] = np.arange(n)
    fj, fi = np.nonzero(free); rows, cols, vals = [], [], []; b = np.zeros(n); diag = np.zeros(n)
    for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        j2, i2 = np.clip(fj + dj, 0, ny - 1), np.clip(fi + di, 0, nx - 1); nb = k[j2, i2]; diag += 1
        f = nb >= 0; rows += list(k[fj[f], fi[f]]); cols += list(nb[f]); vals += [-1.0] * int(f.sum()); g = ~f; b[k[fj[g], fi[g]]] += Z[j2[g], i2[g]]
    A = sparse.csr_matrix((np.r_[diag, vals], (np.r_[np.arange(n), rows], np.r_[np.arange(n), cols])), shape=(n, n)); Z[free] = spsolve(A, b); return Z


def build():
    import sys; sys.path.insert(0, str(T)); import site_plan as SP, ground_scan as GS, shapely as V
    from scipy import ndimage
    from shapely.geometry import Polygon, LineString
    G = np.load(M / 'site' / 'ground_raw.npz'); raw = GS.fill_gaps(G['low']); gx0, gy0, st = (float(v) for v in G['box'][:3])
    ny, nx = raw.shape; xs = gx0 + st * (np.arange(nx) + .5); ys = gy0 + st * (np.arange(ny) + .5); X, Y = np.meshgrid(xs, ys)
    d = np.load(M / 'survey' / 'graded.npz')
    def samp(a): return ndimage.map_coordinates(a, [(Y - d['ys'][0]) / .5, (X - d['xs'][0]) / .5], order=1, mode='nearest')
    gz, nat = samp(d['G']), samp(d['N'])
    S = Polygon(SP.SITE); inside = V.contains_xy(S, X, Y); d_out = -V.distance(S, V.points(X, Y)) if False else ndimage.distance_transform_edt(inside)
    plan = SP.derived(); fp = {k: Polygon(p) for k, p in plan['footprints'].items()}
    carry = np.zeros_like(inside)
    for k in ('shop', 'barn'):
        dd = V.distance(fp[k], V.points(X, Y)); near = (dd > 0.0) & (dd <= CLEAN); gz[near & inside] = np.minimum(nat, plan['floors'][k] - .08 if k == 'barn' else 1e9)[near & inside]; carry |= dd <= 0.0
    # the terraces are level to their edges: the nodes just outside an edge lie level with it (no cell that touches the paving can sag), except
    # along a retaining wall: there the lattice carries the LOW side's ground on under the paving, and the step is inside the wall
    held = V.MultiLineString(plan['held']); at = lambda a, x, y: float(ndimage.map_coordinates(a, [[(y - d['ys'][0]) / .5], [(x - d['xs'][0]) / .5]], order=1, mode='nearest')[0])
    for n, p, z in plan['pave']:
        P = Polygon(p); bd = P.exterior; gz[V.contains_xy(P, X, Y)] = z; dd = V.distance(bd, V.points(X, Y))
        for j, i in np.argwhere(dd <= 1.7):
            q = V.Point(X[j, i], Y[j, i]); b = bd.interpolate(bd.project(q)); ins = P.contains(q)
            if held.distance(b) > .3: gz[j, i] = z if ins or dd[j, i] <= 1.45 else gz[j, i]
            elif ins and dd[j, i] > 1e-3: k = max(1.1, dd[j, i]) / dd[j, i]; gz[j, i] = at(d['G'], b.x + (b.x - q.x) * k, b.y + (b.y - q.y) * k)
    edge = inside & (d_out <= EDGE); Z = raw.copy()
    w = np.clip((d_out - EDGE) / BLEND, 0, 1); w = w * w * (3 - 2 * w)
    Z[inside] = (raw + w * (gz - raw))[inside]; Z[edge] = raw[edge]
    for j, i in np.argwhere(inside & V.contains_xy(LineString(SP.ROADKERB).buffer(3.2), X, Y)): Z[j, i] += SP.verge(X[j, i], Y[j, i])      # the old exit's verge behind its kerb
    # the workshop's door side
    A = SP.APRON; q = plan['footprints'][A['piece']]; cx = sum(p[0] for p in q) / 4; cy = sum(p[1] for p in q) / 4
    lv = plan['floors'][A['piece']] - A['drop']; side = max(range(4), key=lambda i: (q[i][0] + q[(i + 1) % 4][0]) / 2)   # (the east side: the motor court)
    L = LineString([q[side], q[(side + 1) % 4]]); dl = V.distance(L, V.points(X, Y)); court = V.contains_xy(Polygon(plan['court']).buffer(2.0), X, Y) & inside & ~edge
    t = np.clip((dl - 1.0) / A['run'], 0, 1); up = court & (dl <= 1.0 + A['run']) & (Z < lv)          # (1 m flat: the cells that touch the wall are level)
    ap = up.copy(); Z[up] = (lv + (Z - lv) * t)[up]
    nose = V.contains_xy(Polygon(SP.NOSE).buffer(.15), X, Y) & ~edge & (Z > lv); nose |= court & (dl <= 1.0) & (Z > lv); Z[nose] = lv; ap |= nose
    np.save(M / 'site' / 'grade.npy', Z); np.save(M / 'site' / 'grade_raw.npy', raw)
    face = carry & V.contains_xy(fp[A['piece']], X, Y) & (dl <= 1.6); Z[face] = lv               # (behind the doors' wall: level, so the cells the wall stands on are)
    Z = solve(Z, carry & inside & ~face)
    np.save(M / 'site' / 'grade.npy', Z)
    import struct; (M / 'site' / 'grade_grid.bin').write_bytes(struct.pack('<ddii', float(xs[0]), float(ys[0]), nx, ny) + Z.astype('<f4').tobytes())   # (for site_occl.ps1)
    json.dump({'origin': [float(xs[0]), float(ys[0])], 'step': st, 'shape': list(Z.shape), 'edge_nodes': int(edge.sum()), 'apron_nodes': int(ap.sum())}, open(M / 'site' / 'grade.json', 'w'), indent=1)
    return Z, raw, inside, edge, gz, nat, carry, d_out, X, Y, fp, plan


_L = {}
def _lattice(name):
    if name not in _L:
        info = json.load(open(M / 'site' / 'grade.json')); _L[name] = (np.load(M / 'site' / f'{name}.npy'), info['origin'], info['step'])
    return _L[name]


def _tri(name, x, y):
    Z, (ox, oy), st = _lattice(name); fx, fy = (x - ox) / st, (y - oy) / st
    i, j = int(math.floor(fx)), int(math.floor(fy)); i = min(max(i, 0), Z.shape[1] - 2); j = min(max(j, 0), Z.shape[0] - 2)
    tx, ty = min(max(fx - i, 0.0), 1.0), min(max(fy - j, 0.0), 1.0)
    if tx >= ty: return float(Z[j, i] + tx * (Z[j, i + 1] - Z[j, i]) + ty * (Z[j + 1, i + 1] - Z[j, i + 1]))
    return float(Z[j, i] + ty * (Z[j + 1, i] - Z[j, i]) + tx * (Z[j + 1, i + 1] - Z[j + 1, i]))


_R = None
def rim_z(x, y):
    """(Rockstar's collision height under the nearest point of the outline, the distance to it)"""
    global _R
    if _R is None:
        f = np.load(M / 'site' / 'rim.npz'); P = f['ring']; Q = np.roll(P, -1, 0); L = np.hypot(*(Q - P).T); _R = (f['z'], float(f['step']), P, Q - P, L, np.r_[0, np.cumsum(L)])
    z, st, P, D, L, C = _R; w = np.array((x, y)) - P; t = np.clip((w * D).sum(1) / (L * L), 0, 1); d = np.hypot(*(w - D * t[:, None]).T); i = int(d.argmin())
    s = (C[i] + t[i] * L[i]) / st; k = int(s); u = s - k; n = len(z); return float(z[k % n] * (1 - u) + z[(k + 1) % n] * u), float(d[i])


_P = None
def plate(x, y):
    """the level of the terrace (x, y) is on, or None"""
    global _P
    if _P is None:
        import sys; sys.path.insert(0, str(T)); import site_plan as SP
        _P = [(p, z, min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p), SP.inpoly) for _, p, z in SP.derived()['pave']]
    for p, z, a, b, c, d, f in _P:
        if a <= x <= b and c <= y <= d and f(x, y, p): return z
    return None


def land_z(x, y): return _tri('grade', x, y)                  # the ground beside the terraces (and what lies under their edges)
def grade_z(x, y): z = plate(x, y); return land_z(x, y) if z is None else z
def raw_z(x, y): return _tri('grade_raw', x, y)


if __name__ == '__main__':
    import sys; sys.path.insert(0, str(T)); import site_plan as SP
    Z, raw, inside, edge, gz, nat, carry, d_out, X, Y, fp, plan = build()
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, shapely as V
    from shapely.geometry import Polygon
    core = inside & (d_out > EDGE + BLEND) & ~carry
    off = np.abs(Z - gz); nm = np.abs(raw - nat)
    fig, ax = plt.subplots(1, 2, figsize=(20, 9)); ext = [X[0, 0] - .5, X[0, -1] + .5, Y[0, 0] - .5, Y[-1, 0] + .5]
    for a, img, ti, cm, lim in ((ax[0], np.where(inside, Z, np.nan), 'new ground', 'terrain', (134, 148)), (ax[1], np.where(inside, Z - nat, np.nan), 'fill + / cut -', 'RdBu_r', (-2.5, 2.5))):
        im = a.imshow(img, origin='lower', extent=ext, cmap=cm, vmin=lim[0], vmax=lim[1]); fig.colorbar(im, ax=a, shrink=.7)
        a.contour(X[0], Y[:, 0], np.where(inside, Z, np.nan), levels=np.arange(130, 150, .5), colors='k', linewidths=.3)
        for p in fp.values(): a.plot(*p.exterior.xy, 'k-')
        a.plot(*Polygon(SP.SITE).exterior.xy, 'r-'); a.set_xlim(-1945, -1833); a.set_ylim(2008, 2105); a.set_aspect('equal'); a.set_title(ti)
    fig.savefig(M / 'review' / 'grade.png', dpi=60, bbox_inches='tight')
    pv = {n: float(np.abs(Z[V.contains_xy(Polygon(p).buffer(-1.0), X, Y) & ~carry] - z).max()) for n, p, z in plan['pave']}
    cells = {k: [round(float(v), 2) for v in (Z[(V.distance(p, V.points(X, Y)) > 0) & (V.distance(p, V.points(X, Y)) <= 1.2)].min(), Z[(V.distance(p, V.points(X, Y)) > 0) & (V.distance(p, V.points(X, Y)) <= 1.2)].max())] for k, p in fp.items()}
    print('GRADE_PASS', json.dumps({'nodes': int(inside.sum()), 'edge': int(edge.sum()), 'design_off_core_p95_max': [round(float(np.percentile(off[core], 95)), 2), round(float(off[core].max()), 2)],
          'raw_vs_natural_on_edge_max': round(float(nm[edge].max()), 2), 'paving_off_max': {k: round(v, 3) for k, v in pv.items()}, 'ground_round_buildings': cells,
          'cut_m3': round(float(np.clip(nat - Z, 0, None)[core].sum())), 'fill_m3': round(float(np.clip(Z - nat, 0, None)[core].sum()))}))
