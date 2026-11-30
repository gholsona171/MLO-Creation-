"""Proves ground_gate.py on planted defects: the clean stream must pass, and each defect (a Rockstar file left uncut in the stream, or the
read-back triangles spoiled) must fail with its own count. Run: py -3 gate_proof.py     GATE_PROOF_PASS / GATE_PROOF_FAIL"""
import json, shutil, sys
import numpy as np
from pathlib import Path
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T)); import ground_gate as GG, site_plan as SP
M = T.parent; ST = M / 'resource' / 'vineyard_compound' / 'stream'; ST = ST if (ST / 'vc_site_col.ybn').exists() else M / 'site' / 'stage' / 'stream'
P = M / 'site' / 'proof'
c = lambda t: t.mean(1)
def near(t, x, y, r): return np.hypot(c(t)[:, 0] - x, c(t)[:, 1] - y) < r
def drop(k, x, y, r):
    def f(D): D[k] = D[k][~near(D[k], x, y, r)]
    return f
def lift(k, x, y, r, dz):
    def f(D): D[k] = D[k].copy(); m = near(D[k], x, y, r); D[k][m, :, 2] += dz
    return f
def add(k, x, y, z):
    def f(D): D[k] = np.concatenate([D[k], [[(x - 1, y - 1, z), (x + 1, y - 1, z), (x, y + 1, z)]]])
    return f
def unfloor(D):                                              # every built face over a 3 m square in the middle of the house
    t = D['built'][..., :2]; D['built'] = D['built'][~((t.max(1) > [hx - 1.5, hy - 1.5]).all(1) & (t.min(1) < [hx + 1.5, hy + 1.5]).all(1))]
def floor(D): D['floors']['house'] -= .4
e = max(SP.SITE, key=lambda p: p[0]); H = SP.holes()[0]; hx, hy = np.mean(np.array(H), 0)
CASES = [('COL_HOLE', drop('mine', -1900, 2085, 1.5), None), ('COL_GRADE', lift('mine', -1860, 2088, 2, .1), None), ('COL_IN_HOLE', add('mine', hx, hy, 140.3), None),
         ('HOLE_FLOOR', unfloor, None), ('DRAWN_HOLE', drop('dt', -1885, 2041, 1.2), None), ('DRAWN_FLOAT', lift('dt', -1907, 2040, 2, .12), None), ('DRAWN_IN_HOLE', add('dt', hx, hy, 140.3), None),
         ('OUTSIDE_HOLE', drop('tt', -1884.5, 2021.0, 1.6), None), ('EDGE_STEP', lift('mine', e[0], e[1], 3, -.6), None), ('FLOOR', floor, None),
         ('TERRAIN_SHOWS', None, 'ch1_09b_vineland01.ydr'), ('OVERLAY_LEFT', None, 'ch1_09b_vnld01_dec.ydr'), ('ROCKSTAR_COL', None, 'ch1_09b_12.ybn'), ('GONE_WALL', None, 'ch1_09b_12.ybn'), ('PAINT_LEFT', None, 'ch1_09b_vnld01_dec.ydr')]


def main():
    res = {}; f, _ = GG.run(ST); res['clean'] = {k: v['cells'] for k, v in f.items() if v['cells']}; bad = ['clean stream fails'] if res['clean'] else []
    for name, mut, left in CASES:
        st = ST
        if left:
            shutil.rmtree(P, ignore_errors=True); P.mkdir(parents=True)
            for q in ST.glob('*'):
                if q.suffix in ('.ybn', '.ydr') and q.name != left: shutil.copy2(q, P / q.name)
            assert (ST / left).exists(), left
            st = P
        f, _ = GG.run(st, mut); n = f[name]['cells']; res[name] = n
        if not n: bad.append(name)
    shutil.rmtree(P, ignore_errors=True)
    print('GATE_PROOF_PASS' if not bad else f'GATE_PROOF_FAIL {bad}', json.dumps(res))


if __name__ == '__main__': main()
