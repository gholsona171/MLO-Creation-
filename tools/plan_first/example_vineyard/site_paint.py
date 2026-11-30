"""Paints the one ground (lawn, stone, tarmac, paths, earth, rock: soft edges) and lists walls, planting and vines for the render.
-> survey/ground_paint.png, survey/design.json, survey/vines.npy"""
import json, random, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Polygon, Point, LineString
import site_design as S
T = S.T; random.seed(5); rng = np.random.default_rng(5)
d = np.load(T / 'survey/graded.npz'); G, N, xs, ys = d['G'], d['N'], d['xs'], d['ys']; PX = 14                  # pixels per metre
wm, hm = xs[-1] - xs[0], ys[-1] - ys[0]; W, H = int(wm * PX), int(hm * PX)
P = lambda p: [((x - xs[0]) * PX, H - (y - ys[0]) * PX) for x, y in p]


def noise(scale, seed):
    r = np.random.default_rng(seed); a = r.random((max(2, int(H / scale)), max(2, int(W / scale)))).astype(np.float32)
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255


n = .5 * noise(60, 1) + .3 * noise(16, 2) + .2 * noise(4, 3)


def tone(a, b): a, b = np.array(a, np.float32), np.array(b, np.float32); return a + (b - a) * n[..., None]


def mask(polys, blur):
    m = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(m)
    for p in polys:
        q = list(p.exterior.coords) if hasattr(p, 'exterior') else p; dr.polygon(P(q), fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), np.float32)[..., None] / 255


img = tone((126, 108, 66), (172, 152, 104))                                            # dry hill grass and earth
gy, gx = np.gradient(G, .5); st = np.hypot(gx, gy)
rk = Image.fromarray((np.clip((st - .75) / .5, 0, 1)[::-1] * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
img = img * (1 - np.asarray(rk, np.float32)[..., None] / 255) + tone((92, 86, 78), (140, 130, 116)) * np.asarray(rk, np.float32)[..., None] / 255
lay = lambda m, c: img * (1 - m) + c * m
Wp = Polygon(S.WALL)
garden = Wp.buffer(-.4)
edge = n[..., None] * .0
gm = mask([garden], 10); img = lay(np.clip(gm * 1.0, 0, 1), tone((58, 92, 34), (96, 122, 52)))                        # lawn, fades at the walls
img = lay(mask([S.LAWN2], 40) * .55, tone((104, 98, 56), (128, 112, 70)))                                               # vine soil on the lower garden
wild = [Polygon([(-1936, 2044), (-1924, 2044), (-1922, 2060), (-1934, 2060)]), Polygon([(-1921, 2078), (-1905, 2092), (-1902, 2086), (-1914, 2078)])]
img = lay(mask(wild, 45) * .8, tone((120, 110, 66), (150, 134, 88)))
tar = [S.COURT, S.VISITOR]
img = lay(mask(tar, 5), tone((58, 57, 55), (84, 82, 78)))
road = Image.fromarray((S.ROAD[::-1] * 255).astype(np.uint8)); rw, rh = S.ROAD.shape[1] * PX, S.ROAD.shape[0] * PX
road = road.resize((rw, rh), Image.BICUBIC).filter(ImageFilter.GaussianBlur(9)).point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.GaussianBlur(3))
ox, oy = int((xs[0] - S.X0) * PX), int((S.Y1 - ys[-1]) * PX); rc = road.crop((ox, oy, ox + W, oy + H)); img = lay(np.asarray(rc, np.float32)[..., None] / 255, tone((62, 62, 62), (86, 85, 82)))
# stone terraces: pale flags with joints; paths of big flags set in the grass
st_ = tone((150, 141, 124), (178, 168, 148)); jx = np.zeros((H, W), np.float32)
jx[::int(1.0 * PX)] = 1; jx[:, ::int(1.5 * PX)] = 1; st_ = st_ * (1 - .22 * jx[..., None])
img = lay(mask([p for _, p, _, _ in S.PAVE], 2.5), st_)
paths = [[(-1894, 2057), (-1898, 2053), (-1899, 2046)], [(-1873, 2050), (-1877, 2046)], [(-1912, 2060), (-1908, 2058)], [(-1920, 2044), (-1917, 2056), (-1912, 2061)],
         [(-1884, 2089), (-1874, 2090), (-1868, 2086)], [(-1862, 2085), (-1855, 2080), (-1847, 2070), (-1845, 2062)], [(-1893, 2050), (-1890, 2047)]]
flags = []
for pth in paths:
    L = LineString(pth); t = 0
    while t < L.length:
        p = L.interpolate(t); flags.append(Point(p.x + random.uniform(-.1, .1), p.y + random.uniform(-.1, .1)).buffer(.48, 2)); t += 1.15
img = lay(mask(flags, 2), tone((150, 142, 126), (182, 172, 154)))
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(T / 'survey/ground_paint.png')

# ------------------------------------------------------------------------------------------------ what stands on it
low, top = S.z['low'], S.z['top']; shelf = np.load(T / 'survey/shelf.npy'); V = []
for j, i in zip(*np.nonzero((top - low > .6) & (top - low < 3) & ~shelf)):
    x, y = S.X0 + i + .5, S.Y0 + j + .5
    if not Wp.buffer(1.5).contains(Point(x, y)) and not (x < -1925 and y < 2100) and xs[0] < x < xs[-1] and ys[0] < y < ys[-1]: V.append((x, y, float(low[j, i])))
np.save(T / 'survey/vines.npy', np.array(V))
solid = [S.poly_of(p) for p in S.PIECES.values()] + [S.poly_of(p) for p in (S.POOL, S.SPA, S.PAD, S.HOOP)] + [p for _, p, _, _ in S.PAVE] + [S.COURT, S.VISITOR, Point(S.FIRE['c']).buffer(4)]
free = lambda x, y, r: all(p.distance(Point(x, y)) > r for p in solid) and not any(LineString(q).distance(Point(x, y)) < 1.2 for q in paths)
# vine rows on the lower garden, along the contour like the field outside
rows = []
for k in range(3):
    ring = [(-1846.6 + k * 2.1, 2060 + k * .6), (-1846.5 + k * 1.2, 2068), (-1850.5 + k * 1.3, 2079), (-1859 + k * .8, 2086.5 + k * 1.2), (-1872 + k * .4, 2091.5 + k * 1.6)]
    if k == 0: continue
    rows += [[a, b] for a, b in zip(ring, ring[1:])]
import csv
trees = []
for r in csv.DictReader(open(T / 'survey/near_entities.tsv'), delimiter='\t'):
    if r['lodLevel'] not in ('LODTYPES_DEPTH_HD', 'LODTYPES_DEPTH_ORPHANHD') or 'tree' not in r['archetype'] or r['ymap'].startswith('hei_'): continue
    x, y = float(r['x']), float(r['y']); ht = float(r['bbMaxZ'] or 6)
    if xs[0] + 3 < x < xs[-1] - 3 and ys[0] + 3 < y < ys[-1] - 3 and free(x, y, 1.5): trees.append((x, y, min(ht, 16), 'cypress' if 'cedar' in r['archetype'] else 'tree'))
for x, y in ((-1909, 2088), (-1878, 2061), (-1846, 2055), (-1856, 2050), (-1865, 2043.5), (-1916, 2055), (-1926, 2062)): trees.append((x, y, 9, 'cypress')) if free(x, y, .8) else None
for x, y in ((-1921, 2050), (-1924, 2056), (-1901, 2058.5), (-1873, 2095), (-1870, 2041)): trees.append((x, y, 8, 'tree')) if free(x, y, 1.2) else None
bo = []
for x, y, r in ((-1938.5, 2057, 2.4), (-1936, 2059.5, 1.5), (-1934, 2056.5, 1.2), (-1922, 2012.5, 2.2), (-1918.5, 2012, 1.4), (-1924.2, 2048.5, 1.1), (-1932, 2047, 1.6), (-1936.5, 2047.5, 2.2), (-1928, 2073, 1.3), (-1921.5, 2083, 1.2), (-1908, 2094, 1.1), (-1843.5, 2073, .9), (-1917, 2060.5, .9), (-1849, 2046.5, 1.2), (-1877.5, 2030, .8)): bo.append((x, y, r))
sh = []
L = LineString(S.WALL)
for t in np.arange(1, L.length - 1, 1.5):
    p = L.interpolate(t); q = L.interpolate(t + .3); ux, uy = q.x - p.x, q.y - p.y; m_ = math.hypot(ux, uy); s = random.choice((-1, 1, 1)); x, y = p.x - uy / m_ * 1.2 * s, p.y + ux / m_ * 1.2 * s
    if LineString(S.GATE).distance(Point(x, y)) > 2 and free(x, y, .6) and random.random() < .7: sh.append((x, y, random.uniform(.35, .8), random.choice(('leaf', 'leaf', 'dry', 'flower'))))
for k in ('house', 'barn'):
    q = S.poly_of(S.PIECES[k]).buffer(.9).exterior
    for t in np.arange(0, q.length, 1.1):
        p = q.interpolate(t)
        if all(a.distance(p) > .3 for _, a, _, _ in S.PAVE) and random.random() < .8: sh.append((p.x, p.y, random.uniform(.35, .6), random.choice(('leaf', 'leaf', 'flower', 'dry'))))
for _ in range(260):
    x, y = random.uniform(-1965, -1830), random.uniform(1990, 2125)
    if not Wp.contains(Point(x, y)) and free(x, y, 1) and not S.ROAD[int(y - S.Y0), int(x - S.X0)]: sh.append((x, y, random.uniform(.4, 1.1), 'dry'))
lamps = [(x, y) for x, y in ((-1897, 2051), (-1880, 2050.5), (-1905, 2059), (-1869, 2087.5), (-1848, 2066), (-1856, 2082.5), (-1917, 2046), (-1890, 2029), (-1902, 2070)) ]
out = dict(pieces={k: dict(c=p['c'], h=p['h'], z=p['z'], lc=p['lc'], blocks=p['blocks'], chim=p['chim'], mir=p.get('mir', 1)) for k, p in S.PIECES.items()}, pool=S.POOL, spa=S.SPA, pad=S.PAD, hoop=S.HOOP, fire=S.FIRE,
           gate=S.GATE, wall=S.WALL, retain=[r[0] for r in S.RETAIN], holes=[list(S.poly_of(S.POOL).buffer(.75).exterior.coords)] + [list(S.poly_of(p).buffer(-.6).exterior.coords) for p in S.PIECES.values()],
           vinerows=[[rows, 1]], trees=trees, boulders=bo, shrubs=sh, lamps=lamps)
json.dump(out, open(T / 'survey/design.json', 'w')); print('PAINT_PASS', len(trees), 'trees', len(V), 'vine cells')
