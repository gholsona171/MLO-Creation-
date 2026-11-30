"""The estate's fly-through route for the playbook's campath (MLO-Creation/tools/campath). Keys are written in each building's own (u, v) frame,
z over its ground floor; 'X' = world. Compiles the track, then checks every 5 cm against the BUILT meshes (rooms, shells, structures) and the boxes of all
furniture and site props. Doors are left out: they are opened on camera (doors()).
Run: py fly_route.py  -> review/fly/estate.track.json + opens.json, FLY_PASS | FLY_FAIL"""
import glob, json, math, subprocess, sys
from pathlib import Path
import numpy as np
from shapely.geometry import Point, Polygon
import plan_house as H, plan_works as W, plan_barn as B, plan_gate as G
import furn_kit as FK, furn_house, furn_works, furn_barn
T = Path(__file__).resolve().parent.parent; OUT = T / 'review' / 'fly'; OUT.mkdir(parents=True, exist_ok=True)
CP = Path(r'C:\Users\anton\Documents\Codex\MLO-Creation\tools\campath'); sys.path.insert(0, str(CP)); import campath
PL = {'H': H, 'W': W, 'B': B, 'G': G}; CLEAR, DOOR_CLEAR = .34, .28


def wp(P, u, v, z=0.0):
    if P == 'X': return [u, v, z]
    (cx, cy), h = PL[P].PC['c'], math.radians(PL[P].PC['h'])
    return [round(cx + u * math.cos(h) - v * math.sin(h), 3), round(cy + u * math.sin(h) + v * math.cos(h), 3), round(PL[P].F0 + z, 3)]


def K(P, u, v, z, speed, look=None, fov=None):
    k = dict(p=wp(P, u, v, z), speed=speed)
    if look: k['look'] = wp(*(look if isinstance(look[0], str) else (P, *look)))
    if fov: k['fov'] = fov
    return k


F = 3.6                                                                   # house: upper floor over the ground floor
SHOTS = [
    dict(name='aerial', hour=17.2, keys=[
        K('X', -1843, 2138, 170, 7.5, ('X', -1886, 2062, 140), 48), K('X', -1866, 2130, 164, 8.5, ('X', -1888, 2064, 140), 48), K('X', -1894, 2124, 158, 8, ('X', -1887, 2064, 140), 50),
        K('X', -1926, 2108, 154, 8, ('X', -1890, 2060, 140), 52), K('X', -1944, 2080, 153, 8, ('X', -1892, 2052, 140), 52)]),
    dict(name='gate', hour=17.0, keys=[
        K('X', -1896.5, 1992, 142.0, 4.5, ('X', -1896.5, 2022, 141.6)), K('X', -1896.8, 2008, 141.6, 4, ('X', -1897, 2032, 141.6)), K('X', -1897, 2021, 141.6, 3.4, ('X', -1897, 2045, 141.4)),
        K('X', -1898, 2031, 141.8, 3.6, ('X', -1890, 2056, 142.5)), K('X', -1899, 2041, 142.6, 3.6, ('X', -1880, 2062, 143)), K('X', -1893.5, 2048.5, 143.4, 3.4, ('H', 0, -8, 3.4))]),
    dict(name='house', hour=16.5, keys=[
        K('H', .5, -23, 2.3, 2.6, (.5, 0, 2.6)), K('H', .5, -15, 1.9, 2.2, (.5, 0, 2.2)), K('H', .5, -9, 1.62, 1.5, (.5, 4, 2.0), 60), K('H', 1.4, -5.2, 1.75, 1.4, (-.2, 6, 2.6), 62),
        K('H', 1.0, -1.0, 1.75, 1.4, (-1.2, 6, 2.4), 62), K('H', .3, 2.6, 1.65, 1.3, (-5, 5.2, 1.5), 62), K('H', -2.5, 4.3, 1.6, 1.3, (-10, 6.2, 1.4), 62), K('H', -4.6, 4.9, 1.65, 1.2, (-12, 6.6, 1.3), 62),
        K('H', -7.2, 6.3, 1.75, 1.2, (-14.8, 5.3, 1.6), 62), K('H', -10.2, 6.6, 1.8, 1.2, (-14.8, 4.6, 1.4), 62), K('H', -12.2, 4.4, 1.75, 1.2, (-8.8, -2, 1.2), 62), K('H', -10.2, 1.2, 1.75, 1.2, (-9, -7, 1.2), 62),
        K('H', -8.9, -1.0, 1.65, 1.2, (-9.5, -8, 1.2), 62), K('H', -8.8, -3.6, 1.65, 1.1, (-12.5, -8, 1.1), 62), K('H', -8.8, -6.6, 1.7, 1.1, (-14, -8.4, 1.2), 62), K('H', -8.6, -9.4, 1.8, .9, (-12.6, -6.0, 1.0), 62)]),
    dict(name='cinema', hour=16.5, keys=[
        K('H', 1.6, 4.9, 1.65, 1.2, (10, 5.6, 1.5), 62), K('H', 3.5, 4.8, 1.6, 1.2, (12, 6.2, 1.4), 62), K('H', 5.4, 5.6, 1.75, 1.2, (14.6, 6.6, 1.6), 62), K('H', 6.6, 8.6, 1.9, 1.1, (14.6, 6.6, 1.6), 62), K('H', 9.4, 10.0, 1.8, 1.0, (13, 5.8, 1.3), 62)]),
    dict(name='office', hour=16.5, keys=[
        K('H', 5.0, -.9, 1.75, 1.1, (11.6, -2.6, 1.0), 62), K('H', 7.6, -1.6, 1.7, 1.1, (12.6, -2.8, 1.0), 62), K('H', 9.6, -.9, 1.7, 1.0, (13, -5.2, 1.0), 62), K('H', 11.4, -.7, 1.7, .9, (9, -5.4, 1.1), 62)]),
    dict(name='upstairs', hour=16.5, keys=[
        K('H', -.6, -6.6, 2.0, 1.3, (-1.6, 0, 2.6), 62), K('H', -1.5, -3.3, 1.9, 1.2, (-1.6, 3, 4.2), 62), K('H', -1.63, -1.0, 2.75, 1.2, (-1.5, 5, 5.2), 62), K('H', -1.63, 1.6, 4.85, 1.2, (-.6, 8, 5.2), 62),
        K('H', -.6, 3.6, F + 1.75, 1.1, (-6, 5.4, F + 1.5), 62), K('H', -2.5, 3.8, F + 1.6, 1.1, (-9, 5.2, F + 1.4), 62), K('H', -4.6, 4.0, F + 1.75, 1.1, (-10, 4, F + 1.4), 62), K('H', -7.2, 5.4, F + 1.85, 1.1, (-11, -.4, F + 1.2), 62),
        K('H', -10.2, 6.0, F + 1.9, 1.0, (-10.0, 0, F + 1.2), 62), K('H', -12.2, 4.2, F + 1.9, .9, (-5.4, 11, F + 1.8), 62)]),
    dict(name='dressing', hour=16.5, keys=[
        K('H', -6.0, 2.0, F + 1.65, 1.2, (-6, -6, F + 1.4), 62), K('H', -6.0, -1.0, F + 1.6, 1.1, (-6, -8, F + 1.3), 62), K('H', -5.9, -3.6, F + 1.65, 1.1, (-6.6, -9.4, F + 1.2), 62), K('H', -6.8, -6.0, F + 1.65, 1.0, (-12, -6.6, F + 1.2), 62),
        K('H', -8.5, -6.5, F + 1.6, 1.0, (-14, -5.8, F + 1.2), 62), K('H', -10.2, -6.3, F + 1.65, 1.0, (-15, -4.4, F + 1.3), 62), K('H', -11.6, -5.0, F + 1.7, .8, (-15, -3.1, F + 1.3), 62)]),
    dict(name='bed2', hour=16.5, keys=[
        K('H', 2.0, 4.7, F + 1.65, 1.1, (9, 5.2, F + 1.4), 62), K('H', 3.5, 4.7, F + 1.6, 1.1, (10, 3.2, F + 1.2), 62), K('H', 5.4, 4.9, F + 1.75, 1.1, (9.6, 2, F + 1.0), 62), K('H', 6.8, 6.8, F + 1.9, 1.1, (10.6, 3, F + 1.2), 62), K('H', 8.2, 9.9, F + 1.9, 1.0, (10.6, 5.0, F + 1.2), 62)]),
    dict(name='bed3', hour=16.5, keys=[
        K('H', 5.0, -3.6, F + 1.7, 1.0, (9.8, -.6, F + .9), 62), K('H', 8.2, -3.5, F + 1.7, 1.0, (11.6, -1.0, F + 1.0), 62), K('H', 11.0, -3.0, F + 1.7, .9, (15, -2.6, F + 1.4), 62)]),
    dict(name='bath', hour=16.5, keys=[
        K('H', 5.4, -9.0, F + 1.7, 1.0, (8, -6.3, F + 1.2), 62), K('H', 8.0, -9.0, F + 1.7, 1.0, (9.6, -11.2, F + .7), 62), K('H', 11.0, -8.8, F + 1.7, .9, (9.0, -11.4, F + .7), 62)]),
    dict(name='pool', hour=17.4, keys=[
        K('H', -11.6, 2.4, 1.7, 1.6, (-24, 5, 1.2), 60), K('H', -13.6, 2.6, 1.62, 1.6, (-24, 6, 1.0), 60), K('H', -15.3, 2.6, 1.55, 1.8, (-24, 7, .8), 58), K('X', -1889.0, 2072.0, 141.4, 2.2, ('X', -1897, 2080, 140), 56),
        K('X', -1892.4, 2074.5, 140.75, 2.4, ('X', -1896, 2092, 140.2), 56), K('X', -1893.8, 2081.0, 140.65, 2.6, ('X', -1890, 2096, 140.6), 56), K('X', -1893.4, 2087.5, 141.4, 2.8, ('X', -1882, 2088, 140.8), 56),
        K('X', -1891.6, 2094.2, 145.4, 3.0, ('X', -1880, 2076, 142.4), 56), K('X', -1882, 2100, 148.2, 3.6, ('X', -1876, 2070, 143), 56), K('X', -1869, 2100, 147.2, 3.6, ('X', -1875, 2070, 143), 56)]),
    dict(name='terrace', hour=17.6, keys=[
        K('X', -1846, 2085, 142.2, 2.6, ('X', -1860, 2072, 141.6), 56), K('X', -1853, 2084.0, 142.5, 2.4, ('X', -1866, 2076, 141.4), 56), K('X', -1860, 2086.5, 141.5, 2.4, ('X', -1868, 2085, 139.6), 56), K('X', -1868.0, 2092, 141.9, 2.4, ('X', -1870, 2074, 143), 56)]),
    dict(name='barn_in', hour=17.6, keys=[
        K('B', 9.0, -17.0, 2.5, 2.2, (2, -5, 2.4), 56), K('B', 7.8, -13.0, 2.1, 2.0, (3.6, -3, 2.0), 56), K('B', 6.9, -10.0, 1.85, 1.7, (4.2, 1, 1.8), 60), K('B', 5.1, -6.3, 1.65, 1.5, (2.6, 4, 1.6), 62), K('B', 4.6, -3.4, 1.85, 1.4, (-.5, 3, 1.7), 62),
        K('B', 4.2, .2, 2.0, 1.2, (-3, 2.8, 1.6), 62), K('B', 2.6, 2.0, 1.9, 1.1, (-3.6, .4, 1.8), 62), K('B', -.2, 2.2, 1.8, 1.0, (-3.6, -2.6, 1.7), 62)]),
    dict(name='barn_night', hour=22.5, keys=[
        K('B', 8.6, 2.0, 2.2, 1.1, (-3, 1, 2.0), 62), K('B', 5.0, .8, 2.3, 1.1, (-3.4, .6, 1.8), 62), K('B', 1.6, .2, 2.1, 1.0, (-3.6, -.2, 1.5), 62), K('B', .6, -1.4, 2.1, .9, (6, 3, 1.8), 62)]),
    dict(name='studio', hour=22.5, keys=[
        K('B', -4.6, -5.5, 1.75, .8, (-7, -1, 1.2), 64), K('B', -5.4, -4.6, 1.75, .8, (-6.4, 0, 1.1), 64), K('B', -5.9, -3.2, 1.75, .7, (-5.6, 0, 1.1), 64)]),
    dict(name='workshop', hour=16.8, keys=[
        K('W', -.5, 22, 2.6, 3.0, (-.5, 0, 2.2), 56), K('W', -.5, 13, 2.0, 2.4, (-.5, -4, 1.8), 58), K('W', -.5, 7.0, 1.75, 1.8, (-3, -6, 1.6), 62), K('W', -.6, 3.0, 1.8, 1.5, (-6, -6.5, 1.5), 62), K('W', .6, -.6, 1.85, 1.2, (2, -6.6, 1.5), 62),
        K('W', 2.6, -2.6, 1.75, 1.2, (9, -4.0, 1.4), 62), K('W', 4.4, -3.75, 1.65, 1.1, (11, -4.2, 1.2), 62), K('W', 6.0, -3.8, 1.6, 1.0, (11, -4.6, .9), 62), K('W', 8.3, -4.1, 1.6, 1.0, (11.4, -6.2, .9), 62), K('W', 10.0, -5.5, 1.6, .9, (11.2, -2.4, -.6), 62),
        K('W', 10.9, -5.7, 1.35, .9, (10.9, -1.0, -1.6), 62), K('W', 10.9, -3.6, -.2, 1.0, (10.9, .4, -2.4), 62), K('W', 10.8, -1.4, -1.65, 1.0, (8.4, -1.6, -2.1), 62), K('W', 9.2, -1.7, -1.95, 1.0, (4, -3.6, -2.2), 62), K('W', 7.5, -3.1, -2.0, 1.0, (1, -3.5, -2.2), 62),
        K('W', 6.0, -3.5, -2.03, 1.0, (-2, -3.5, -2.2), 62), K('W', 3.0, -3.45, -1.95, 1.1, (-4, -3.0, -2.2), 62), K('W', 0, -3.5, -2.03, 1.1, (-8, -1.6, -2.3), 62), K('W', -2.6, -2.2, -1.8, 1.1, (-9, 1.4, -2.3), 62), K('W', -5.6, -.5, -1.7, 1.1, (-11, 3.4, -2.2), 62),
        K('W', -8.4, 1.6, -1.85, 1.1, (-13, 4.6, -2.2), 62), K('W', -10.6, 4.4, -2.0, 1.2, (-20, 4.8, -2.2), 62), K('W', -12.6, 4.8, -2.3, 1.6, (-26, 4.8, -2.3), 62), K('W', -18, 4.8, -2.3, 2.6, (-32, 4.8, -2.3), 62), K('W', -26, 4.8, -2.3, 2.8, (-40, 4.8, -2.3), 62)]),
    dict(name='stash', hour=16.8, keys=[
        K('W', .9, 2.1, -1.8, .8, (4, 5.2, -2.4), 64), K('W', 2.0, 3.0, -1.75, .8, (3.4, 6.6, -2.3), 64), K('W', 3.4, 3.3, -1.75, .8, (5.4, 6.4, -2.4), 64)]),
    dict(name='armory', hour=16.8, keys=[
        K('W', 6.6, 2.4, -1.8, .8, (9, 6.6, -2.3), 64), K('W', 8.0, 3.2, -1.8, .8, (10.4, 6.6, -2.3), 64), K('W', 9.4, 3.8, -1.8, .7, (11.8, 5.0, -2.3), 64)]),
    dict(name='finale', hour=19.6, keys=[
        K('X', -1884, 2044, 146, 4.0, ('H', -1, -8, 3.4), 52), K('X', -1880, 2036, 150, 5.5, ('H', -2, -4, 3.0), 52), K('X', -1876, 2024, 161, 6.5, ('X', -1887, 2060, 141), 52), K('X', -1874, 2010, 174, 7.5, ('X', -1890, 2056, 140), 52), K('X', -1874, 1996, 186, 7.5, ('X', -1892, 2054, 140), 52)]),
]

for _s in SHOTS:                                                           # indoors a touch brisker
    if _s['name'] not in ('aerial', 'gate', 'pool', 'terrace', 'finale'):
        for _k in _s['keys']: _k['speed'] *= 1.2


def doors():
    """every leaf on the way: model, world spot, how it opens (player.lua: swing away from the camera, slide along +x, roll by the door system)."""
    L = []; A = lambda P, m, u, v, kind, amount, near: L.append(dict(model=m, at=wp(P, u, v)[:2], kind=kind, amount=amount, near=near))
    A('H', 'vc_front', -.44, -8.85, 'swing', 88, 7.5); A('H', 'vc_front', 1.44, -8.85, 'swing', 88, 7.5)
    A('H', 'vc_door', -2.65, 3.34, 'swing', 86, 4.0); A('H', 'vc_door', -6.46, -1.0, 'swing', 86, 4.0); A('H', 'vc_door', -8.5, -6.96, 'swing', 86, 3.2); A('H', 'vc_door', 3.65, 4.24, 'swing', 86, 4.0)
    A('H', 'vc_slider', -15.23, 1.8, 'slide', 1.52, 5.0); A('B', 'vc_slider', 5.9, -6.23, 'slide', 1.52, 6.0)
    A('W', 'vc_toolwall', 5.86, -3.0, 'slide', 1.28, 4.5); A('W', 'vc_door', 0, -3.96, 'swing', 86, 3.6); A('W', 'vc_door', 6.0, -3.96, 'swing', 86, 3.0); A('W', 'vc_roll', -.5, 7.0, 'roll', 1, 14.0)
    L += [dict(model='vc_gate_l', at=[-1901.902, 2020.554], kind='swing', amount=88, near=17.0), dict(model='vc_gate_r', at=[-1892.098, 2021.446], kind='swing', amount=88, near=17.0)]
    return L


DOORWAYS = [wp('H', .5, -9), wp('H', -2.5, 3.8, F), wp('H', -6.0, -1, F), wp('H', -8.5, -6.5, F), wp('H', 3.5, 4.7, F), wp('H', -15.3, 2.6), wp('B', 5.1, -6.3), wp('W', 6, -3.8), wp('W', 6, -3.5, -3.6), wp('W', 0, -3.5, -3.6)]


def tri_all():
    skip = ('vc_door', 'vc_front', 'vc_slider', 'vc_roll', 'vc_toolwall', 'vc_recwall', 'vc_gate_l', 'vc_gate_r', 'vc_pathlight'); A, N = [], []
    for f in sorted(glob.glob(str(T / 'site/bld/*/tris_*.npy')) + glob.glob(str(T / 'site/struct/tris_*.npy'))):
        n = Path(f).stem[5:]
        if n in skip: continue
        a = np.load(f).astype(np.float64).reshape(-1, 3, 3); A.append(a); N += [n] * len(a)
    return np.concatenate(A), np.array(N)


def things():
    out = []
    for b, items in FK.PLACED.items():
        P = {'house': 'H', 'works': 'W', 'barn': 'B', 'gate': 'G'}[b]
        for i in items:
            if i['model'].startswith('#') and 'rug' in i['model']: continue
            out.append((f"{b}:{i['room']}:{i['model']}", Polygon([wp(P, u, v)[:2] for u, v in i.get('shape', i['poly'])]), i['bot'], i['top']))
    SH = json.load(open(T / 'survey/struct_shapes.json'))
    for p in json.load(open(T / 'site/struct/struct_props.json')):
        s = SH.get(p['model'])
        if not s: continue
        a = math.radians(p['heading']); lo, hi = s['lo'], s['hi']; f = .5 if 'tree' in p['model'] or 'bush' in p['model'] else 1.0         # a plant's outer leaves may brush past
        out.append((p['model'], Polygon([(p['x'] + (x * math.cos(a) - y * math.sin(a)) * f, p['y'] + (x * math.sin(a) + y * math.cos(a)) * f) for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]), p['z'] + lo[2], p['z'] + hi[2]))
    return out


def check(track):
    sys.path.insert(0, str(CP.parent / 'flythrough')); import fly_path
    TR, NM = tri_all(); lo, hi = TR.min(1), TR.max(1); TH = things(); bad = []
    near = lambda p: any(math.hypot(p[0] - d[0], p[1] - d[1]) < 1.1 and -.4 < p[2] - d[2] < 3.0 for d in DOORWAYS)
    for s in track:
        seen = set(); lows = 9.0
        for i, p in enumerate(zip(s['x'], s['y'], s['z'])):
            p = np.array(p); c = DOOR_CLEAR if near(p) else CLEAR; w = []
            m = np.all((lo < p + 1.0) & (hi > p - 1.0), 1)
            if m.any():
                idx = np.nonzero(m)[0]; d, q = fly_path._dist(TR[idx], p); lows = min(lows, d)
                if d < c: w.append((str(NM[idx[int(np.argmin([fly_path._dist(TR[k:k + 1], p)[0] for k in idx]))]]), d))
            pt = Point(p[0], p[1])
            for n, poly, z0, z1 in TH:
                dz = max(z0 - p[2], 0, p[2] - z1)
                if dz < c:
                    d = math.hypot(poly.distance(pt), dz)
                    if d < c: w.append((n, d))
            g = GZ(p)
            if g is not None and s['name'] in OUTSIDE and p[2] - g < .9 and m.sum() == 0: w.append(('ground', p[2] - g))
            for n, d in w:
                if n not in seen: seen.add(n); bad.append(f"{s['name']} t={i / 10:.1f} {[round(float(x), 2) for x in p]} {n} {d:.2f}")
        print(f"{s['name']:11s} {s['len']:6.1f} m {s['dur']:5.1f} s  nearest wall {lows:.2f}")
    return bad


def GZ(p):
    import struct_ground as SG
    try: return float(SG.ground_z(float(p[0]), float(p[1])))
    except Exception: return None


OUTSIDE = ('aerial', 'gate', 'pool', 'terrace', 'finale')
if __name__ == '__main__':
    route = dict(name='estate', hour=17, fov=56, shake=.1, clearance=CLEAR, shots=SHOTS); json.dump(route, open(OUT / 'route.json', 'w'), indent=1); json.dump(doors(), open(OUT / 'opens.json', 'w'))
    track = [campath.compile_shot(s, route) for s in SHOTS]; json.dump(dict(name='estate', shake=.1, shots=track), open(OUT / 'estate.track.json', 'w'))
    bad = check(track); print('\n'.join(bad)); print('FLY_FAIL %d' % len(bad) if bad else 'FLY_PASS', f"{sum(s['dur'] for s in track):.0f} s, {len(track)} shots")
