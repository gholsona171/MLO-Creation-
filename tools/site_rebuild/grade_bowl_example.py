"""The site's new ground (the grade): one height field every ground step reads (site_col.py sets the collision to it, terrain.py puts
Rockstar's drawn ground under it, ground.py drapes our ground surface on it), so what you see and what you stand on are one.
  * the PAD (site_plan: the building's roof + deck outline + 2 m apron), grown by PAD_GROW (one 2 m grid cell's diagonal, so every
    collision / ground cell that touches the pad is wholly flat): exactly PAD_Z = the club's floor top minus site_plan.FLOOR_GAP.
    Natural ground can never come through the floor.
  * the arch's two feet: the ground in a LEG_R disc round each foot lies within site_plan.LEG_Z (the blade always buried, never
    floating), and round the disc within a cone of LEG_SLOPE (15 %) of that band: the back foot
    lands 4.6 m from the site's north edge, 0.6 m over the old ground there, so it stands on a low mound.
  * the paved lot (site_plan.LOT, Antonio 2026-11-27: "clear it, flatten it"), PAD_FREE m off the pad: level at PAD_Z behind the
    club's axis (the back apron), and in front of it one PLANE falling straight out from the club's front to the road's own height
    at the driveway's road edge (site_plan.DRIVE): a truck lot's gentle fall (about 3 %), no humps, meeting Marlowe Dr without a step.
  * the paved frontage (site_plan.FRONT off the drive: the lot out to the curb, Antonio 2026-11-29 "no grass") is graded as a bank,
    not on the plane: there the road falls 1.5 m along Vinewood Park Dr, and on the plane the blacktop stood up to 0.9 m over the
    curb (rig gate, 2026-11-29). ground.py still paves it (site_plan.LOT).
  * the grass off the lot (the banks, the seating's old slope): a RAMP, each node blended by its distances to the lot and to the
    outside (z = (1 - t) z_lot + t z_out, t = d_lot / (d_lot + d_out)) between two smooth fields: z_lot = the lot's plane carried
    on (plus the lot's own departure from it, from the nearest lot node: the ring round the pad) and z_out = Rockstar's ground
    carried smoothly in from all round the outline (a membrane over the site held to the ground outside it AND to the EDGE ring).
    It meets the old ground exactly at the outline and climbs evenly (a membrane bank piled its climb into a lip at the outline's corners: 2.9 m
    in 1 m behind the club; nearest-node targets jumped 7.8 m where the nearest outside ground switched sides).
  * the EDGE ring (grass nodes within EDGE m of the outside): held at Rockstar's ground as it is (ground_scan.fill_gaps in a gap).
    A smooth target there sat up to 1.4 m off the real ground beside it on the rim's rock faces and at Marlowe Dr's retaining wall
    (whose gap cells have no up-facing ground at all and were filled from the wall's top), so the outline showed lips; held, the
    seam only keeps the steps Rockstar's own ground has between neighbouring cells.
  * the round road end (road_end.hold): every node within road_end.LOW_BAND m of it lies road_end.LIFT under the road (so no 1 m
    cell reaching under it rises through), and the grass off the lot within END_FREE m of those settles between (Antonio 2026-11-29: the end's round blacktop; the lot's blacktop meets it flush).
  * the street edge (site_plan.STREET): every node within STREET_BAND m of it lies STREET_DROP under the drawn road at the nearest
    point of it, outside the site only as far as a cell of the site reaches (STREET_OUT: further out the road's fall took the level hold 0.2 m off
    Rockstar's ground) (ground.py lifts the blacktop LOT_LIFT = 0.035: 1 cm proud), so the blacktop follows the gutter / the curb's back; the
    lot and frontage within STREET_FREE m of those settle between; the planter's soil bed past its cut line is left out (held with the
    rest it sank 0.5 m and left a hollow under the hedge: gate + rig, 2026-11-29).
  * round the pad (PAD_FREE m, on the lot): a smooth membrane (least squared slope) between the pad, the plane and the ramp, pulled
    lightly (LAMBDA) toward the natural ground's broad trend (a TREND_M m median). The ground under any power pole the site keeps
    stays as it is.
  * the outline's cells on rough ground (edge_lattice; ground_gate EDGE_STEP, 2026-11-30): a 1 m lattice cuts across the rim's rock
    ledges (0.9 m in 0.5 m at 874.6, 412.4), so along the outline it stood up to 0.4 m off the ground just outside. Where it parts
    from Rockstar's ground there by more than SUB_TOL, the cell and the 8 round it are cut into 1/SUB m cells: Rockstar's own height
    on and outside the outline, running into the 1 m lattice SUB_RUN m inside it (and on every edge shared with a plain cell).
    grade_z, ground_col.py and ground.py read the same cells. Off the lot, the street and the road end (they have their own edges).
Rockstar's ground = the lowest up-facing collision per 1 m cell (ground_scan.py, ../site/ground_raw.npz), as it is (a smoothed
copy at the outline left 0.2 m steps against the untouched collision just outside).
Run: py -3 grade.py      Output ../site/grade.npy + grade.json (+ grade.png). grade_z(x, y) reads it (bilinear), Blender too."""
import json, math
import numpy as np
from pathlib import Path
T = Path(__file__).resolve().parent; M = T.parent
PAD_GROW, LAMBDA, TREND_M, POLE_HOLD, LEG_SLOPE = 2.9, 5e-4, 41, 1.5, 0.15
PAD_FREE = 10.0
THIN_TOP = 0.15
EDGE = 1.0
STREET_BAND, STREET_OUT, STREET_DROP, STREET_FREE = 1.5, 1.0, 0.025, 5.0
SUB_TOL, SUB_REACH, SUB_RUN = 0.15, 0.6, 0.75         # edge_lattice
END_FREE = 4.0                                       # the grass round the road end settles this far out


def build():
    import sys; sys.path.insert(0, str(T)); import site_plan as SP
    from scipy import ndimage
    from shapely.geometry import Polygon, Point
    import shapely as V
    G = np.load(M / 'site' / 'ground_raw.npz'); low = G['low']; gx0, gy0, st = G['box'][:3]
    raw = low.copy()
    import ground_scan as GS; raw = GS.fill_gaps(raw)                                # (cells with no up-facing ground: the lowest next to them)
    k = int(G['sub_k']); flat = G['sub'][::k, ::k]; raw = np.where(raw - flat > THIN_TOP, flat, raw)   # (a node on a thin wall's top: the ground beside it)
    trend = ndimage.median_filter(raw, TREND_M, mode='nearest')     # (the outside nodes keep the collision's own heights: no step)
    # nodes = the raw cells' centres (world x0 + 0.5 + i): a 1 m lattice offset by half a metre
    nyy, nxx = raw.shape; xs = gx0 + st * (np.arange(nxx) + .5); ys = gy0 + st * (np.arange(nyy) + .5)
    X, Y = np.meshgrid(xs, ys)
    S = Polygon(SP.SITE); d = SP.derived()
    inside = V.contains_xy(S, X, Y)
    pad = np.zeros_like(inside)
    for p in d['pad']: pad |= V.contains_xy(Polygon(p).buffer(PAD_GROW), X, Y)
    kept_poles = [(x, y) for x, y in SP.kept_poles_on_site()]
    pole = np.zeros_like(inside)
    for x, y in kept_poles: pole |= (X - x) ** 2 + (Y - y) ** 2 <= POLE_HOLD ** 2
    Z = raw.copy(); Z[pad] = SP.PAD_Z
    fr = V.contains_xy(Polygon(SP.FRONT), X, Y) & ~V.contains_xy(Polygon(SP.drive_box()), X, Y)   # (the paved frontage: a bank)
    lotm = V.contains_xy(Polygon(SP.LOT), X, Y) & ~fr
    core = lotm & (ndimage.distance_transform_edt(~pad) > PAD_FREE)
    ex = SP.DRIVE['road_x'] + 0.5; road_z = float(raw[int(SP.DRIVE['yc'] - gy0), int(ex - gx0)])
    d_out, i_out = ndimage.distance_transform_edt(inside, return_indices=True)        # (to the nearest node outside the site)
    edge = inside & (d_out <= EDGE) & ~lotm & ~pad & ~pole                             # (held at Rockstar's ground: Z = raw there)
    bank = inside & ~lotm & ~pad & ~pole & ~edge
    pl = plane(X, Y, SP.ORIGIN, SP.HEADING, SP.PAD_Z, (SP.DRIVE['road_x'], SP.DRIVE['yc']), road_z)
    Z[core] = pl[core]
    d_lot, i_lot = ndimage.distance_transform_edt(~(lotm | pad), return_indices=True)  # (to the nearest lot / pad node)
    z_out = solve(raw.copy(), inside & ~edge, trend); t_ = d_lot / np.maximum(d_lot + d_out, 1e-9)
    def ramp(zl): Z[bank] = ((1 - t_) * (pl + (zl - pl)[tuple(i_lot)]) + t_ * z_out)[bank]
    Zl = Z.copy(); Zl[lotm & ~pad & ~core] = pl[lotm & ~pad & ~core]; ramp(Zl)          # (the ring's plane for a start)
    ring = inside & lotm & ~pad & ~pole & ~core
    Z = solve(Z, ring, trend); ramp(Z); Z = solve(Z, ring, trend); ramp(Z)
    # the arch feet: ground in [LEG_Z] on the LEG_R disc, and round it a cone of LEG_SLOPE out to where the lot already lies
    # inside that band (iterated: nodes outside the cone are held on it and the rest solved again, until none is)
    dl = np.min([np.hypot(X - x, Y - y) for x, y in SP.LEGS], axis=0)
    lo_b = SP.LEG_Z[0] - LEG_SLOPE * np.maximum(dl - SP.LEG_R, 0); hi_b = SP.LEG_Z[1] + LEG_SLOPE * np.maximum(dl - SP.LEG_R, 0)
    held = np.zeros_like(inside)
    for _ in range(40):
        out = ring & ~held & ((Z < lo_b - 1e-4) | (Z > hi_b + 1e-4))
        if not out.any(): break
        held |= out; Z[held] = np.clip(Z[held], lo_b[held], hi_b[held])
        Z = solve(Z, ring & ~held, trend); ramp(Z)
    assert not (ring & ~held & ((Z < lo_b - 1e-3) | (Z > hi_b + 1e-3))).any(), 'arch feet: the cone did not settle'
    for x, y in SP.LEGS:                                                             # (both feet stand where the cone governs)
        j, i = int(round(y - ys[0])), int(round(x - xs[0])); assert ring[j, i] or pad[j, i], f'arch foot {x, y} off the ring round the pad'
    # the round road end (road_end.py): every node within road_end.LOW_BAND m of it LIFT under the road; the grass round that (off
    # the lot, within END_FREE m) settles between by the membrane
    import road_end as RE
    hm, hz = RE.hold(X, Y); hm &= ~pad; Z[hm] = hz[hm]          # (outside the site too: the edge cells reach them)
    near = inside & ~hm & ~pad & ~pole & ~lotm & (ndimage.distance_transform_edt(~hm) <= END_FREE)
    Z = solve(Z, near, trend)
    # the street edge: held to the drawn road (the nodes outside the site too: the edge cells reach them)
    from scipy.spatial import cKDTree
    Q = np.array(SP.STREET); ds, qs = cKDTree(Q[:, :2]).query(np.c_[X.ravel(), Y.ravel()]); ds = ds.reshape(X.shape); zs = Q[qs, 2].reshape(X.shape)
    bed = inside & ~lotm & ~fr & (X > max(q[0] for q in SP.FRONT)) & (Y > 530) & (Y < 560)   # (the planter's soil east of its cut: not ours to lower)
    sm = (ds <= STREET_BAND) & (inside | (ds <= STREET_OUT)) & ~hm & ~pad & ~pole & ~bed; Z[sm] = zs[sm] - STREET_DROP
    free = inside & ~sm & ~hm & ~pad & ~pole & ~bed & (ds <= STREET_BAND + STREET_FREE)
    Z = solve(Z, free, trend)
    np.save(M / 'site' / 'grade.npy', Z); np.save(M / 'site' / 'grade_raw.npy', raw)
    sub, fine = edge_lattice(Z, inside, G['sub'], int(G['sub_k']), xs, ys, (ds > STREET_BAND + 1) & ~ndimage.binary_dilation(hm, iterations=2))
    np.savez_compressed(M / 'site' / 'grade_sub.npz', z=sub, cells=fine, k=int(G['sub_k']))
    info = {'origin': [float(xs[0]), float(ys[0])], 'step': float(st), 'shape': list(Z.shape), 'pad_z': SP.PAD_Z,
            'pad_grow': PAD_GROW, 'pad_free': PAD_FREE, 'edge': EDGE, 'edge_nodes': int(edge.sum()), 'road_z': road_z, 'lambda': LAMBDA, 'trend_m': TREND_M, 'kept_poles': kept_poles, 'leg_z': SP.LEG_Z, 'road_end_nodes': int(hm.sum()), 'fine_cells': int(fine.sum())}
    json.dump(info, open(M / 'site' / 'grade.json', 'w'), indent=1)
    return Z, raw, inside, pad, xs, ys


def edge_lattice(Z, inside, rock, k, xs, ys, free):
    """the outline's fine cells: (heights on the 1/k m nodes, mask of the 1 m cells they govern). rock: Rockstar's ground on those
    nodes (nan = none: the 1 m lattice stays); free: the 1 m nodes off the street and the road end."""
    import site_plan as SP, shapely as V
    from scipy import ndimage
    from shapely.geometry import Polygon
    ny, nx = Z.shape; S = Polygon(SP.SITE); V.prepare(S)
    X, Y = np.meshgrid(xs[0] + np.arange(rock.shape[1]) / k, ys[0] + np.arange(rock.shape[0]) / k)
    i = np.minimum(np.arange(rock.shape[1]) // k, nx - 2); j = np.minimum(np.arange(rock.shape[0]) // k, ny - 2)
    tx = np.arange(rock.shape[1]) / k - i; ty = (np.arange(rock.shape[0]) / k - j)[:, None]
    z00, z10, z01, z11 = Z[j][:, i], Z[j][:, i + 1], Z[j + 1][:, i], Z[j + 1][:, i + 1]
    base = np.where(tx >= ty, z00 + tx * (z10 - z00) + ty * (z11 - z10), z00 + ty * (z01 - z00) + tx * (z11 - z01))
    rim = ndimage.binary_dilation(inside, iterations=2) & ~ndimage.binary_erosion(inside, iterations=3)
    near = np.zeros(rock.shape, bool); near[:-1, :-1] = np.kron(rim[:-1, :-1], np.ones((k, k), bool))
    a, b = np.nonzero(near); p = V.points(X[a, b], Y[a, b]); d = V.distance(p, S.exterior)
    D = np.full(rock.shape, np.inf); D[a, b] = np.where(V.contains(S, p), d, -d)                    # (+ inside, - outside, inf off the rim)
    lot = np.zeros(rock.shape, bool); lot[a, b] = V.contains(Polygon(SP.LOT).buffer(.3), p)
    def cell(m):                                                                                      # (any node of the 1 m cell)
        out = np.zeros((ny - 1, nx - 1), bool); q, r = np.nonzero(m)
        for dq in (0, 1):
            for dr in (0, 1): out[np.clip((q - dq) // k, 0, ny - 2), np.clip((r - dr) // k, 0, nx - 2)] = True
        return out
    ok = free[:-1, :-1] & free[1:, :-1] & free[:-1, 1:] & free[1:, 1:] & ~cell(lot)
    off = np.isfinite(D) & (D <= .01) & (D > -SUB_REACH) & ~np.isnan(rock) & (np.abs(np.nan_to_num(rock) - base) > SUB_TOL)
    fine = ndimage.binary_dilation(cell(off) & ok, np.ones((3, 3))) & ok
    w = np.where(np.isfinite(D), np.clip(1 - np.maximum(np.where(np.isfinite(D), D, 0), 0) / SUB_RUN, 0, 1), 0)
    T_ = np.where(np.isnan(rock), base, base + w * (np.nan_to_num(rock) - base))
    plain = np.kron(~fine, np.ones((k, k), bool)); hold = np.zeros(rock.shape, bool)
    for s in (slice(0, -1), slice(1, None)):
        for t in (slice(0, -1), slice(1, None)): hold[s, t] |= plain
    return np.where(hold, base, T_), fine


def plane(x, y, origin, heading, pad_z, road_xy, road_z):
    """the lot's plane: level at pad_z behind the club's origin line (the club's axis: the pad, the back apron with its bay doors
    and the arch's back foot all on one level), falling straight out in front of it (local -y) to road_z at the driveway's road
    edge (road_xy). One formula for grade.py and site_outline.py (which sizes the grass bank from it)."""
    h = math.radians(heading); fx, fy = math.sin(h), -math.cos(h)                  # the club's front direction (local -y, world)
    ox, oy = origin[:2]; run = (road_xy[0] - ox) * fx + (road_xy[1] - oy) * fy
    return pad_z + (road_z - pad_z) * np.maximum((x - ox) * fx + (y - oy) * fy, 0.0) / run


def solve(Z, free, trend):
    """the membrane: every free node's height from its 4 neighbours (fixed ones as given) and the trend (LAMBDA)."""
    from scipy import sparse
    from scipy.sparse.linalg import spsolve
    Z = Z.copy(); nyy, nxx = Z.shape
    k = -np.ones(Z.shape, int); k[free] = np.arange(int(free.sum())); n = int(free.sum())
    rows, cols, vals = [], [], []; b = LAMBDA * trend[free].astype(float)
    fj, fi = np.nonzero(free)
    diag = np.full(n, LAMBDA)
    for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        j2, i2 = fj + dj, fi + di; ok = (j2 >= 0) & (j2 < nyy) & (i2 >= 0) & (i2 < nxx)
        diag[ok] += 1.0
        nb = np.where(ok, k[np.clip(j2, 0, nyy - 1), np.clip(i2, 0, nxx - 1)], -1)
        f = ok & (nb >= 0)
        rows += list(k[fj[f], fi[f]]); cols += list(nb[f]); vals += [-1.0] * int(f.sum())
        fx = ok & (nb < 0)
        b[k[fj[fx], fi[fx]]] += Z[j2[fx], i2[fx]]                                    # a fixed neighbour (outside / pad / pole)
    A = sparse.csr_matrix((np.r_[diag, vals], (np.r_[np.arange(n), rows], np.r_[np.arange(n), cols])), shape=(n, n))
    Z[free] = spsolve(A, b)
    return Z


_L = {}
def _lattice(name):
    if name not in _L:
        info = json.load(open(M / 'site' / 'grade.json')); _L[name] = (np.load(M / 'site' / f'{name}.npy'), info['origin'], info['step'])
    return _L[name]


def _sub():
    if 'sub' not in _L: q = np.load(M / 'site' / 'grade_sub.npz'); _L['sub'] = (q['z'], q['cells'], int(q['k']))
    return _L['sub']


def fine_cell(i, j):
    """the lattice cell (i, j) (its low corner's node) is cut into 1/k m cells: k, else 0 (edge_lattice)."""
    _, c, k = _sub(); return k if 0 <= j < c.shape[0] and 0 <= i < c.shape[1] and c[j, i] else 0


def fine_at(x, y):
    """fine_cell for the cell a world point lies in."""
    _, (ox, oy), st = _lattice('grade'); return fine_cell(int(math.floor((x - ox) / st)), int(math.floor((y - oy) / st)))


def _bilinear(name, x, y):
    Z, (ox, oy), st = _lattice(name)
    fx, fy = (x - ox) / st, (y - oy) / st
    i, j = int(math.floor(fx)), int(math.floor(fy)); i = min(max(i, 0), Z.shape[1] - 2); j = min(max(j, 0), Z.shape[0] - 2)
    if name == 'grade' and fine_cell(i, j):                                          # (the outline's fine cells: the same triangles, 1/k m)
        Z, _, k = _sub(); fx, fy = fx * k, fy * k
        i = min(max(int(math.floor(fx)), i * k), i * k + k - 1); j = min(max(int(math.floor(fy)), j * k), j * k + k - 1)
    tx, ty = min(max(fx - i, 0.0), 1.0), min(max(fy - j, 0.0), 1.0)
    # each lattice square as two flat triangles split on its (i, j) - (i + 1, j + 1) diagonal: exactly the surface ground_col.py
    # (the collision) and ground.py (the drawn ground) build, so what is planned, drawn and stood on are one (a smooth bilinear
    # read parted from both by up to 0.2 m on the 1:1 banks)
    if tx >= ty: return float(Z[j, i] + tx * (Z[j, i + 1] - Z[j, i]) + ty * (Z[j + 1, i + 1] - Z[j, i + 1]))
    return float(Z[j, i] + ty * (Z[j + 1, i] - Z[j, i]) + tx * (Z[j + 1, i + 1] - Z[j + 1, i]))


def grade_z(x, y):
    """the new ground's height at world (x, y): the 1 m lattice's triangles (_bilinear; Blender-safe: numpy only)."""
    return _bilinear('grade', x, y)


def raw_z(x, y):
    """Rockstar's ground (before the grade) at world (x, y), same lattice and interpolation."""
    return _bilinear('grade_raw', x, y)


def report(Z, raw, inside, pad, xs, ys):
    import sys; sys.path.insert(0, str(T)); import site_plan as SP
    from scipy import ndimage
    from shapely.geometry import Polygon
    import shapely as V
    gy, gx = np.gradient(Z); slope = np.hypot(gx, gy) * 100                         # percent
    X, Y = np.meshgrid(xs, ys)
    edge_d = ndimage.distance_transform_edt(inside)                                 # metres to the outline (inside)
    S = Polygon(SP.SITE)
    pad_in = np.zeros_like(inside)
    for p in SP.derived()['pad']: pad_in |= V.contains_xy(Polygon(p), X, Y)
    padg_d = ndimage.distance_transform_edt(~pad)                                    # metres to the grown pad
    lot = inside & ~pad
    open_lot = lot & (edge_d > 6) & (padg_d > 6)
    dz = (Z - raw)[inside]
    under = raw[pad_in]
    return {'pad_z': SP.PAD_Z, 'floor_top': SP.FLOOR_TOP, 'pad_flat_max_dev': float(np.abs(Z[pad] - SP.PAD_Z).max()),
            'lot_z': [round(float(Z[lot].min()), 2), round(float(Z[lot].max()), 2)],
            'slope_open_lot_pct': {'p50': round(float(np.percentile(slope[open_lot], 50)), 2), 'p95': round(float(np.percentile(slope[open_lot], 95)), 2),
                                   'max': round(float(slope[open_lot].max()), 2)},
            'slope_edge_band_pct': {'p95': round(float(np.percentile(slope[lot & (edge_d <= 6)], 95)), 2), 'max': round(float(slope[lot & (edge_d <= 6)].max()), 2)},
            'slope_round_pad_pct': {'p95': round(float(np.percentile(slope[lot & (padg_d <= 6)], 95)), 2), 'max': round(float(slope[lot & (padg_d <= 6)].max()), 2)},
            'cut_m3': round(float(np.clip(-dz, 0, None).sum())), 'fill_m3': round(float(np.clip(dz, 0, None).sum())),
            'max_cut_m': round(float(-dz.min()), 2), 'max_fill_m': round(float(dz.max()), 2),
            'old_ground_under_pad': [round(float(under.min()), 2), round(float(under.max()), 2)]}


def picture(Z, raw, inside, xs, ys):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    import sys; sys.path.insert(0, str(T)); import site_plan as SP
    fig, ax = plt.subplots(1, 2, figsize=(18, 8))
    ext = [xs[0] - .5, xs[-1] + .5, ys[0] - .5, ys[-1] + .5]
    z0, z1 = float(np.floor(Z[inside].min())), float(np.ceil(Z[inside].max()))
    sx = [q[0] for q in SP.SITE]; sy = [q[1] for q in SP.SITE]
    for a, img, title, cm, lim in ((ax[0], np.where(inside, Z, np.nan), 'new ground z (grade)', 'terrain', (z0, z1)),
                                   (ax[1], np.where(inside, Z - raw, np.nan), 'fill (+) / cut (-) m', 'RdBu_r', (-2.5, 2.5))):
        im = a.imshow(img, origin='lower', extent=ext, cmap=cm, vmin=lim[0], vmax=lim[1]); fig.colorbar(im, ax=a, shrink=.8)
        a.plot(*zip(*(SP.SITE + [SP.SITE[0]])), 'k-', lw=1)
        for p in SP.derived()['pad']: a.plot(*zip(*(p + [p[0]])), 'm-', lw=1)
        bl = SP.derived()['building']; a.plot(*zip(*(bl + [bl[0]])), 'k--', lw=1)
        a.contour(xs, ys, np.where(inside, Z, np.nan), levels=np.arange(z0, z1, 1.0), colors='k', linewidths=.3)
        a.set_title(title); a.set_aspect('equal'); a.set_xlim(min(sx) - 8, max(sx) + 8); a.set_ylim(min(sy) - 8, max(sy) + 8)
    plt.tight_layout(); plt.savefig(M / 'site' / 'grade.png', dpi=80); plt.close()


if __name__ == '__main__':
    Z, raw, inside, pad, xs, ys = build()
    picture(Z, raw, inside, xs, ys)
    print('GRADE_PASS', json.dumps(report(Z, raw, inside, pad, xs, ys)))
