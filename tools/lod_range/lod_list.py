"""The distance models (LOD / SLOD) that still draw cleared things over the site. site_clear.py swaps a LOD to bb_empty only when
ALL its children were cleared and never touches the SLODs above, so a combined LOD or SLOD that also covers off-site bushes keeps
drawing the cleared bushes, rocks and the camp from ~100 m out (Graveyard, 2026-11-23). This lists every LOD / SLOD placement in
the LOD maps of the maps site_clear.py edited (their <parent>: ch2_04, apa_ch2_04, hei_ch2_04) that is still in place, within REACH
of the site (the district's own _lod map is left alone), minus the road models. The drawn ground's own (site_plan.TERRAIN_RX: the hills' LODs)
are listed as 'land': lod_cut.py cuts those along the site's outline (2026-11-30: left out, the old Bowl hill drew through the lot past 250 m). lod_extract.ps1 pulls their models from the game and
lod_cut.py cuts the site out of them.
Run: py -3 lod_list.py     Output ../site/lod_targets.tsv (archetype, x, y, z, qx, qy, qz, qw, land | thing)"""
import re, sys, xml.etree.ElementTree as ET
from pathlib import Path
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T)); import site_plan as SP
M = T.parent; VAN = M / 'vanilla'; CLR = M / 'site' / 'xml_clear'
REACH, LAND_REACH = 200.0, 450.0          # (a hill reaches 300 m from its middle)
LAND = re.compile(r'^ch2_04_land\w*_s?lod_?$', re.I)
LODS = ('LODTYPES_DEPTH_LOD', 'LODTYPES_DEPTH_SLOD1', 'LODTYPES_DEPTH_SLOD2', 'LODTYPES_DEPTH_SLOD3', 'LODTYPES_DEPTH_SLOD4')


def main():
    parents = sorted(p for p in {ET.parse(f).getroot().findtext('parent') for f in CLR.glob('*.ymap.xml')} - {None, ''}
                     if not p.endswith('_lod'))                    # (the district LOD map's SLOD2 / 3 cover the whole district: left alone)
    seen = {}
    for parent in parents:
        van = list(ET.parse(VAN / f'{parent}.ymap.xml').getroot().find('entities'))
        cf = CLR / f'{parent}.ymap.xml'
        out = list(ET.parse(cf).getroot().find('entities')) if cf.exists() else van
        assert len(van) == len(out), parent
        for v, o in zip(van, out):
            a = v.findtext('archetypeName'); p = v.find('position'); q = v.find('rotation')
            if v.findtext('lodLevel') not in LODS or o.findtext('archetypeName') == 'bb_empty': continue
            if re.search('road', a, re.I): continue
            x, y, z = (float(p.get(k)) for k in 'xyz')
            if not SP.near_site(x, y, LAND_REACH if LAND.match(a) else REACH): continue
            rec = (round(x, 3), round(y, 3), round(z, 3)) + tuple(round(float(q.get(k)), 6) for k in ('x', 'y', 'z', 'w'))
            assert seen.get(a.lower(), rec) == rec, f'{a}: placed twice at different spots (a cut would show at both)'
            seen[a.lower()] = rec
    (M / 'site' / 'lod_targets.tsv').write_text(''.join('\t'.join([a] + [str(c) for c in r] + ['land' if LAND.match(a) else 'thing']) + '\n' for a, r in sorted(seen.items())), encoding='utf-8')
    print('LOD_LIST_PASS', len(seen), 'distance models in', parents)


if __name__ == '__main__': main()
