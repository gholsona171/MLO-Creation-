"""Block Party as built: what life.py lists is what the MLO holds. Reads ../site/bb/build.json, ../site/xml/bb_club_mlo.ytyp.xml, mlo_interiors.json.
  ENTITY     every piece of furniture is an entity of the MLO at its position and heading, fixed, in its own room
  DEP        its ytyp is in the MLO's dependencies
  COL        a piece on the floor with no collision of Rockstar's has ours
  LIGHT      every light stands within FIX of a fixture: a glowing strip / tile / lens / lit picture, or a lit table
Proof: --plant entity|dep|col|light takes one away: it must fail. Run: py -3 test_life.py [--plant x]  -> TEST_LIFE_PASS | TEST_LIFE_FAIL"""
import json, math, sys
import xml.etree.ElementTree as ET
from pathlib import Path
import life as L
T = Path(__file__).resolve().parent; M = T.parent; FIX = 1.15
PLANT = sys.argv[sys.argv.index('--plant') + 1] if '--plant' in sys.argv else ''
bad = []
root = ET.parse(M / 'site' / 'xml' / 'bb_club_mlo.ytyp.xml').getroot()
mlo = next(a for a in root.iter('Item') if a.find('rooms') is not None); ents = list(mlo.find('entities'))
def key(e): q = e.find('position'); return (e.find('archetypeName').text, *(round(float(q.get(c)), 3) for c in 'xyz'))
E = {}
for i, e in enumerate(ents): E.setdefault(key(e), []).append((i, e))
att = {}
for k, r in enumerate(mlo.find('rooms')):
    for i in (r.find('attachedObjects').text or '').split(): att[int(i)] = k
items = list(L.PROPS)
if PLANT == 'entity': E.pop(next(iter(k for k in E if k[0] == 'sf_prop_sf_sofa_chefield_01a')))
for it in items:
    k = (it['model'], *(round(v, 3) for v in it['pos'])); hit = E.get(k)
    if not hit: bad.append(('ENTITY', k)); continue
    i, e = hit[0]; z, w = float(e.find('rotation').get('z')), float(e.find('rotation').get('w')); h = math.degrees(-2 * math.atan2(z, w)) % 360
    if abs((h - it['heading'] + 180) % 360 - 180) > .05: bad.append(('ENTITY', k, 'heading', h, it['heading']))
    if e.find('flags').get('value') != '32': bad.append(('ENTITY', k, 'not fixed'))
    if att.get(i) != (1 if it['room'] in ('hall', 'mezz') else 2): bad.append(('ENTITY', k, 'in room', att.get(i)))
A = {r[0]: r for r in (q.split('\t') for q in (M / 'vanilla' / 'life' / 'arch.tsv').read_text(encoding='utf-8-sig').replace('\r', '').split('\n')) if len(r) > 4}
deps = set(json.load(open(M / 'site' / 'xml' / 'mlo_interiors.json'))[0]['deps'])
if PLANT == 'dep': deps.discard('sf_prop_sf_interior')
bad += [('DEP', m, A[m][1]) for m in sorted({p['model'] for p in items}) if A[m][1] not in deps]
need = [p for p in items if p['kind'] in ('floor', 'seat') and (A[p['model']][3] == '0' or p['model'] in ('ch_prop_ch_planter_01', 'vw_prop_vw_barrier_rope_01a'))]
# our collision boxes: read off the compiled interior bound's source (build.json counts what life_build.py made, per piece)
made = json.load(open(M / 'site' / 'bb' / 'build.json'))['life']['boxed']
if PLANT == 'col': made = made[1:]
bad += [('COL', p['model'], p['room'], p['x'], p['y']) for p in need if [p['model'], round(p['x'], 2), round(p['y'], 2)] not in made]
glow = []
for s in L.SOLIDS:
    if s['mat'] and (s['mat'].startswith(('glow', 'tile')) or s['mat'] == 'lamp'): glow.append((s['room'], [min(v[k] for v in s['verts']) for k in range(3)], [max(v[k] for v in s['verts']) for k in range(3)]))
for s in L.PICS:
    if s['emis'] or s['tex'] == 'photowall': glow.append((s['room'], [min(v[k] for v in s['pts']) for k in range(3)], [max(v[k] for v in s['pts']) for k in range(3)]))
for p in items:
    if p['model'] == 'sf_int1_coff_tab002': glow.append((p['room'], [p['x'] - .5, p['y'] - .5, p['top'] - .02], [p['x'] + .5, p['y'] + .5, p['top']]))
lights = list(L.LIGHTS)
if PLANT == 'light': lights.append(('hall', 45.0, 6.0, 4.0, 1.0, 8.0, L.VIOLET))
for r, x, y, z, *_ in lights:
    d = min(math.dist((x, y, z), [min(max(c, lo), hi) for c, lo, hi in zip((x, y, z), a, b)]) for rr, a, b in glow if rr == r)
    if d > FIX: bad.append(('LIGHT', r, round(x, 2), round(y, 2), round(z, 2), round(d, 2)))
for b in bad[:20]: print(b)
print('TEST_LIFE_FAIL' if bad else 'TEST_LIFE_PASS', json.dumps({'furniture': len(items), 'boxed': len(need), 'deps': len(deps), 'lights': len(lights), 'faults': len(bad)}))
