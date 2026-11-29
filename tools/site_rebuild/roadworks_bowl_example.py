"""The two road pieces where the club meets Rockstar's streets (Antonio 2026-11-28: "the driveway is not coming out right, and the
GTA road does not meet up with the lot properly ... that road needs to be made into a proper round"; 2026-11-29 on the first round
end: "It's not circular, it looks messy, it looks jagged. Look in the game for a good example and copy it over"):
  bb_drive_apron  a concrete driveway apron over the drive mouth (y DRIVE yc +- APRON_HALF): from our blacktop (x APRON_X0) over the
                  back-of-sidewalk lip (0.2 m over our asphalt) and the sloped sidewalk down to Marlowe Dr (x APRON_X1). Each row's
                  top is the least concave (cap) profile over what is drawn there + LIFT: no lip, no step, flush at both ends.
                  Sidewalk concrete (lot_build WALK).
  bb_road_end     Vinewood Park Dr's west arm, cut square by Rockstar at the Bowl's old entrance, given a round end of blacktop only
                  (road_end.py; Antonio 2026-11-29: "Make it blacktop to curve", no curb, no grass): the arm's own asphalt
                  (im_road_019) on its own mapping and height, from the cut out to the curve, one solid per half of the mapping's
                  mirror line.
Each piece is closed solids (top, sides down under everything, bottom). Writes ../site/roadworks/roadworks.json
{name: {pos, parts: [{mat, col, verts (local to pos), faces, uvs (per face corner, GTA v; none: box projected)}]}} for lot_build.py
and ../review/roadworks.png.  Run: python roadworks.py  ->  ROADWORKS_PASS {...}"""
import json, math, sys
import numpy as np
from pathlib import Path
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import split
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T))
import site_plan as SP, grade as GR, road_end as RE
M = T.parent; OUT = M / 'site' / 'roadworks'
LIFT = 0.05                     # top over every drawn surface it covers (at 2 cm the sidewalk flickered through from 20 m: rig, 2026-11-29)
APRON_X0, APRON_X1, APRON_HALF = 905.0, 911.0, 10.5      # (the drive's 6.5 m half width + its 4 m flares)
SKIRT = 0.3                     # sides go this far under the lowest surface they stand on
STEP = 0.25
BURY = 0.10                     # the end's asphalt: its bottom this far under its top


def need(x, y):
    """what the apron's top must clear at (x, y): drawn road and (inside the site) our ground."""
    d = RE.drawn(x, y)
    z = [GR.grade_z(x, y)] if (d is None or Polygon(SP.SITE).contains(Point(x, y))) else []      # (a gap between the two: the grade)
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
    """a closed solid over poly: its plan cut into STEP squares, each piece triangulated on its own outline (constrained Delaunay,
    so the outline's edges are the triangles' edges: an unconstrained one skipped some and left cracks), top at ztop, sides down
    from the plan's outline to a flat bottom at the lowest zlow - SKIRT. -> verts, faces, the top's vertex count (first n verts)."""
    import shapely
    x0, y0, x1, y1 = poly.bounds; key = {}; pts = []; tris = []
    def at(p):
        k = (round(p[0], 6), round(p[1], 6))
        if k not in key: key[k] = len(pts); pts.append(k)
        return key[k]
    for gx in np.arange(math.floor(x0 / STEP) * STEP, x1, STEP):
        for gy in np.arange(math.floor(y0 / STEP) * STEP, y1, STEP):
            piece = poly.intersection(box(gx, gy, gx + STEP, gy + STEP))
            for g in getattr(piece, 'geoms', [piece]):
                if g.geom_type != 'Polygon' or g.area < 1e-8: continue
                for t in shapely.constrained_delaunay_triangles(g).geoms:
                    a, b, c = [at(p) for p in list(t.exterior.coords)[:3]]
                    if len({a, b, c}) < 3: continue
                    if (pts[b][0] - pts[a][0]) * (pts[c][1] - pts[a][1]) - (pts[b][1] - pts[a][1]) * (pts[c][0] - pts[a][0]) < 0: b, c = c, b
                    tris.append((a, b, c))
    n = len(pts); top = [ztop(x, y) for x, y in pts]; zb = min(zlow(x, y) for x, y in pts) - SKIRT
    vs = [(x, y, z) for (x, y), z in zip(pts, top)] + [(x, y, zb) for x, y in pts]
    fs = [t for t in tris] + [(n + a, n + c, n + b) for a, b, c in tris]
    edges = {(t[i], t[(i + 1) % 3]) for t in tris for i in range(3)}
    fs += [(a, n + a, n + b, b) for a, b in edges if (b, a) not in edges]          # the outline: interior on the edge's left
    return vs, fs, n


def apron():
    yc = SP.derived()['drive']['yc']; poly = box(APRON_X0, yc - APRON_HALF, APRON_X1, yc + APRON_HALF)
    xs = np.arange(APRON_X0, APRON_X1 + 1e-9, .025); rows = {}
    def row(y):
        k = round(y, 3)
        if k not in rows:
            z = np.array([need(x, y) for x in xs]); rows[k] = cap(xs, z)
        return rows[k]
    def ztop(x, y): return float(np.interp(x, xs, row(y)))
    def zlow(x, y):
        d = RE.drawn(x, y); return min(GR.grade_z(x, y), d if d is not None else 1e9)
    vs, fs, n = solid(poly, ztop, zlow)
    worst = min(z - need(x, y) for x, y, z in vs[:n])
    assert worst > -0.005, f'bb_drive_apron: top under a drawn surface by {-worst:.3f} m'
    return [{'mat': 'walk', 'col': 'CONCRETE', 'verts': vs, 'faces': fs}], {'area': round(poly.area, 1), 'clear_min': round(-worst, 3)}


def road_end():
    """the asphalt from the cut to the curve, less the drawn road, one solid per half of the arm's mirrored mapping."""
    P, s = RE.face(); zf = np.array([RE.surface(*p) for p in P])
    area = RE.paved().difference(RE.road_poly()).buffer(0)
    halves = split(area, LineString(RE.mirror_line())) if area.geom_type == 'Polygon' else area
    (cs, cn), _, _ = RE.asphalt_uv(); parts, a_area = [], 0.0
    for h in getattr(halves, 'geoms', [halves]):
        if h.area < 0.05: continue
        c = h.representative_point(); X = np.array([c.x, c.y, 1.0]); coef = cs if (X @ cs)[0] >= (X @ cn)[0] else cn
        vs, fs, n = solid(h.simplify(0.005), lambda x, y: RE.surface(x, y), lambda x, y: RE.surface(x, y) - BURY)
        uvs = [[tuple(np.array([vs[i][0], vs[i][1], 1.0]) @ coef) for i in f] for f in fs]
        parts.append({'mat': 'asphalt', 'col': 'TARMAC', 'verts': vs, 'faces': fs, 'uvs': uvs}); a_area += h.area
    return parts, {'asphalt_m2': round(a_area, 1), 'curve_m': round(float(s[-1]), 2), 'radius': round(RE.circle()[1], 2),
                   'edge_z': [round(float(zf.min()), 2), round(float(zf.max()), 2)]}


def closed(name, p):
    """every edge of the part is shared by exactly two faces, run opposite ways (closed, consistently wound), enclosing volume."""
    from collections import Counter
    e = Counter((f[i], f[(i + 1) % len(f)]) for f in p['faces'] for i in range(len(f)))
    bad = [k for k, c in e.items() if c != 1 or e.get(k[::-1]) != 1]
    assert not bad, f'{name} {p["mat"]}: {len(bad)} open or doubled edges, e.g. {bad[:3]}'
    v = np.array(p['verts']); vol = sum(np.dot(v[f[0]], np.cross(v[f[i]], v[f[i + 1]])) for f in p['faces'] for i in range(1, len(f) - 1)) / 6
    assert abs(vol) > 1e-4, f'{name} {p["mat"]}: no volume'


def picture(pieces):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    f, ax = plt.subplots(figsize=(8, 10))
    for t in RE.road_up(): ax.fill(t[:, 0], t[:, 1], color='#bbb', lw=0)
    sx, sy = Polygon(SP.SITE).exterior.xy; ax.plot(sx, sy, 'g-', lw=1); lx, ly = Polygon(SP.LOT).exterior.xy; ax.plot(lx, ly, 'k-', lw=1)
    col = {'walk': '#c9b', 'asphalt': '#444'}
    for name, parts in pieces.items():
        for p in parts:
            for fc in p['faces']:
                xy = np.array([p['verts'][i][:2] for i in fc]); ax.fill(xy[:, 0], xy[:, 1], color=col[p['mat']], alpha=.35, lw=0)
    ax.plot(*RE.mirror_line().T, 'y--', lw=1)
    ax.set_xlim(888, 918); ax.set_ylim(482, 542); ax.set_aspect('equal'); ax.set_title('roadworks: apron (pink), round end asphalt (grey)')
    f.savefig(M / 'review' / 'roadworks.png', dpi=110); plt.close(f)


def main():
    OUT.mkdir(parents=True, exist_ok=True); out, pieces, rep = {}, {}, {}
    for name, fn in (('bb_drive_apron', apron), ('bb_road_end', road_end)):
        parts, r = fn(); allv = [v for p in parts for v in p['verts']]
        for p in parts: closed(name, p)
        lo = [min(v[k] for v in allv) for k in range(3)]; hi = [max(v[k] for v in allv) for k in range(3)]
        pos = [round((lo[0] + hi[0]) / 2, 3), round((lo[1] + hi[1]) / 2, 3), round(lo[2], 3)]
        out[name] = {'pos': pos, 'parts': [dict(p, verts=[[x - pos[0], y - pos[1], z - pos[2]] for x, y, z in p['verts']]) for p in parts]}
        pieces[name] = parts; rep[name] = dict(r, parts=len(parts), faces=sum(len(p['faces']) for p in parts))
    json.dump(out, open(OUT / 'roadworks.json', 'w'))
    picture(pieces)
    print('ROADWORKS_PASS', json.dumps(rep))


if __name__ == '__main__': main()
