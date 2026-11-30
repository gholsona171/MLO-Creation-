"""The estate's site as data: every site step reads its outlines from here (the layout itself is site_design.py's; nobody else invents it).
  SITE       ../site_outline.json (site_outline.py). On it all of Rockstar's collision and drawn ground goes and our own is there.
  BUILDINGS  the footprints our own buildings stand on (site_design.poly_of: house, barn, shop, gate); ground and collision leave them
             out (HOLES: the footprint less HOLE_IN, so the ground runs under the wall), the pool and the spa too (HOLES, less 0).
  COURT      tarmac (the motor court inside the site), PAVE stone, HOOP the court's slab, PATHS the flag paths, LAWN2 the vine lawn.
  Power line the service drop to the winery goes (pole, its insulator on the winery wall, the cable model); the line along the road stays.
Run as a script (CPython, needs shapely): check() and ../site/site_plan.json (world polygons + floors for PowerShell / Blender).
Importable anywhere (Blender too): the import itself needs no shapely."""
import json, math, re
from pathlib import Path
M = Path(__file__).resolve().parents[1]
SJ = json.load(open(M / 'site.json'))
ORIGIN = (SJ['x'], SJ['y'], SJ['z'])
SITE = [tuple(p) for p in json.load(open(M / 'site_outline.json'))['site']] if (M / 'site_outline.json').exists() else []
EMPTY = 'vc_empty'
CLEAR_MARGIN = 2.0                                    # vanilla entities this close outside the site go too
ROAD_CLEAR = 2.0
EDGE_RING = 0.5
HOLE_IN = {'house': 0.25, 'barn': 0.25, 'shop': 0.25, 'gate': 0.25}   # the ground runs this far under a building's outer wall
TERRAIN_RX = re.compile(r'^(hei_)?(cs|ch)\d_[0-9a-z]+_(\w*(land\d*\w*|beach|trail|glue_\d+|creek_\d+|retain)|vinetrck_?\d+|vineland\d+)$', re.I)   # drawn ground
TRIM_RX = re.compile(r'^(hei_)?ch1_09b_(vnld01_dec|td_\d+\w?|ovrly_\d+\w?|creekrck\w+)$|^(hei_)?ch1_05_(d\d+\w?|nd_\d+|decal_\w+|small_rocks\w?|newrsd_\d+)$|^(hei_)?ch1_09b_vine(s|sleaf|slmbs|grapes)_\d+$', re.I)
#   merged overlays (car park paint, rock decals, loose rocks) and the vine rows: cut back to the outline, the rest stays as it is
WIRE_RX = re.compile(r'^(cs|ch)\d_\w*(tele_wire\d+|xwire\d+)$', re.I)     # the road's own line: stays, nothing of it is over the site
POLE_RX = re.compile(r'^prop_telegraph|^prop_telegwall', re.I)
POLES_GONE = [(-1855.53, 2047.05)]                   # the winery's service pole (inside the new wall)
POLE_GONE_R = 1.2
GONE_MODELS = ('ch1_rdprops_cable2a_tstd',)          # the service drop's cable: pole by the road -> service pole -> the winery's wall
GRASS_MATERIAL, HILL_MATERIAL, LOT_MATERIAL, STONE_MATERIAL, SOIL_MATERIAL = 'GRASS_SHORT', 'DIRT_TRACK', 'TARMAC', 'PAVING_SLAB', 'SOIL'
APRON = dict(piece='shop', drop=0.08, run=3.5)       # the workshop's floor meets the motor court: ground 8 cm under the floor at the door side
# the corner between the workshop's door side and the retaining wall that holds the hill nose off it (site_design.RETAIN 2): court level
NOSE = [(-1926.0, 2019.4), (-1924.0, 2018.9), (-1921.4, 2022.5), (-1920.9, 2024.0), (-1923.4, 2027.0), (-1925.5, 2027.0)]
PATHS = [[(-1894, 2057), (-1898, 2053), (-1899, 2046)], [(-1873, 2050), (-1877, 2046)], [(-1912, 2060), (-1908, 2058)],
         [(-1920, 2044), (-1917, 2056), (-1912, 2061)], [(-1884, 2089), (-1874, 2090), (-1868, 2086)],
         [(-1862, 2085), (-1855, 2080), (-1847, 2070), (-1845, 2062)], [(-1893, 2050), (-1890, 2047)]]          # (site_paint.paths)
# the winery's old way out to the road: back to grass behind a kerb along the road's own edge (Antonio 2026-11-30). ROADKERB runs on the road's drawn and collision edge
ROADKERB = [(-1872.659, 2028.27), (-1869.888, 2030.57), (-1868.075, 2031.882), (-1866.971, 2032.68), (-1865.093, 2033.771), (-1863.95, 2034.34), (-1861.975, 2035.291), (-1860.761, 2035.799),
            (-1858.788, 2036.538), (-1855.579, 2037.535), (-1854.36, 2037.859)]
OLD_EXIT = [(-1854.2, 2039.3), (-1855.5, 2040.6), (-1862.0, 2039.5), (-1868.0, 2038.2), (-1874.4, 2034.8), (-1874.3, 2034.0), (-1873.45, 2032.75), (-1873.0, 2031.65), (-1872.75, 2030.35), (-1872.75, 2029.43), (-1873.0, 2028.8)]
KERB_LIFT = 0.08                                      # the verge behind the kerb lies this much over the road's edge
PAINT_GONE = re.compile(r'rnos_ch109brdmrkgs|im_roadmarkings02', re.I)      # the exit lettering and arrows of the winery's car park paint (ch1_09b_vnld01_dec)
SIGNS_GONE = [(-1883.717, 2010.751), (-1886.089, 2003.515)]                  # its exit signs outside the gate
WILD = [[(-1936, 2044), (-1924, 2044), (-1922, 2060), (-1934, 2060)], [(-1921, 2078), (-1905, 2092), (-1902, 2086), (-1914, 2078)]]


def inpoly(x, y, poly):
    c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c


def seg_dist(x, y, poly):
    best = 1e9; n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]; vx, vy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy)))
        best = min(best, math.hypot(x - ax - t * vx, y - ay - t * vy))
    return best


def sd(x, y, poly):
    """signed distance: negative inside."""
    d = seg_dist(x, y, poly); return -d if inpoly(x, y, poly) else d


def on_site(x, y): return inpoly(x, y, SITE)
def near_site(x, y, d=CLEAR_MARGIN): return on_site(x, y) or seg_dist(x, y, SITE) <= d
def sign_gone(x, y): return any(math.hypot(x - a, y - b) <= 0.5 for a, b in SIGNS_GONE)


def kerb_at(x, y):
    """(distance to the road kerb's line, how far along it 0..1)"""
    best, s, L = (1e9, 0.0), 0.0, sum(math.dist(p, q) for p, q in zip(ROADKERB, ROADKERB[1:]))
    for p, q in zip(ROADKERB, ROADKERB[1:]):
        vx, vy = q[0] - p[0], q[1] - p[1]; n = math.hypot(vx, vy); t = max(0.0, min(1.0, ((x - p[0]) * vx + (y - p[1]) * vy) / (n * n))); d = math.hypot(x - p[0] - t * vx, y - p[1] - t * vy)
        if d < best[0]: best = (d, (s + t * n) / L)
        s += n
    return best


def verge(x, y):
    """how much the old exit's verge is raised here: KERB_LIFT along the kerb, easing out behind it and at both ends"""
    d, t = kerb_at(x, y); f = max(0.0, min(1.0, t / .12, (1 - t) / .12)); return KERB_LIFT * f * (1.0 if d < 1.5 else max(0.0, (3.0 - d) / 1.5))


def pole_gone(x, y): return any(math.hypot(x - a, y - b) <= POLE_GONE_R for a, b in POLES_GONE)


_J = None
def derived():
    """../site/site_plan.json (written by this script)."""
    global _J
    if _J is None: _J = json.load(open(M / 'site' / 'site_plan.json'))
    return _J
def poles(): return [tuple(p) for p in derived()['poles']]               # (x, y, z, archetype, gone)
def holes(): return derived()['holes']                                   # world polygons with no ground (buildings, pool, spa)
def in_hole(x, y): return any(inpoly(x, y, h) for h in holes())
def footprints(): return derived()['footprints']                         # {piece: polygon}


def find_poles():
    import xml.etree.ElementTree as ET
    out = {}
    for f in sorted((M / 'vanilla').glob('*.ymap.xml')):
        es = ET.parse(f).getroot().find('entities')
        for e in (es if es is not None else []):
            a = e.findtext('archetypeName') or ''
            if not POLE_RX.search(a): continue
            p = e.find('position'); x, y, z = (float(p.get(k)) for k in 'xyz')
            if near_site(x, y, 40.0): out[(round(x, 2), round(y, 2))] = (round(x, 3), round(y, 3), round(z, 3), a, pole_gone(x, y) or near_site(x, y))
    for g in POLES_GONE: assert any(math.hypot(g[0] - p[0], g[1] - p[1]) < 0.3 for p in out.values()), f'POLES_GONE {g}: no pole there'
    return sorted(out.values())


def ring(poly):
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    return [[round(x, 3), round(y, 3)] for x, y in list(orient(Polygon(poly) if not hasattr(poly, 'exterior') else poly, 1).exterior.coords)[:-1]]


def outline(k):
    """the piece's real outline on the ground: its plan's blocks (the house steps back between its gables), not the rectangle round them."""
    import importlib, shapely
    from shapely.affinity import rotate, translate
    P = importlib.import_module({'house': 'plan_house', 'barn': 'plan_barn', 'shop': 'plan_works', 'gate': 'plan_gate'}[k])
    g = shapely.unary_union([shapely.box(b['u0'], b['v0'], b['u1'], b['v1']) for b in P.BL]).buffer(.001, join_style=2).buffer(-.001, join_style=2)
    return translate(rotate(g, P.PC['h'], origin=(0, 0)), *P.PC['c'])


def check():
    import numpy as np, site_design as D
    from shapely.geometry import Polygon, Point, LineString
    from scipy.spatial import cKDTree
    S = Polygon(SITE); assert S.is_valid and S.exterior.is_ccw and len(SITE) > 20, 'SITE: a simple counter-clockwise polygon'
    for k, p in D.PIECES.items(): assert S.contains(D.poly_of(p).buffer(1.0)), f'{k}: less than 1 m inside the site'
    for a, p in (('pool', D.POOL), ('spa', D.SPA), ('pad', D.PAD), ('hoop', D.HOOP)): assert S.contains(D.poly_of(p).buffer(1.0)), a
    for n, p, *_ in D.PAVE: assert S.contains(p), n
    assert S.contains(LineString(D.WALL).buffer(0.6)), 'the boundary wall leaves the site'
    R = np.load(M / 'site' / 'ground_raw.npz'); rs = float(R['road_step']); x0, y0 = (float(v) for v in R['box'][:2])
    from scipy import ndimage
    lab, n = ndimage.label(R['road']); big = np.isin(lab, 1 + np.nonzero(ndimage.sum(R['road'], lab, range(1, n + 1)) * rs * rs > 4.0)[0])
    j, i = np.nonzero(big); t = cKDTree(np.c_[x0 + (i + .5) * rs, y0 + (j + .5) * rs])
    bd = S.exterior; pts = [bd.interpolate(d).coords[0] for d in np.arange(0, bd.length, .25)]; dmin = float(t.query(np.array([p for p in pts if kerb_at(*p)[0] > 2.6]))[0].min()) - rs / 2      # (the old exit's kerb stands on the road's edge)
    assert dmin >= ROAD_CLEAR - 0.15, f'the site comes {dmin:.2f} m from a road (needs {ROAD_CLEAR})'
    return dict(site_area=round(S.area), road_clear=round(dmin, 2))


if __name__ == '__main__':
    import site_design as D
    from shapely.geometry import Polygon
    rep = check(); S = Polygon(SITE)
    er = S.buffer(-EDGE_RING, join_style=2).simplify(0.1); er = max(getattr(er, 'geoms', [er]), key=lambda g: g.area)
    inner = S.buffer(-6.0, join_style=2).simplify(0.1); inner = max(getattr(inner, 'geoms', [inner]), key=lambda g: g.area)
    out = {'site': SITE, 'site_ring': ring(er), 'deep': ring(inner), 'footprints': {k: ring(D.poly_of(p)) for k, p in D.PIECES.items()},
           'floors': {k: p['z'] for k, p in D.PIECES.items()},
           'holes': [ring(outline(k).buffer(-HOLE_IN[k], join_style=2)) for k in D.PIECES] + [ring(D.poly_of(D.POOL)), ring(D.poly_of(D.SPA))],
           'court': ring(D.COURT.intersection(S)), 'hoop': ring(D.poly_of(D.HOOP)), 'pad': ring(D.poly_of(D.PAD)),
           'pave': [[n, ring(p), z] for n, p, z, _ in D.PAVE], 'held': [r[0] for r in D.RETAIN[:2]],           # held: the retaining walls on the terraces' edges
           'lawn2': ring(D.LAWN2), 'wall': D.WALL, 'fire': [*D.FIRE['c'], D.FIRE['r']], 'clear_margin': CLEAR_MARGIN, 'poles': find_poles()}
    json.dump(out, open(M / 'site' / 'site_plan.json', 'w'), indent=1)
    print('SITE_PLAN_PASS', json.dumps(rep), len(out['poles']), 'poles near', sum(p[4] for p in out['poles']), 'gone')
