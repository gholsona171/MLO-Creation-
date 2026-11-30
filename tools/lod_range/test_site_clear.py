"""Checks site_clear.py's output (../site/xml_clear) against the vanilla maps and site_plan.
Run: py -3 test_site_clear.py  ->  prints TEST_SITE_CLEAR_PASS or fails on the first broken rule."""
import json, sys, xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_clear as C, site_plan as SP

M = Path(__file__).resolve().parents[1]; VAN = M / 'vanilla'; XO = M / 'site' / 'xml_clear'
REP = json.load(open(M / 'site' / 'site_clear_report.json'))


def ents(p): return list(ET.parse(p).getroot().find('entities'))
def written(): return sorted(p.name[:-9] for p in XO.glob('*.ymap.xml'))


def test_every_variant_of_a_touched_map_is_written():
    groups = C.entity_maps(); out = set(written())
    for b, vs in groups.items():
        if any(v in out for v in vs): assert all(v in out for v in vs), f'{b}: only some variants edited ({vs})'
    for v in out: assert (M / 'site' / 'clear' / f'{v}.ymap').exists(), f'{v}.ymap not compiled'


def test_entity_counts_and_order_unchanged():
    for v in written():
        a, b = ents(VAN / f'{v}.ymap.xml'), ents(XO / f'{v}.ymap.xml')
        assert len(a) == len(b), f'{v}: entity count changed (indices would shift)'
        for x, y in zip(a, b):
            for t in ('position', 'rotation', 'parentIndex', 'numChildren', 'lodLevel'):
                assert ET.tostring(x.find(t)) == ET.tostring(y.find(t)), f'{v}: {t} changed'


def test_draw_distances():
    """each hill: detail to LAND_HD in every map that draws it, its LOD shows exactly from there, the LOD's SLOD exactly from the LODs' end; no
    other distance moved; a child is never drawn short of where its parent starts (a hole) or past the parent's own end."""
    num = lambda e, t: float(e.find(t).get('value')); hd = 0
    trees = {f.name[:-9]: ents(f) for f in VAN.glob('*.ymap.xml') if ET.parse(f).getroot().find('entities') is not None}
    out = {v: ents(XO / f'{v}.ymap.xml') for v in written()}
    for lm in [v for v in trees if C.base(v) == 'ch2_04']:
        L = out[lm]; hills = {i for i, e in enumerate(L) if C.LAND_LOD_RX.match(e.findtext('archetypeName')) and SP.near_site(*C.pos(e), C.RANGE_REACH)}
        assert len(hills) >= 5, (lm, len(hills))
        for i in hills:
            assert num(L[i], 'childLodDist') == C.LAND_HD and num(L[i], 'lodDist') == C.LAND_LOD > C.LAND_HD, L[i].findtext('archetypeName')
            s = L[int(L[i].find('parentIndex').get('value'))]; assert num(s, 'childLodDist') == C.LAND_LOD < num(s, 'lodDist'), s.findtext('archetypeName')
        sl = {int(L[i].find('parentIndex').get('value')) for i in hills}
        for e in L:
            if e.findtext('lodLevel') == 'LODTYPES_DEPTH_LOD' and int(e.find('parentIndex').get('value')) in sl: assert num(e, 'lodDist') == C.LAND_LOD, 'a gap: ' + e.findtext('archetypeName')
        kids = {}
        for f in VAN.glob('*.ymap.xml'):
            r = ET.parse(f).getroot(); v = f.name[:-9]
            if r.findtext('parent') != lm or v not in trees: continue
            for a, b in zip(trees[v], out.get(v, trees[v])):
                pi = int(a.find('parentIndex').get('value'))
                if a.findtext('lodLevel') in C.HD and pi in hills: assert num(b, 'lodDist') == C.LAND_HD, (v, b.findtext('archetypeName')); kids[pi] = kids.get(pi, 0) + 1; hd += 1
                elif not C.GLUE_RX.match(a.findtext('archetypeName')): assert num(a, 'lodDist') == num(b, 'lodDist'), (v, a.findtext('archetypeName'))
        for i in hills: assert kids.get(i) == int(L[i].find('numChildren').get('value')), ('a hill whose detailed model is in no extracted map', L[i].findtext('archetypeName'))
    assert hd, 'no hill'


def test_site_cleared_except_keep_list():
    n = 0
    for v in written():
        for a_, b_ in zip(ents(VAN / f'{v}.ymap.xml'), ents(XO / f'{v}.ymap.xml')):
            if a_.findtext('lodLevel') not in C.HD: continue
            a, b = a_.findtext('archetypeName'), b_.findtext('archetypeName'); x, y = C.pos(a_)
            gone = SP.pole_gone(x, y) or (SP.near_site(x, y) and C.keep_reason(a, x, y) is None)
            if gone: assert b == C.EMPTY, f'{v}: {a} at {x:.1f},{y:.1f} left standing'; n += 1
            else: assert b == a, f'{v}: {a} at {x:.1f},{y:.1f} changed but must stay'
    assert n > 1500, n


def test_untouched_maps_have_nothing_on_site():
    out = set(written())
    for f in VAN.glob('*.ymap.xml'):
        v = f.name[:-9]; es = ET.parse(f).getroot().find('entities')
        if v in out or es is None: continue
        for e in es: assert not C.clears(e), f'{v}: {e.findtext("archetypeName")} on site but the map is not edited'


def test_poles():
    """every pole in POLES_GONE goes in every map that holds it; every other pole near the site stays."""
    gone, kept = set(), set()
    for v in written():
        for a_, b_ in zip(ents(VAN / f'{v}.ymap.xml'), ents(XO / f'{v}.ymap.xml')):
            a = a_.findtext('archetypeName'); x, y = C.pos(a_)
            if not SP.POLE_RX.search(a): continue
            if SP.pole_gone(x, y): assert b_.findtext('archetypeName') == C.EMPTY, (v, a, x, y); gone.add((round(x), round(y)))
            else: assert b_.findtext('archetypeName') == a, f'{v}: {a} at {x:.1f},{y:.1f} was taken out'; kept.add((round(x), round(y)))
    assert len(gone) == len(SP.POLES_GONE), (gone, SP.POLES_GONE)
    kp = [(round(x), round(y)) for x, y in SP.kept_poles_on_site()]   # none: the Marlowe Dr line's pole on the east arm (938, 563) is in
    assert kp == [], kp                                                #   POLES_GONE since 2026-11-28 (powerline.py stands it again off the site)


def test_named_cases():
    def find(name, arch, near):
        out = XO / f'{name}.ymap.xml'                               # (a map with nothing cleared is not written: the game's copy stays)
        for a_, b_ in zip(ents(VAN / f'{name}.ymap.xml'), ents(out if out.exists() else VAN / f'{name}.ymap.xml')):
            x, y = C.pos(a_)
            if a_.findtext('archetypeName') == arch and abs(x - near[0]) < 2 and abs(y - near[1]) < 2: return b_.findtext('archetypeName')
        raise AssertionError(f'{arch} not in {name}')
    for v in ('apa_ch2_04_long_1', 'ch2_04_long_1', 'hei_ch2_04_long_1'):
        assert find(v, 'ch2_04_v00', (696.2, 484.1)) == C.EMPTY                         # the amphitheater, every variant
    assert find('apa_ch2_04_long_8', 'ch2_04_build01', (700.2, 586.2)) == C.EMPTY        # the stage building
    assert find('apa_ch2_04_long_8', 'ch2_04_bcarpark1', (819.8, 561.7)) == C.EMPTY      # the car parks
    assert find('apa_ch2_04_long_4', 'ch2_04_bcarpark2', (667.9, 619.8)) == C.EMPTY
    assert find('apa_ch2_04_long_8', 'ch2_04_vbsign01', (885.1, 470.0)) == C.EMPTY       # the Bowl's sign by Marlowe Dr
    assert find('apa_ch2_04_strm_1', 'prop_hwbowl_seat_02', (670.7, 543.6)) == C.EMPTY   # the seats
    assert find('apa_ch2_04_long_8', 'ch2_04_land07', (762.9, 447.8)) == 'ch2_04_land07'  # the drawn ground stays (terrain.py)


def test_no_cargens_on_site():
    removed = want = 0
    for v in written():
        cg = ET.parse(XO / f'{v}.ymap.xml').getroot().find('carGenerators')
        for g in (cg if cg is not None else []):
            p = g.find('position'); assert not SP.near_site(float(p.get('x')), float(p.get('y'))), f'{v}: car generator on site'
        removed += REP.get(v, {}).get('cargens_removed', 0)
        cg = ET.parse(VAN / f'{v}.ymap.xml').getroot().find('carGenerators')
        want += sum(1 for g in (cg if cg is not None else []) if SP.near_site(float(g.find('position').get('x')), float(g.find('position').get('y'))))
    assert removed == want and removed > 0, (removed, want)            # the Bowl's car park spawns, in every variant


def test_lods_only_when_all_children_go():
    gone = {}                                                       # (LOD map, index) -> children swapped, over every written map
    roots = {w: ET.parse(XO / f'{w}.ymap.xml').getroot() for w in written()}
    for w, r in roots.items():
        par = r.findtext('parent') or ''
        for c in r.find('entities'):
            pi = int(c.find('parentIndex').get('value'))
            if pi >= 0 and c.findtext('archetypeName') == C.EMPTY: gone[(par, pi)] = gone.get((par, pi), 0) + 1
    n = 0
    for w, r in roots.items():
        for i, (a_, b_) in enumerate(zip(ents(VAN / f'{w}.ymap.xml'), r.find('entities'))):
            if a_.findtext('lodLevel') in C.HD or b_.findtext('archetypeName') != C.EMPTY: continue
            assert gone.get((w, i), 0) == int(a_.find('numChildren').get('value')), f'{w}: LOD {a_.findtext("archetypeName")} swapped early'
            n += 1
    assert n == sum(v.get('lods_swapped', 0) for v in REP.values()), n


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok', k)
    print('TEST_SITE_CLEAR_PASS')
