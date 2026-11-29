"""The vanilla drawables the site steps edit, listed from the extracted maps (../vanilla/*.ymap.xml, vanilla_extract.ps1 -Box):
  * every site_plan.TRIM model (kind 'trim', wherever its origin is): trim.py cuts it back where the lot runs out to the road;
  * the drawn ground (site_plan.TERRAIN_RX: land / beach / trail ... models) placed as HD / orphan HD within REACH of the site:
    terrain.py lowers them under the new grade (a model with nothing on the site comes out unchanged and is not shipped);
  * every merged wire mesh (site_plan.WIRE_RX) within REACH: wires.py cuts / re-hangs them;
  * every model of the area's own map family (ch2_04_*: the Bowl's buildings, rails, car parks, its entrance) that site_clear removes:
    a removed model can also draw ground OUTSIDE the site (the Bowl's entrance ch2_04_vbsign01 drew the verge along Marlowe Dr), and
    that ground goes with it, leaving sky; orphan_ground.py finds those faces (../vanilla/cleared.tsv: name, x, y, z, rotation);
  * every other model that stays within COVER of the site (roads and their sidewalks, signs, kept ground: cover.tsv, same columns):
    what they draw is not orphaned (orphan_ground.py subtracts it).
Archetypes the maps name only by hash are skipped (none of the ground or wire models here are). Road models are left
alone (editing them clashes with road mods): the site keeps 3 m off every road, except where it runs out to the curb (site_plan.FRONT)
and the one road model trim.py cuts there (its curb at the drive mouth).
Run: py -3 vanilla_models.py     Output ../vanilla/models.txt (one comma list for vanilla_extract.ps1 -Ydr) + models.tsv (name, kind,
x, y, z of its placement; every ground / wire placement must be identity-rotated, the steps assume it) + cleared.tsv"""
import glob, os, re, sys, xml.etree.ElementTree as ET
from pathlib import Path
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T)); import site_plan as SP, site_clear as SC
M = T.parent; VAN = M / 'vanilla'
REACH = 200.0
HD = ('LODTYPES_DEPTH_HD', 'LODTYPES_DEPTH_ORPHANHD')
ROAD = re.compile(r'road', re.I)
PROP = re.compile(r'(prop_|v_|hei_prop|apa_prop|cs_x_)')       # props: small, never ground
COVER = 200.0                                                    # kept models this near the site (origin; a road model reaches far): what they draw is not orphaned


def family(mapname):
    """the area's own archetype prefix from a map's name: apa_ch2_04_strm_5 -> ch2_04_"""
    m = re.match(r'(?:lr_|hei_|apa_)?([a-z]+\d+_\d+[a-z]?)_?', mapname); return (m.group(1) + '_') if m else None


def main():
    seen, cleared, cover = {}, {}, {}
    for f in sorted(VAN.glob('*.ymap.xml')):
        es = ET.parse(f).getroot().find('entities'); fam = family(f.name[:-9])
        for e in (es if es is not None else []):
            a = (e.findtext('archetypeName') or '').lower()
            if e.findtext('lodLevel') not in HD or a.startswith('hash_'): continue
            p = e.find('position'); q = e.find('rotation')
            rec = tuple(round(float(p.get(k)), 4) for k in 'xyz') + tuple(round(float(q.get(k)), 6) for k in 'xyzw')
            if fam and a.startswith(fam) and SC.clears(e): cleared.setdefault(a, set()).add(rec)
            elif not SC.clears(e) and not PROP.match(a) and not SP.WIRE_RX.search(a) and SP.near_site(rec[0], rec[1], COVER):
                cover.setdefault(a, set()).add(rec)
            kind = 'trim' if a in SP.TRIM else 'wire' if SP.WIRE_RX.search(a) else 'terrain' if SP.TERRAIN_RX.search(a) and not ROAD.search(a) else None
            if not kind: continue
            p = e.find('position'); x, y, z = (float(p.get(k)) for k in 'xyz')
            if not SP.near_site(x, y, REACH) and a not in SP.TRIM: continue     # (a TRIM model is named: its origin may lie far off the site)
            q = e.find('rotation'); assert abs(float(q.get('z'))) < 1e-4 and abs(float(q.get('w'))) > 0.9999, f'{a}: not identity-rotated'
            rec = (kind, round(x, 4), round(y, 4), round(z, 4))
            assert seen.get(a, rec) == rec, f'{a}: placed twice at different spots'
            seen[a] = rec
    (VAN / 'models.txt').write_text(','.join(sorted(set(seen) | set(cleared) | set(cover))), encoding='utf-8')
    for fn, d in (('cleared.tsv', cleared), ('cover.tsv', cover)):
        (VAN / fn).write_text(''.join('\t'.join([a] + [str(v) for v in r]) + '\n' for a in sorted(d) for r in sorted(d[a])), encoding='utf-8')
    (VAN / 'models.tsv').write_text(''.join(f'{a}\t{k}\t{x}\t{y}\t{z}\n' for a, (k, x, y, z) in sorted(seen.items())), encoding='utf-8')
    print('VANILLA_MODELS_PASS', sum(1 for v in seen.values() if v[0] == 'terrain'), 'terrain', sum(1 for v in seen.values() if v[0] == 'wire'), 'wire',
          len(cleared), 'cleared', len(cover), 'cover')


if __name__ == '__main__': main()
