"""The road pieces where the club meets Rockstar's streets (Antonio 2026-11-28: "the GTA road does not meet up with the lot properly ...
that road needs to be made into a proper round"; 2026-11-29: "Make it blacktop to curve", then on the road end and the drive: "There
should be no grass ... delete the stone wall completely", a hedge along the road, picked B of review/hedge_concepts.png):
  bb_road_end     Vinewood Park Dr's west arm, cut square by Rockstar at the Bowl's old entrance, given a round end of blacktop only
                  (road_end.py): the arm's own asphalt (im_road_019) on its own mapping and height, from the cut out to the curve, one
                  solid per half of the mapping's mirror line.
  bb_hedge        a clipped hedge (Rockstar's rsn_am_hedge_02) where the Bowl planter's stone wall stub stood (trim.py takes the stub
                  and its cross wall out): from over the west end of the planter's wall, where Rockstar's own hedge starts on it, west
                  along the road to past the curve's north end, HEDGE_H tall and HEDGE_W wide over the lot's blacktop (the grade), a soft chamfered top.
(The drive needs no piece: trim.py takes Rockstar's curb out of its mouth and the lot's blacktop runs onto the asphalt, site_outline.)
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
HEDGE = [(911.7, 538.45), (902.4, 539.35)]         # its centre line, east (over the west end of Rockstar's wall, y 538.0-538.9 at x 911) to west
HEDGE_W, HEDGE_H, HEDGE_CH, HEDGE_UV = 1.2, 1.25, 0.18, 1.5   # width, height over the grade, top chamfer, texture repeat (m)
SKIRT = 0.3                     # sides go this far under the lowest surface they stand on
STEP = 0.25
BURY = 0.10                     # the end's asphalt: its bottom this far under its top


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


def hedge():
    """sections every STEP m along HEDGE (the grade read under each section's middle), each a chamfered box profile; closed by end caps.
    UVs: sides run along the length / height, the top along the length / across (HEDGE_UV m per repeat)."""
    (ax, ay), (bx, by) = HEDGE[0], HEDGE[-1]; L = math.hypot(bx - ax, by - ay); d = np.array([bx - ax, by - ay]) / L; n = np.array([-d[1], d[0]])
    w, c = HEDGE_W / 2, HEDGE_CH
    prof = [(-w, None), (-w, HEDGE_H - c), (-w + c, HEDGE_H), (w - c, HEDGE_H), (w, HEDGE_H - c), (w, None)]    # (across, up; None: bottom)
    ts = np.linspace(0, L, int(math.ceil(L / STEP)) + 1); vs, fs, uvs = [], [], []
    g = [GR.grade_z(*(np.array([ax, ay]) + t * d)) for t in ts]; zb = min(min(GR.grade_z(*(np.array([ax, ay]) + t * d + s_ * w * n)) for s_ in (-1, 1)) for t in ts) - SKIRT
    for t, gz in zip(ts, g):
        o = np.array([ax, ay]) + t * d
        for u, h in prof: q = o + u * n; vs.append((float(q[0]), float(q[1]), zb if h is None else gz + h))
    k = len(prof); acc = np.r_[0, np.cumsum([math.hypot(prof[i + 1][0] - prof[i][0], (-SKIRT if prof[i + 1][1] is None else prof[i + 1][1]) - (-SKIRT if prof[i][1] is None else prof[i][1])) for i in range(k - 1)])]
    for i in range(len(ts) - 1):
        for j in range(k - 1):
            a0, a1, b0, b1 = i * k + j, i * k + j + 1, (i + 1) * k + j, (i + 1) * k + j + 1
            fs.append((a0, b0, b1, a1))
            uvs.append([(ts[i] / HEDGE_UV, -acc[j] / HEDGE_UV), (ts[i + 1] / HEDGE_UV, -acc[j] / HEDGE_UV),
                        (ts[i + 1] / HEDGE_UV, -acc[j + 1] / HEDGE_UV), (ts[i] / HEDGE_UV, -acc[j + 1] / HEDGE_UV)])
        a0, a1, b0, b1 = i * k + k - 1, i * k, (i + 1) * k + k - 1, (i + 1) * k            # the bottom
        fs.append((a0, b0, b1, a1)); uvs.append([(0, 0), (1, 0), (1, 1), (0, 1)])
    last = (len(ts) - 1) * k
    for cap in (list(range(k)), [last + j for j in range(k)][::-1]):                        # the two ends
        fs.append(tuple(cap)); uvs.append([((vs[v][0] * n[0] + vs[v][1] * n[1]) / HEDGE_UV, -vs[v][2] / HEDGE_UV) for v in cap])
    V = np.array(vs)
    if sum(np.dot(V[f[0]], np.cross(V[f[i]], V[f[i + 1]])) for f in fs for i in range(1, len(f) - 1)) < 0:     # (outward faces)
        fs = [tuple(reversed(f)) for f in fs]; uvs = [list(reversed(u)) for u in uvs]
    return [{'mat': 'hedge', 'col': 'BUSHES', 'verts': vs, 'faces': fs, 'uvs': uvs}], {'length_m': round(L, 2), 'grade_z': [round(min(g), 2), round(max(g), 2)]}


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
    col = {'hedge': '#2a7a2a', 'asphalt': '#444'}
    for name, parts in pieces.items():
        for p in parts:
            for fc in p['faces']:
                xy = np.array([p['verts'][i][:2] for i in fc]); ax.fill(xy[:, 0], xy[:, 1], color=col[p['mat']], alpha=.35, lw=0)
    ax.plot(*RE.mirror_line().T, 'y--', lw=1)
    ax.set_xlim(888, 918); ax.set_ylim(482, 542); ax.set_aspect('equal'); ax.set_title('roadworks: round end asphalt (grey), hedge (green)')
    f.savefig(M / 'review' / 'roadworks.png', dpi=110); plt.close(f)


def main():
    OUT.mkdir(parents=True, exist_ok=True); out, pieces, rep = {}, {}, {}
    for name, fn in (('bb_road_end', road_end), ('bb_hedge', hedge)):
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
