"""The Compound built INTO Marlowe Vineyards (Antonio 2026-11-29: no flat plate on top of the ground). World metres, z = game height.
Every piece stands at its own natural level; one ground surface G is graded from Rockstar's ground: exact under buildings and paving,
banks of 1:3 back to the old ground, and the hill itself against the workshop. Writes survey/graded.npz + survey/design.json."""
import json, math, sys
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from shapely.geometry import Polygon, Point, LineString, box
from shapely.affinity import rotate, translate
from shapely import contains_xy, distance, points
T = Path(__file__).resolve().parent.parent
z = np.load(T / 'survey/heightmap_1m.npz'); X0, X1, Y0, Y1, _ = z['box']; NAT = np.load(T / 'survey/natural.npy')
ROAD = np.isin(z['src'], [i for i, f in enumerate(z['files']) if 'roadsd' in str(f) or 'roadsb_4' in str(f)])


def R(cx, cy, w, d, h): return translate(rotate(box(-w / 2, -d / 2, w / 2, d / 2), h, origin=(0, 0)), cx, cy)


# piece: centre, heading (deg), level of its ground floor, local centre in the approved concept C drawing, (local w, d)
PIECES = {'house': dict(c=(-1872, 2065), h=-20, z=140.15, lc=(24.5, 42), wd=(31, 24), blocks=('house1', 'house2', 'link'), chim=0),
          'barn': dict(c=(-1912.5, 2070.5), h=45, z=139.9, lc=(64, 47.5), wd=(20, 13), blocks=('barn',), chim=1, mir=-1),
          'shop': dict(c=(-1931, 2032), h=-95, z=140.0, lc=(64, 17), wd=(24, 14), blocks=('shop',), chim=None),
          'gate': dict(c=(-1887.5, 2025.2), h=8, z=139.8, lc=(48.75, 3.75), wd=(4.5, 4.5), blocks=('gate',), chim=None)}
POOL = dict(c=(-1893.5, 2078.5), h=6, w=7, d=22, z=139.45)            # the north end is an overflow edge on the drop to the vines
SPA = dict(c=(-1885.5, 2087.0), h=-20, w=4, d=4, z=139.45)
PAD = dict(c=(-1884.3, 2041), h=-20, w=15, d=15, z=139.8)
HOOP = dict(c=(-1907, 2050), h=0, w=11, d=13, z=139.95)
FIRE = dict(c=(-1868, 2085.5), r=3.4, z=138.9)
GATE = ((-1902.5, 2020.5), (-1891.5, 2021.5))
# paved areas: (name, polygon, level, kind)
PAVE = [('pool terrace', Polygon([(-1900.6, 2066), (-1889, 2064.5), (-1884.5, 2078), (-1881.5, 2090.5), (-1896.5, 2092.2), (-1900.5, 2086)]), 139.55, 'stone'),
        ('barn terrace', Polygon([(-1911.5, 2060.5), (-1907.5, 2057.2), (-1898.2, 2064.6), (-1900.4, 2073.6)]), 139.75, 'stone'),
        ('house forecourt', Polygon([(-1892, 2059), (-1863, 2048.2), (-1864.5, 2045), (-1876, 2051.2), (-1895, 2053.5)]), 140.0, 'stone'),
        ('east terrace', Polygon([(-1857, 2057), (-1849.5, 2060), (-1853.5, 2074.5), (-1866, 2081), (-1871, 2077.5), (-1860, 2071)]), 139.6, 'stone')]
# the motor court keeps Rockstar's own car-park tarmac at its own height
COURT = Polygon([(-1922.8, 2044), (-1924.2, 2021), (-1919.5, 2016.5), (-1912, 2014.5), (-1879, 2014), (-1881, 2027), (-1894, 2031), (-1895.5, 2047), (-1899, 2049.5), (-1900, 2043.0)])
VISITOR = Polygon([(-1911, 2014.5), (-1911, 1999.5), (-1890, 1999.5), (-1879, 2006), (-1879, 2014.2)])
LAWN2 = Polygon([(-1848.5, 2058), (-1842.5, 2061), (-1846.5, 2080), (-1858, 2090), (-1876, 2095.5), (-1880, 2091), (-1866, 2082), (-1853, 2075)])     # lower vine lawn
LAWN2_Z = 138.2
# the boundary: stone wall that follows the ground; both ends run into the rock, no wall along the rock face
WALL = [(-1920.5, 2013.5), (-1911.5, 2018.6), GATE[0], GATE[1], (-1882.5, 2025.5), (-1875.5, 2033.5), (-1862.5, 2042.0), (-1848.5, 2048.0), (-1842.5, 2057.5),
        (-1841.0, 2067.5), (-1845.5, 2082.0), (-1857.5, 2092.0), (-1876.0, 2097.5), (-1897.0, 2095.5), (-1907.0, 2092.0), (-1919.5, 2081.5), (-1926.5, 2071.5), (-1930.5, 2062.5), (-1937.5, 2056.5)]
# retaining walls of vineyard stone: (points, why)
RETAIN = [([(-1853.8, 2056.0), (-1848.9, 2059.5), (-1852.9, 2075.0), (-1865.8, 2081.9), (-1871.8, 2078.2)], 'east terrace down to the vine lawn'),
          ([(-1881.2, 2090.9), (-1896.7, 2092.7), (-1901.0, 2086.4)], 'pool edge'),
          ([(-1940.0, 2020), (-1937.2, 2018.1), (-1924.0, 2018.9), (-1921.4, 2022.5)], 'hill behind the workshop, south'),
          ([(-1939.2, 2043), (-1937.4, 2045.8), (-1929.5, 2046.1)], 'hill beside the workshop, north')]


def poly_of(p): return R(*p['c'], *(p['wd'] if 'wd' in p else (p['w'], p['d'])), p['h'])


def sample(g, x, y):
    i, j = x - X0 - .5, y - Y0 - .5
    return nd.map_coordinates(g, [np.atleast_1d(j), np.atleast_1d(i)], order=1, mode='nearest')


def main():
    ST = .5; xs = np.arange(-1990, -1800, ST) + ST / 2; ys = np.arange(1975, 2150, ST) + ST / 2
    gx, gy = np.meshgrid(xs, ys); N = sample(nd.gaussian_filter(NAT, .6), gx.ravel(), gy.ravel()).reshape(gx.shape)
    pts = points(gx.ravel(), gy.ravel())
    lo = np.full(gx.shape, -1e9); hi = np.full(gx.shape, 1e9); fix = np.full(gx.shape, np.nan)

    def pad(poly, level, slope=.33, hold=True, limit=14):
        d = distance(poly, pts).reshape(gx.shape)
        if hold: fix[d <= 0] = level
        m = d < limit
        lo[m] = np.maximum(lo[m], level - slope * d[m]); hi[m] = np.minimum(hi[m], level + slope * d[m])
    pad(poly_of(PIECES['house']).buffer(1), 140.0); pad(poly_of(PIECES['gate']).buffer(.6), 139.75)
    for n, p, lv, k in PAVE: pad(p, lv)
    pad(poly_of(PAD).buffer(.8), PAD['z'] - .05); pad(poly_of(HOOP).buffer(.5), HOOP['z'])
    pad(LAWN2, LAWN2_Z, .30); pad(Point(FIRE['c']).buffer(4), FIRE['z'] - .02, .30)
    # the barn and the workshop go INTO the hill / over the drop: only their own footprint is levelled, the land outside stays
    for k, lv in (('barn', 139.8), ('shop', 139.9)): fix[contains_xy(poly_of(PIECES[k]).buffer(.15), gx, gy)] = lv
    G = np.clip(N, np.minimum(lo, hi), np.maximum(lo, hi)); G = np.where(lo > hi, (lo + hi) / 2, G)
    court = contains_xy(unary(COURT), gx, gy)
    G = np.where(court, nd.gaussian_filter(N, 3), G); G = np.where(np.isnan(fix), G, fix)
    # outside the walls the old ground stays, except the banks
    keep = distance(Polygon(WALL).buffer(2), pts).reshape(gx.shape) > 1.5
    G = np.where(keep & np.isnan(fix), N, G)
    soft = nd.gaussian_filter(G, 1.0); near = nd.binary_dilation(~np.isnan(fix), iterations=1); G = np.where(near | keep, G, soft)
    np.savez_compressed(T / 'survey/graded.npz', G=G, N=N, xs=xs, ys=ys)
    inside = ~keep; cut = np.clip(N - G, 0, None)[inside].sum() * ST * ST; fill = np.clip(G - N, 0, None)[inside].sum() * ST * ST
    bad = []
    P = {k: poly_of(p) for k, p in PIECES.items()}; W = Polygon(WALL)
    others = {'pool': poly_of(POOL), 'spa': poly_of(SPA), 'pad': poly_of(PAD), 'hoop': poly_of(HOOP), 'fire': Point(FIRE['c']).buffer(FIRE['r'])}
    ALL = {**P, **others}; ks = list(ALL)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            if ALL[a].distance(ALL[b]) < .6: bad.append((a, b, 'touch'))
        if a not in ('shop', 'gate') and not W.contains(ALL[a].buffer(.5)): bad.append((a, 'outside the wall'))
    rd = nd.distance_transform_edt(~ROAD)
    for a, p in list(ALL.items()) + [('wall', LineString(WALL))]:
        q = p.boundary if hasattr(p, 'exterior') else p
        for t in np.arange(0, q.length, 1):
            pt = q.interpolate(t)
            if rd[int(pt.y - Y0), int(pt.x - X0)] < 2: bad.append((a, 'on the road', round(pt.x), round(pt.y))); break
    for k in ('house', 'barn', 'shop'):
        ex = list(P[k].exterior.coords)[:-1]; print(k, 'floor', PIECES[k]['z'], 'old ground at its corners', [round(float(sample(NAT, np.array([x]), np.array([y]))[0]), 1) for x, y in ex])
    print('cut m3', round(cut), 'fill m3', round(fill), 'deepest cut', round(float((N - G)[inside].max()), 1), 'highest fill', round(float((G - N)[inside].max()), 1), 'wall m', round(LineString(WALL).length), 'area', round(W.area))
    print(bad or 'SITE_DESIGN_PASS')


def unary(p): return p


if __name__ == '__main__': main()
