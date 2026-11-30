"""Coplanar / leftover gate on the built buildings (tc_kit's level sweep): every clash outside the shared door leaves fails.  py bld_sweep.py"""
import json, sys
from pathlib import Path
S = Path(__file__).resolve().parent.parent / 'site' / 'bld'; LEAF = ('vc_roll', 'vc_toolwall', 'vc_recwall', 'vc_door', 'vc_front', 'vc_slider'); n = 0; seen = set()
for b in ('house', 'works', 'barn', 'gate'):
    for k, v in json.load(open(S / b / 'zfight.json')).items():
        if any(x in LEAF for x in k.split(' | ')): continue
        for q in v:
            n += 1; s = (b, k, tuple(q['mats']), tuple(q['n']))
            if s not in seen: seen.add(s); print(b, k, q['mats'], q['n'], q['at'], q.get('gap'))
print('BLD_SWEEP_PASS' if not n else f'BLD_SWEEP_FAIL {n}'); sys.exit(bool(n))
