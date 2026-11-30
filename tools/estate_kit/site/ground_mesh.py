"""The estate's ground as triangles, once, for the drawn ground (ground.py) and the collision (ground_col.py). Every lattice square of the
grade is two flat triangles (grade._tri); each is clipped exactly to its region, so what is drawn and what is stood on are one surface.
  regions   STONE  the paved terraces (site_design.PAVE) + the big flags of the garden paths
            LOT    the motor court (site_design.COURT inside the site): tarmac
            NAT    the rest of the site: GRASS (lawn, dry vineyard grass, vine soil on the lower garden) and HILL (the rock and scrub the
                   workshop is dug into, the steep north-west bank); drawn OVERLAP m on under the paving, so no seam can open
            holes (site_plan.holes: the buildings less their walls, pool, spa) have no ground
  drawn at  LIFTS over the grade, coming down to RIM_LIFT at the outline (no lip at the gate).
  colours   vertex colour 2 of the game's 4-layer ground shader: layer 0 = (g 0, b 0), 1 = (0, 1), 2 = (1, 0), 3 = (1, 1).
            GRASS layers: lawn, dry grass, vine soil, dry grass 2. HILL: dry grass (the same: the two meet in it), lush grass, rock, scrub.
            Where GRASS meets HILL both are pure dry grass; at the outline both fade to what Rockstar's land next to them draws.
Run: py -3 ground_mesh.py   Output ../site/ground_mesh.npz (per region: tris, colours; col: tris, materials)      GROUND_MESH_PASS"""
import json, math, sys
import numpy as np
from pathlib import Path
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T)); M = T.parent
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely.prepared import prep
import site_plan as SP, grade as GR
OVERLAP, RIM_LIFT = 0.3, 0.006
COURT_TOP = 140.2                                    # tarmac never above this (the court lies at 139.7 to 139.95)
LIFTS = {'GRASS': 0.02, 'HILL': 0.02, 'LOT': 0.03, 'STONE': 0.04}
COL_REACH = 0.0                                         # (Rockstar's collision is cut along the same outline)
HILL_POLY = Polygon([(-1950, 2048), (-1930, 2047), (-1923.6, 2043.6), (-1924.4, 2021.5), (-1918.5, 2018.6), (-1909, 2015.5), (-1909, 2005), (-1950, 2005)])
FLAG_R, FLAG_STEP = 0.48, 1.15


def ss(a, b, t): t = min(1.0, max(0.0, (t - a) / (b - a))); return t * t * (3 - 2 * t)


def vnoise(x, y, s, seed):
    gx, gy = x / s, y / s; i, j = math.floor(gx), math.floor(gy); u, v = gx - i, gy - j
    h = lambda a, b: ((a * 73856093) ^ (b * 19349663) ^ (seed * 83492791)) % 1000003 / 1000003
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
def fbm(x, y, s, seed): return .62 * vnoise(x, y, s, seed) + .38 * vnoise(x, y, s / 2.3, seed + 7)


def flags():
    import random; r = random.Random(5); out = []
    for pth in SP.PATHS:
        L = LineString(pth); t = 0
        while t < L.length:
            p = L.interpolate(t); n = r.choice((7, 8, 9)); a0 = r.random() * 6.28
            out.append(Polygon([(p.x + r.uniform(-.1, .1) * 0 + FLAG_R * r.uniform(.88, 1.06) * math.cos(a0 + 6.2832 * k / n), p.y + FLAG_R * r.uniform(.88, 1.06) * math.sin(a0 + 6.2832 * k / n)) for k in range(n)]))
            t += FLAG_STEP
    return out


def tris_of(geom):
    if geom.is_empty or geom.area < 1e-5: return []
    out = []
    for g in getattr(geom, 'geoms', [geom]):
        if g.geom_type != 'Polygon' or g.area < 1e-5: continue
        for t in shapely.constrained_delaunay_triangles(g).geoms:
            c = list(t.exterior.coords)[:3]
            ar = (c[1][0] - c[0][0]) * (c[2][1] - c[0][1]) - (c[1][1] - c[0][1]) * (c[2][0] - c[0][0])
            if abs(ar) > 1e-5: out.append(c if ar > 0 else c[::-1])
    return out


def main():
    J = SP.derived(); S = Polygon(SP.SITE); holes = unary_union([Polygon(h) for h in J['holes']])
    stone = unary_union([Polygon(p) for _, p, _ in J['pave']]); court = Polygon(J['court'])
    q = J['footprints']['shop']; e = max(range(4), key=lambda i: q[i][0] + q[(i + 1) % 4][0])            # (the tarmac runs up to the workshop's doors)
    court = unary_union([court, LineString([q[e], q[(e + 1) % 4]]).buffer(1.8, cap_style=2), Polygon(SP.NOSE)]).buffer(.05).buffer(-.05).intersection(S)
    court = max(getattr(court, 'geoms', [court]), key=lambda g: g.area)
    bank = unary_union([box(i / 2, j / 2, i / 2 + .5, j / 2 + .5) for i in range(int(court.bounds[0] * 2) - 1, int(court.bounds[2] * 2) + 1) for j in range(int(court.bounds[1] * 2) - 1, int(court.bounds[3] * 2) + 1)
                        if GR.grade_z(i / 2 + .25, j / 2 + .25) > COURT_TOP]).buffer(.9).buffer(-.6).simplify(.2)      # (the tarmac stops at the foot of the bank)
    court = court.difference(bank); court = max(getattr(court, 'geoms', [court]), key=lambda g: g.area)
    solid = unary_union([stone, court, holes, Polygon(J['hoop']), Polygon(J['pad'])])
    fl = unary_union([f for f in flags() if not solid.intersects(f.buffer(.1)) and S.buffer(-1).contains(f)])
    stone_all = unary_union([stone, fl]).difference(holes).intersection(S); lot = court.difference(stone_all).difference(holes)
    nat = S.difference(holes).difference(stone.buffer(-OVERLAP)).difference(court.buffer(-OVERLAP)).difference(fl.buffer(-.2))
    nat = nat.difference(stone.intersection(shapely.MultiLineString(J['held']).buffer(.5)))                # (along a retaining wall the land ends at the wall's middle: it may stand higher than the terrace)
    wall = Polygon(SP.derived()['wall']); lawn2 = Polygon(J['lawn2']); wild = [Polygon(w) for w in SP.WILD]
    info = json.load(open(M / 'site' / 'grade.json')); ox, oy = info['origin']; Z = np.load(M / 'site' / 'grade.npy')
    from scipy import ndimage
    gy, gx = np.gradient(ndimage.gaussian_filter(Z, .8)); slope = np.hypot(gx, gy)
    # (a building's carried-on ground must not read as a slope beside it)
    steep = ndimage.gaussian_filter((slope > .85).astype(float), 1.2)
    def lat(a, x, y): return float(ndimage.map_coordinates(a, [[y - oy], [x - ox]], order=1, mode='nearest')[0])
    ret = [Polygon(J['lawn2']).buffer(4)]
    def hillness(x, y):
        p = Point(x, y); d = HILL_POLY.exterior.distance(p); d = -d if HILL_POLY.contains(p) else d
        h = 1 - ss(-2.0, 2.0, d)
        if p.x < -1895 and not ret[0].contains(p): h = max(h, ss(.15, .6, lat(steep, x, y)))
        return h
    H = {}
    def hl(x, y):
        k = (round(x, 3), round(y, 3))
        if k not in H: H[k] = hillness(x, y)
        return H[k]
    def col_grass(x, y):
        p = Point(x, y); dw = wall.exterior.distance(p) * (-1 if wall.contains(p) else 1)
        dry = ss(-.5, 1.2, dw)                                                                # outside the wall: the vineyard's dry grass
        for w in wild: dry = max(dry, .85 * (1 - ss(-1.0, 3.0, w.exterior.distance(p) * (-1 if w.contains(p) else 1))))
        dry = max(dry, .45 * ss(.58, .82, fbm(x, y, 17, 3)), ss(.15, .45, hl(x, y)))
        soil = .62 * (1 - ss(-1.5, 2.0, lawn2.exterior.distance(p) * (-1 if lawn2.contains(p) else 1))) * (.75 + .5 * fbm(x, y, 9, 4)) * (1 - dry)
        return soil, dry * (1 - soil * .5)                                                    # (g, b): soil = (1, 0), dry = (0, 1)
    def col_hill(x, y):
        h = hl(x, y); w = ss(.55, .85, h); sl = lat(slope, x, y)
        rock = w * max(ss(.75, 1.25, sl), .75 * ss(.6, .8, fbm(x, y, 13, 8))); lush = w * (1 - rock) * (.55 + .45 * fbm(x, y, 21, 9))
        return rock, lush                                                                     # (g, b): rock = (1, 0), lush = (0, 1)
    out = {k: ([], []) for k in LIFTS}; ctri, cmat = [], []
    colreg = S.buffer(COL_REACH).difference(holes); x0, y0, x1, y1 = colreg.bounds
    plates = [(Polygon(p).difference(holes), z) for _, p, z in J['pave']]; paved = unary_union([p for p, _ in plates])
    REG = [('STONE', p, z) for p, z in plates] + [('STONE', fl.difference(holes).intersection(S), None), ('LOT', lot, None), ('NAT', nat, None)] + [('COL', p, z) for p, z in plates] + [('COL', colreg.difference(paved), None)]
    REG = [(k, g, prep(g), z) for k, g, z in REG]                                             # (kind, outline, prepared, level: a terrace's own, None = the land's)
    E = S.exterior
    def gz(x, y):                                                                             # (on the outline and past it: Rockstar's own height there)
        z, d = GR.rim_z(x, y); return z if d < 0.02 or not SP.on_site(x, y) else GR.land_z(x, y)
    def zl(x, y, k, lv): return lv + LIFTS[k] if lv is not None else gz(x, y) + RIM_LIFT + (LIFTS[k] - RIM_LIFT) * ss(0, 1.0, E.distance(Point(x, y)))
    i0, i1 = int(math.floor(x0 - ox)), int(math.ceil(x1 - ox)); j0, j1 = int(math.floor(y0 - oy)), int(math.ceil(y1 - oy))
    for i in range(i0, i1):
        for j in range(j0, j1):
            a, b = ox + i, oy + j
            for half in (Polygon([(a, b), (a + 1, b), (a + 1, b + 1)]), Polygon([(a, b), (a + 1, b + 1), (a, b + 1)])):
                for reg, shape, pr, lv in REG:
                    if not pr.intersects(half): continue
                    g = half if pr.contains(half) else half.intersection(shape)
                    if E.distance(half) < 1e-6: g = shapely.segmentize(g, 0.125)                       # (the outline's own line follows Rockstar's height every 0.125 m)
                    for t in tris_of(g):
                        cx, cy = sum(p[0] for p in t) / 3, sum(p[1] for p in t) / 3
                        if reg == 'COL':
                            q = Point(cx, cy); ctri.append([(x, y, gz(x, y) if lv is None else lv) for x, y in t])
                            cmat.append('STONE' if stone_all.contains(q) else 'LOT' if lot.contains(q) else 'ROCK' if hl(cx, cy) > .5 and lat(slope, cx, cy) > .9 else 'HILL' if hl(cx, cy) > .5 else 'SOIL' if lawn2.contains(q) else 'GRASS')
                            continue
                        k = reg if reg != 'NAT' else 'HILL' if hl(a + .5, b + .5) > .5 else 'GRASS'
                        if reg == 'LOT': c = [(.45 * ss(.55, .8, fbm(x, y, 23, 1)), .4 * ss(.5, .8, fbm(x, y, 31, 2))) for x, y in t]
                        else: c = [(0, 0)] * 3 if k == 'STONE' else [col_grass(x, y) if k == 'GRASS' else col_hill(x, y) for x, y in t]
                        out[k][0].append([(x, y, zl(x, y, k, lv)) for x, y in t]); out[k][1].append(c)
    # a terrace's own edge where the land beside it lies lower (the last metre before a retaining wall's end): a face down to it, drawn and solid
    for P, lv in [(Polygon(p), z) for _, p, z in J['pave']]:
        ring = shapely.segmentize(shapely.geometry.polygon.orient(P, 1).exterior, .25).coords
        for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
            if min(GR.land_z(x0, y0), GR.land_z(x1, y1)) > lv - .01 or holes.buffer(.2).contains(Point((x0 + x1) / 2, (y0 + y1) / 2)): continue
            L = math.hypot(x1 - x0, y1 - y0); nx, ny = (y1 - y0) / L, -(x1 - x0) / L
            q = [(x0 + nx * o, y0 + ny * o, z) for o, z in ((.002, lv + LIFTS['STONE']), (.006, lv - .6))]; r = [(x1 + nx * o, y1 + ny * o, z) for o, z in ((.002, lv + LIFTS['STONE']), (.006, lv - .6))]
            for t in ([q[0], q[1], r[1]], [q[0], r[1], r[0]]): out['STONE'][0].append(t); out['STONE'][1].append([(0, 0)] * 3); ctri.append([(x, y, min(z, lv)) for x, y, z in t]); cmat.append('STONE')
    save = {}
    for k, (t, c) in out.items(): save[f'{k}_t'] = np.array(t); save[f'{k}_c'] = np.array(c, float)
    np.savez_compressed(M / 'site' / 'ground_mesh.npz', col_t=np.array(ctri), col_m=np.array(cmat), **save)
    area = lambda t: round(float(sum(abs((p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[1][1] - p[0][1]) * (p[2][0] - p[0][0])) / 2 for p in t)))
    print('GROUND_MESH_PASS', {k: (len(t), area(t)) for k, (t, c) in out.items()}, 'collision', len(ctri), {m: cmat.count(m) for m in sorted(set(cmat))},
          'site less holes', round(S.difference(holes).area), 'drawn without overlap', round(stone_all.area + lot.area + S.difference(holes).difference(stone_all).difference(lot).area))


if __name__ == '__main__': main()
