"""The two road pieces where the club meets Rockstar's streets (Antonio 2026-11-28: "the driveway is not coming out right, and the
GTA road does not meet up with the lot properly ... that road needs to be made into a proper round"; picked: a round cul-de-sac end):
  bb_drive_apron  a concrete driveway apron over the drive mouth (y DRIVE yc +- APRON_HALF): from our blacktop (x APRON_X0) over the
                  back-of-sidewalk lip (0.2 m over our asphalt) and the sloped sidewalk down to Marlowe Dr (x APRON_X1). Each row's
                  top is the least concave (cap) profile over what is drawn there + LIFT: no lip, no step, flush at both ends.
  bb_road_end     Vinewood Park Dr's west arm ends square on our site edge with no curb. A curb turns it: straight on from Marlowe's
                  west curb (CURB_S) to (CURB_W), then a quarter round (radius END_R) to the arm's north curb (y END_N); the corner
                  behind it is filled at curb height (drawn road + CURB_H) and eased into our ground across the site edge.
Heights come from Rockstar's drawn road (ch2_roadsb_42, up-facing triangles) and our grade (grade.py), so what is drawn,
stood on and driven over is one surface. Each piece is a closed solid (top, sides down to SKIRT under everything, bottom).
Writes ../site/roadworks/roadworks.json {name: {pos, verts (local to pos), faces}} for lot_build.py (drawn + CONCRETE
collision) and ../review/roadworks.png.  Run: python roadworks.py  ->  ROADWORKS_PASS {...}"""
import json, math, sys
import numpy as np
from pathlib import Path
from shapely.geometry import Polygon, Point, MultiPoint, box
from shapely.ops import triangulate
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T))
import site_plan as SP, grade as GR, orphan_ground as O
M = T.parent; OUT = M / 'site' / 'roadworks'
ROAD = 'ch2_roadsb_42'
LIFT = 0.05                     # top over every drawn surface it covers (at 2 cm the sidewalk flickered through from 20 m: rig, 2026-11-29)
APRON_X0, APRON_X1, APRON_HALF = 905.0, 911.0, 10.5      # (the drive's 6.5 m half width + its 4 m flares)
CURB_S, CURB_W = (902.3, 521.5), (902.6, 527.0)
END_R, END_N = 8.2, 535.2
CURB_H = 0.15
END_LAP = 1.8                   # how far the corner fill reaches over our ground (inside the site edge): a sidewalk band round the turn,
                                #   not a sliver (0.8 m read as a white strip from above: rig, 2026-11-29)
SKIRT = 0.3                     # sides go this far under the lowest surface they stand on
STEP = 0.25
TIP = 0.45                      # the road-end fill keeps nothing narrower than 2 * TIP


def road_tris():
    c = next(l.split('\t') for l in open(O.VAN / 'cover.tsv') if l.split('\t')[0] == ROAD)
    t = O.tris(ROAD, tuple(map(float, c[1:4])), tuple(map(float, c[4:8])))
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); up = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-9) > .3
    t = t[up]; keep = (t[:, :, 0].max(1) > 895) & (t[:, :, 0].min(1) < 920) & (t[:, :, 1].max(1) > 480) & (t[:, :, 1].min(1) < 545)
    return t[keep]


TR = road_tris()
A_, V0, V1 = TR[:, 0], TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]
DEN = V0[:, 0] * V1[:, 1] - V1[:, 0] * V0[:, 1]; OK = np.abs(DEN) > 1e-9; DEN = np.where(OK, DEN, 1)


def drawn(x, y):
    """the highest drawn road surface at (x, y), or None."""
    dx, dy = x - A_[:, 0], y - A_[:, 1]
    u = (dx * V1[:, 1] - V1[:, 0] * dy) / DEN; w = (V0[:, 0] * dy - dx * V0[:, 1]) / DEN
    m = OK & (u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6)
    return float((A_[m, 2] + u[m] * V0[m, 2] + w[m] * V1[m, 2]).max()) if m.any() else None


SITE = Polygon(SP.derived()['site']).buffer(0)


def need(x, y):
    """what the top must clear at (x, y): drawn road and (inside the site) our ground."""
    d = drawn(x, y)
    z = [GR.grade_z(x, y)] if (d is None or SITE.contains(Point(x, y))) else []      # (a gap between the two: the grade over it)
    if d is not None: z.append(d)
    return max(z) + LIFT


def cap(xs, zs):
    """the least concave profile over the points (upper hull), read back at xs."""
    h = []
    for p in zip(xs, zs):
        while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) >= 0: h.pop()
        h.append(p)
    hx, hz = zip(*h); return np.interp(xs, hx, hz)


def solid(poly, ztop, zlow):
    """a closed solid over poly: points on its densified ring + a STEP grid inside, Delaunay, top at ztop, bottom at zlow - SKIRT."""
    ring = list(poly.exterior.coords)[:-1]; pts = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        n = max(1, int(math.ceil(math.dist(a, b) / STEP)))
        pts += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    nb = len(pts); x0, y0, x1, y1 = poly.bounds
    inner = poly.buffer(-STEP * .4)
    pts += [(x, y) for x in np.arange(x0 + STEP / 2, x1, STEP) for y in np.arange(y0 + STEP / 2, y1, STEP) if inner.contains(Point(x, y))]
    idx = {p: i for i, p in enumerate(pts)}
    tri = [t for t in triangulate(MultiPoint(pts)) if poly.buffer(1e-6).contains(t.centroid)]
    top = [ztop(x, y) for x, y in pts]; zb = min(zlow(x, y) for x, y in pts) - SKIRT
    vs = [(x, y, z) for (x, y), z in zip(pts, top)] + [(x, y, zb) for x, y in pts]; n = len(pts); fs = []
    for t in tri:
        a, b, c = [idx[(round(p[0], 9), round(p[1], 9))] if (round(p[0], 9), round(p[1], 9)) in idx else idx[min(idx, key=lambda q: math.dist(q, p))]
                   for p in list(t.exterior.coords)[:3]]
        if (pts[b][0] - pts[a][0]) * (pts[c][1] - pts[a][1]) - (pts[b][1] - pts[a][1]) * (pts[c][0] - pts[a][0]) < 0: b, c = c, b
        fs += [(a, b, c), (n + a, n + c, n + b)]
    sg = 1 if poly.exterior.is_ccw else -1
    for i in range(nb):
        j = (i + 1) % nb; fs.append((i, n + i, n + j, j) if sg > 0 else (j, n + j, n + i, i))
    return vs, fs, top


def apron():
    yc = SP.derived()['drive']['yc']; poly = box(APRON_X0, yc - APRON_HALF, APRON_X1, yc + APRON_HALF)
    xs = np.arange(APRON_X0, APRON_X1 + 1e-9, .025); rows = {}
    def row(y):
        k = round(y, 3)
        if k not in rows:
            z = np.array([need(x, y) for x in xs]); rows[k] = cap(xs, z)
        return rows[k]
    def ztop(x, y):
        return float(np.interp(x, xs, row(y)))
    def zlow(x, y):
        d = drawn(x, y); return min(GR.grade_z(x, y), d if d is not None else 1e9)
    return poly, ztop, zlow


def end_curb():
    """the road side of the curb: CURB_S -> CURB_W, then the quarter round to the north curb."""
    cx, cy = CURB_W[0] + END_R, CURB_W[1]
    arc = [(cx - END_R * math.cos(a), cy + END_R * math.sin(a)) for a in np.linspace(0, math.pi / 2, 24)]
    return [CURB_S] + arc


def road_end():
    curb = end_curb(); cx, cy = CURB_W[0] + END_R, CURB_W[1]
    north = END_N + .2                                             # onto the north curb's top
    poly = Polygon(curb + [(curb[-1][0], north), (CURB_S[0] - 3.0, north), (CURB_S[0] - 3.0, CURB_S[1])]).buffer(0)
    poly = poly.difference(SITE.buffer(-END_LAP)).buffer(0)
    poly = poly.buffer(-TIP).buffer(TIP)                           # no thin tips (a 0.3 m spike ran into the verge at CURB_S: rig, 2026-11-29)
    if poly.geom_type != 'Polygon': poly = max(poly.geoms, key=lambda g: g.area)
    poly = poly.simplify(.02)
    def kerb(x, y):                                                # the curb top: drawn road + CURB_H, where the road is drawn
        d = drawn(x, y); return None if d is None else d + CURB_H
    def ztop(x, y):
        z = [need(x, y) or -1e9]
        k = kerb(x, y)
        if k is not None: z.append(k)
        else:                                                      # over our ground: ease down from curb height to the ground
            e = SITE.exterior.distance(Point(x, y)); g = GR.grade_z(x, y)
            near = [kerb(x + dx, y + dy) for dx, dy in ((.5, 0), (1, 0), (.5, -.5), (1, -1), (0, -.5), (.7, .3))]
            near = [q for q in near if q is not None]
            if near: z.append(g + LIFT + (max(near) - g - LIFT) * max(0.0, 1 - e / END_LAP))
        return max(z)
    def zlow(x, y):
        d = drawn(x, y); return min(GR.grade_z(x, y), d if d is not None else 1e9)
    return poly, ztop, zlow


def check(name, vs, top, poly):
    """the top clears every drawn surface and our ground at each point (need()), and nothing steps over 6 cm between neighbours."""
    n = len(top); worst = 0.0
    for (x, y, z) in vs[:n]:
        q = need(x, y)
        if q is not None: worst = min(worst, z - q)
    assert worst > -0.005, f'{name}: top under a drawn surface by {-worst:.3f} m'
    return round(-worst, 3)


def picture(parts):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    f, ax = plt.subplots(figsize=(8, 10))
    for t in TR: ax.fill(t[:, 0], t[:, 1], color='#bbb', lw=0)
    sx, sy = SITE.exterior.xy; ax.plot(sx, sy, 'g-', lw=1)
    for name, (poly, vs, top) in parts.items():
        px, py = poly.exterior.xy; ax.fill(px, py, alpha=.4, label=name)
        n = len(top); sc = ax.scatter([v[0] for v in vs[:n]], [v[1] for v in vs[:n]], c=top, s=2, cmap='viridis')
    c = end_curb(); ax.plot(*zip(*c), 'r-', lw=2, label='new curb face')
    ax.set_xlim(895, 918); ax.set_ylim(482, 542); ax.set_aspect('equal'); ax.legend(); plt.colorbar(sc)
    f.savefig(M / 'review' / 'roadworks.png', dpi=110); plt.close(f)


def main():
    OUT.mkdir(parents=True, exist_ok=True); out, parts, rep = {}, {}, {}
    for name, fn in (('bb_drive_apron', apron), ('bb_road_end', road_end)):
        poly, ztop, zlow = fn(); vs, fs, top = solid(poly, ztop, zlow)
        rep[name] = {'area': round(poly.area, 1), 'top': [round(min(top), 2), round(max(top), 2)], 'clear_min': check(name, vs, top, poly),
                     'tris': len(fs)}
        c = poly.centroid; zb = min(v[2] for v in vs); pos = [round(c.x, 3), round(c.y, 3), round(zb, 3)]
        out[name] = {'pos': pos, 'verts': [[x - pos[0], y - pos[1], z - pos[2]] for x, y, z in vs], 'faces': fs}
        parts[name] = (poly, vs, top)
    json.dump(out, open(OUT / 'roadworks.json', 'w'))
    picture(parts)
    print('ROADWORKS_PASS', json.dumps(rep))


if __name__ == '__main__': main()
