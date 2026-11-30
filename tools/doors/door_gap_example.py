"""Every door of the shop and the house, closed, measured against its frame (round 15, 2026-11-30: the office door showed 2.5 cm of light at
its hinge and 8 cm over its head; the openings had been sized by hand round the leaf's bounding box, hinges and latch bolt included).
The leaf is its SOLID PANEL (hinges, knobs, the latch bolt and pull bars left out: they reach into the frame on a real door too), placed by
the built files; the frame is every drawn triangle of the shell. From points inside the leaf's thickness rays run out of each
edge along the wall / up / down to the first face: that is the gap (three planes through the thickness, five points along the edge,
the worst counts).
  py -3 door_gap_check.py [--plant m]     GAP per door; exit 1 if any gap is outside TOL (--plant narrows each leaf: the check must fail)
Reads: xml/jy_shop8_mlo.ytyp.xml + site/shop_junkyard/*.ydr.xml (gap_check.sh), site/house/house_build.json + tris_*.npy."""
import json, math, re, sys, xml.etree.ElementTree as ET, numpy as np
from pathlib import Path
M = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(M / 'tools'))
TOL = 0.006; LAP = 0.013; REACH = 0.40; IN = 0.03
PLANT = float(sys.argv[sys.argv.index('--plant') + 1]) if '--plant' in sys.argv else 0.0


def xml_tris(f):
    r = ET.parse(f).getroot(); out = []
    for g in (r.find('DrawableModelsHigh') if r.find('DrawableModelsHigh') is not None else r).iter('Item'):
        vb, ib = g.find('VertexBuffer'), g.find('IndexBuffer')
        if vb is None or ib is None: continue
        dat = vb.find('Data') if vb.find('Data') is not None else vb.find('Data2')
        v = np.array([[float(q) for q in re.split(r'\s+', ln.strip())[:3]] for ln in dat.text.strip().splitlines()])
        out.append(v[np.array([int(q) for q in ib.find('Data').text.split()]).reshape(-1, 3)])
    return out


def hit(T, p, d):
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; h = np.cross(d, e2); a = (e1 * h).sum(1); ok = np.abs(a) > 1e-12
    f = np.where(ok, 1 / np.where(ok, a, 1), 0); s = p - T[:, 0]; u = f * (s * h).sum(1); q = np.cross(s, e1); v = f * (q * d).sum(1); t = f * (e2 * q).sum(1)
    m = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0)
    return float(t[m].min()) if m.any() else None


def box(lo, hi):
    V = np.array([[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return V[np.array(F)]


def rot(h): return np.array([[math.cos(h), -math.sin(h), 0], [math.sin(h), math.cos(h), 0], [0, 0, 1.0]])


def measure(T, lo, hi, pos, heading, mates=()):
    """pos / heading: the pivot in T's frame; lo / hi: the leaf's panel in the model's frame. -> {edge: worst gap}"""
    R = rot(math.radians(heading)); P = np.array(pos, float); lo, hi = np.array(lo, float), np.array(hi, float); lo[0] += PLANT; hi[2] -= PLANT
    A = np.concatenate([T, *mates]) if mates else T
    near = A[((A.min(1) < P + 6) & (A.max(1) > P - 6)).all(1)]
    e = min(.02, (hi[1] - lo[1]) / 3); ys = (lo[1] + e, (lo[1] + hi[1]) / 2, hi[1] - e); out = {}
    W, Z = hi[0] - lo[0], hi[2] - lo[2]
    for edge, pt, dr in (('-x', lambda s, y: (lo[0], y, lo[2] + s * Z), (-1, 0, 0)), ('+x', lambda s, y: (hi[0], y, lo[2] + s * Z), (1, 0, 0)),
                         ('head', lambda s, y: (lo[0] + s * W, y, hi[2]), (0, 0, 1)), ('foot', lambda s, y: (lo[0] + s * W, y, lo[2]), (0, 0, -1))):
        d = np.array(dr, float); g = []
        for s in (.06, .25, .5, .75, .94):
            for y in ys:
                t = hit(near, R @ (np.array(pt(s, y)) - d * IN) + P, R @ d); g.append(REACH if t is None or t - IN > REACH else t - IN)
        out[edge] = max(g, key=abs)
    return out


PANELS = {}
def panel(model):
    """the leaf's solid panel: its tallest geometry piece that has the leaf's thickness (a glass pane, hinges, knobs are pieces of their own)."""
    if model not in PANELS:
        best = None
        for t in xml_tris(M / 'vanilla' / 'props' / f'{model}.ydr.xml'):
            v = t.reshape(-1, 3); lo, hi = v.min(0), v.max(0)
            if hi[1] - lo[1] >= 0.02 and (best is None or hi[2] - lo[2] > best[0]): best = (hi[2] - lo[2], lo, hi)
        PANELS[model] = best[1:]; print('panel', model, best[1].round(4), best[2].round(4))
    return PANELS[model]


def shop_doors():
    import move_shop as MS
    D = []
    for e in ET.parse(M / 'xml' / 'jy_shop8_mlo.ytyp.xml').getroot().iter('Item'):
        a = e.findtext('archetypeName')
        if a and 'rocky_door' in a:
            q = e.find('rotation'); D.append((a, [float(e.find('position').get(k)) for k in 'xyz'], math.degrees(-2 * math.atan2(float(q.get('z')), float(q.get('w'))))))
    return D


def main():
    bad = 0; rows = []
    S = np.concatenate(xml_tris(M / 'site/shop_junkyard/jy_shop8.ydr.xml') + xml_tris(M / 'site/shop_junkyard/jy_shop8_ext.ydr.xml'))
    D = shop_doors()
    def leaf(d): return box(*panel(d[0])) @ rot(math.radians(d[2])).T + np.array(d[1])
    for d in D:
        mates = [leaf(o) for o in D if o is not d and np.linalg.norm(np.array(o[1]) - d[1]) < 4 and abs(o[1][0] - d[1][0]) < .3]   # (a pair's other leaf)
        rows.append(('shop ' + d[0], d[1], measure(S, *panel(d[0]), d[1], d[2], mates)))
    B = json.load(open(M / 'site/house/house_build.json')); HT = np.concatenate([np.load(M / f'site/house/tris_{n}.npy').reshape(-1, 3, 3) for n in ('jy_house_int', 'jy_house_ext')])
    HT = HT.astype(float) - np.array([2336.0, 3128.0, 0.0]); leaves = {}
    for m in ('door', 'frontdoor', 'slider', 'gardoor'):
        v = np.load(M / f'site/house/tris_jy_house_{m}.npy').reshape(-1, 3).astype(float) - np.array([2336.0, 3128.0, 0.0]); lo, hi = v.min(0), v.max(0)
        if m == 'door': lo[1], hi[1] = -.02, .02                                                        # (handles / the pull bar stand proud)
        if m == 'frontdoor': lo[1], hi[1] = -.03, .03
        leaves[f'jy_house_{m}'] = (lo, hi); print('leaf', m, lo.round(4), hi.round(4))
    for p in B['props'] + [dict(q, pos=[q['pos'][0] - 2336, q['pos'][1] - 3128, q['pos'][2]]) for q in B['doors_ext']]:
        if p['model'] in leaves: rows.append(('house ' + p['model'], p['pos'], measure(HT, *leaves[p['model']], p['pos'], p['heading'])))
    for n, pos, g in rows:
        roll = any(k in n for k in ('112', '113', 'gardoor'))                                # (a roll-up hangs behind its opening: it must lap it, not fit it)
        edges = {k: v for k, v in g.items() if k != 'foot' and not (roll and k == 'head') and not ('slider' in n and k == '+x')}   # (the slider laps the fixed pane)
        own = 'house' in n or pos[0] in (-6.03, 9.99)                                        # our own frames: no lap either; Rocky's stand inside the leaf
        ok = all(v <= TOL or v >= REACH - .06 for v in edges.values()) if roll else all((-TOL if own else -LAP) <= v <= TOL for v in edges.values())
        ok = ok and (roll or g['foot'] <= .014 or 'jy_house_door' in n and abs(g['foot'] - .193) < .02); bad += not ok   # (garage side of a house door: the step down)
        print(f'GAP {n:24s} ({pos[0]:7.2f},{pos[1]:7.2f},{pos[2]:6.2f}) ' + '  '.join(f'{k} {v * 1000:+6.1f}' for k, v in g.items()) + '  mm  ' + ('OK' if ok else 'MISFIT'))
    print('DOOR_GAP', 'PASS' if not bad else f'FAIL {bad} of {len(rows)}'); sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
