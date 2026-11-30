"""Every door leaf against its frame, measured on the built triangles (Antonio 2026-11-30: "doors, they fall short of their frame.
They're not exact"; MLO-Creation docs/06: the opening is the leaf's bounding box). Per leaf, in its own frame (x along it, z up): the
clear opening is found with rays from the leaf's middle out to both jambs, the head and the floor / threshold (7 places a side, three
depths in the leaf's thickness); clearance = opening edge - leaf edge.   > TOL_GAP falls short, < -TOL_IN stands in its frame.
A sliding leaf's meeting edge has no jamb: there it must lap the fixed pane's stile by LAP or more, its face within TOL_FACE of it.
Run: py -3 door_exact.py [--plant short|wide|low]   prints one line a door, DOOR_EXACT_PASS | DOOR_EXACT_FAIL; ../site/door_exact.json
Proof: --plant shrinks (6 mm at the latch), widens (6 mm) or drops (head 6 mm short) every leaf: all must fail."""
import json, math, sys
from pathlib import Path
import numpy as np
T = Path(__file__).resolve().parent; BB = T.parent / 'site' / 'bb'; S = json.load(open(T.parent / 'site.json')); B = json.load(open(BB / 'build.json'))
PLANT = sys.argv[sys.argv.index('--plant') + 1] if '--plant' in sys.argv else None
TOL_GAP, TOL_IN, LAP, TOL_FACE = .0015, .0005, .05, .006
H = math.radians(S['heading']); ch, sh = math.cos(H), math.sin(H)


def load(n):
    t = np.load(BB / f'tris_{n}.npy').astype(float); k = np.load(BB / f'mats_{n}.npy'); x, y, z = t[..., 0] - S['x'], t[..., 1] - S['y'], t[..., 2] - S['z']
    return np.stack([x * ch + y * sh, -x * sh + y * ch, z], -1), k


ST = np.concatenate([t[k == 0] for t, k in (load(n) for n in ('bb_hall', 'bb_clubhouse', 'bb_club_ext'))])


def ray(tri, o, d, far):
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]; p = np.cross(d, e2); a = (e1 * p).sum(1); ok = np.abs(a) > 1e-12; f = np.where(ok, 1 / np.where(ok, a, 1), 0)
    s = o - tri[:, 0]; u = f * (s * p).sum(1); q = np.cross(s, e1); v = f * (q * d).sum(1); t = f * (e2 * q).sum(1)
    m = ok & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (t > 1e-5) & (t < far); return t[m].min() if m.any() else None


def doors():
    n = {}
    for p in B['props'] + B['doors_ext']:
        if p['model'].startswith('bb_'): n[p['model']] = n.get(p['model'], 0) + 1; yield f"{p['model']}#{n[p['model']]}", p


bad, out = 0, []
for name, p in doors():
    t, k = load(p['model']); body = t[k == 0] if p['model'] not in ('bb_slider', 'bb_glassbay') else t
    q = body.reshape(-1, 3); pan = body[np.abs(body[:, :, 1]).max(1) < .051].reshape(-1, 3); lo, hi = pan.min(0), pan.max(0)
    if PLANT == 'short': hi[0] -= .006
    if PLANT == 'wide': lo[0] -= .006
    if PLANT == 'low': hi[2] -= .006
    a = math.radians(p['heading']); c, s = math.cos(a), math.sin(a); d = ST - np.array(p['pos'])
    loc = np.stack([d[..., 0] * c + d[..., 1] * s, -d[..., 0] * s + d[..., 1] * c, d[..., 2]], -1)
    near = loc[(loc[:, :, 0].max(1) > lo[0] - .4) & (loc[:, :, 0].min(1) < hi[0] + .4) & (np.abs(loc[:, :, 1]).min(1) < 1.2) & (loc[:, :, 2].max(1) > lo[2] - .4) & (loc[:, :, 2].min(1) < hi[2] + .4)]
    mid = (lo + hi) / 2; ht = (hi[1] - lo[1]) / 2 - .004; res = {}
    for side, ax, sg in (('jamb-', 0, -1), ('jamb+', 0, 1), ('floor', 2, -1), ('head', 2, 1)):
        if p['model'] == 'bb_slider' and side == 'jamb-': continue
        ot = 2 if ax == 0 else 0; cl = []
        for f in np.linspace(.04, .96, 7):
            for y in (mid[1] - ht, mid[1], mid[1] + ht):
                o = mid.copy(); o[ot] = lo[ot] + f * (hi[ot] - lo[ot]); o[1] = y; dv = np.zeros(3); dv[ax] = sg
                h = ray(near, o, dv, 4.0); cl.append(9.0 if h is None else h - abs((hi if sg > 0 else lo)[ax] - o[ax]))
        res[side] = (min(cl), max(cl))
    if p['model'] == 'bb_slider':                                      # the meeting stile: solid just outside the leaf's face along its first LAP
        gap = []
        for x in np.linspace(lo[0] + .003, lo[0] + LAP - .003, 4):
            for z in np.linspace(lo[2] + .1, hi[2] - .1, 5):
                hs = [ray(near, np.array([x, mid[1], z]), np.array([0, e, 0.0]), .5) for e in (1.0, -1.0)]; hs = [v for v in hs if v is not None]
                gap.append(min(hs) - (hi[1] - lo[1]) / 2 if hs else 9.0)
        res['stile'] = (min(gap), max(gap))
    w = [f"{sd} {'short' if v[1] > (TOL_FACE if sd == 'stile' else TOL_GAP) else 'in its frame'} {1000 * (v[1] if v[1] > (TOL_FACE if sd == 'stile' else TOL_GAP) else v[0]):+.1f} mm" for sd, v in res.items()
         if v[1] > (TOL_FACE if sd == 'stile' else TOL_GAP) or v[0] < -TOL_IN]
    bad += bool(w); out.append({'door': name, 'leaf': [round(float(x), 4) for x in hi - lo], 'clear_mm': {sd: [round(1000 * float(x), 2) for x in v] for sd, v in res.items()}, 'faults': w})
    print('DE', name, 'OK' if not w else '; '.join(w), flush=True)
if not PLANT: json.dump(out, open(T.parent / 'site' / 'door_exact.json', 'w'), indent=1)
print(f"{'DOOR_EXACT_FAIL' if bad else 'DOOR_EXACT_PASS'} {len(out) - bad} of {len(out)} doors exact")
