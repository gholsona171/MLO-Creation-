"""Do the props in the shop's rooms stand on something? (round 15, 2026-11-30: a drinks fridge, a laptop and a printer hung in the air.)
For every entity of the built interior (xml/jy_shop8_mlo.ytyp.xml) inside AREA: its REAL mesh (not the bounding box: a desk's bbMax is
its monitor riser or leg, not its top) is placed, its lowest vertices (within FOOT of the lowest) are its feet, and from each foot a
vertical search finds the nearest up-facing surface (another prop's mesh - a shelf inside a fridge too - or the floor). Furniture that
stands on the floor through a rug's pile counts as standing on the floor. Printed per
prop: the smallest gap under a foot; > +TOL floats, < -TOL sinks. Fails (exit 1) on any float / sink not listed in HUNG (wall, ceiling or
inside another prop, with the reason).
Meshes: ../vanilla/props/<name>.(ydr|yft).xml (prop_extract.ps1 + ydr_to_xml.ps1).   Run: py -3 prop_rest_check.py"""
import math, re, sys, xml.etree.ElementTree as ET, numpy as np
from pathlib import Path
M = Path(__file__).resolve().parents[1]; PROPS = M / 'vanilla' / 'props'
AREA = ((-15.4, 0.9, -2.0), (10.1, 9.2, 1.4))   # (both rooms, and the tool row under the glass front)
FLOOR = -1.90; FOOT = 0.006; TOL = 0.004
HUNG = {'prop_wall_light_05a': 'ceiling fitting', 'prop_wall_light_03a': 'wall lamp', 'tc_prop_tv': 'wall TV', 'jy_rocky_door67': 'door'}


BB_Z = {'prop_watercooler': 0.0008}        # (a fragment whose pieces hang off a moved bone: its archetype's bbMin.z places it)


def mesh(name):
    f = next((p for e in ('ydr', 'yft') for p in [PROPS / f'{name}.{e}.xml'] if p.exists()), None); 
    if f is None: return None
    r = ET.parse(f).getroot(); d = r if r.tag == 'Drawable' else (r.find('Drawable') if r.find('Drawable') is not None else r)
    V, F, n = [], [], 0
    hi = d.find('DrawableModelsHigh')
    for g in hi.iter('Item'):
        vb, ib = g.find('VertexBuffer'), g.find('IndexBuffer')
        if vb is None or ib is None: continue
        dat = vb.find('Data') if vb.find('Data') is not None else vb.find('Data2')
        v = np.array([[float(q) for q in re.split(r'\s+', ln.strip())[:3]] for ln in dat.text.strip().splitlines()])
        i = np.array([int(q) for q in ib.find('Data').text.split()]).reshape(-1, 3)
        V.append(v); F.append(i + n); n += len(v)
    V = np.vstack(V)
    if name in BB_Z: V[:, 2] += BB_Z[name] - V[:, 2].min()
    return V, np.vstack(F)


def entities(xml=M / 'xml' / 'jy_shop8_mlo.ytyp.xml'):
    for e in ET.parse(xml).getroot().iter('Item'):
        a = e.findtext('archetypeName')
        if not a: continue
        p = [float(e.find('position').get(k)) for k in 'xyz']; q = e.find('rotation')
        if not all(AREA[0][k] <= p[k] <= AREA[1][k] for k in range(3)): continue
        yield a, np.array(p), -2 * math.atan2(float(q.get('z')), float(q.get('w'))), float(e.find('scaleXY').get('value')), float(e.find('scaleZ').get('value'))


def placed(xml=None):
    out, cache = [], {}
    for a, p, h, s, sz in entities(*([xml] if xml else [])):
        if a in ('jy_shop8',): continue
        if a not in cache: cache[a] = mesh(a)
        if cache[a] is None:
            assert p[1] < 1.3, ('no mesh exported for a prop in the rooms (prop_extract.ps1)', a)
            continue                                                     # (a tool on the bay's benches: not a support for anything here)
        v, f = cache[a]; c, s_ = math.cos(h), math.sin(h); R = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
        out.append((a, p, (v * [s, s, sz]) @ R.T + p, f))
    return out


def up_tris(W, f):
    t = W[f]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); L = np.linalg.norm(n, axis=1)
    return t[(L > 1e-12) & (n[:, 2] / np.maximum(L, 1e-12) > 0.6)]


def under(T, x, y):
    """heights of the triangles over / under the point."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); d = np.where(np.abs(d) < 1e-12, np.nan, d)
    l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d
    l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d; l3 = 1 - l1 - l2
    k = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
    return (l1 * a[:, 2] + l2 * b[:, 2] + l3 * c[:, 2])[k]


def main():
    P = placed(); ups = [up_tris(w, f) for _, _, w, f in P]; bad = 0
    for i, (a, p, w, f) in enumerate(P):
        if p[1] < 1.3: continue
        if a in HUNG: print(f'REST {a:28s} ({p[0]:7.2f},{p[1]:5.2f})  hung: {HUNG[a]}'); continue
        zb = w[:, 2].min(); feet = w[w[:, 2] < zb + FOOT]; res = []
        feet = feet[np.unique(np.round(feet[:, :2], 2), axis=0, return_index=True)[1]]
        if len(feet) > 60: feet = feet[np.linspace(0, len(feet) - 1, 60).astype(int)]
        for q in feet:
            best = (FLOOR, 'floor')
            for j, T in enumerate(ups):
                if j == i or not len(T): continue
                zz = under(T, q[0], q[1]); zz = zz[(zz < q[2] + 0.25)]
                for z in zz:
                    if abs(q[2] - z) < abs(q[2] - best[0]): best = (float(z), P[j][0])
            res.append((q[2] - best[0], best[1]))
        g = min(r[0] for r in res); on = sorted({r[1] for r in res if abs(r[0] - g) < 0.02}); off = sum(r[0] > TOL * 3 for r in res)
        st = 'OK' if abs(g) <= TOL else ('FLOATS' if g > 0 else 'SINKS'); bad += st != 'OK'
        print(f'REST {a:28s} ({p[0]:7.2f},{p[1]:5.2f})  bottom {zb:7.3f}  gap {g:+.3f} on {",".join(on)}  feet {len(res)} ({off} unsupported)  {st}')
    print('PROP_REST', 'PASS' if not bad else f'FAIL {bad}'); sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
