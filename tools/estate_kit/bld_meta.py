"""Metadata of the buildings from build_bld.py's site/bld/<name>/build.json:
  vc_bld.ytyp / .ymap      the four shells (plain archetypes), the door leaves, the garage roll-ups as map doors, the TV
  vc_house / vc_works / vc_gate  the MLOs (.ytyp + _milo_.ymap). vc_works holds the workshop, the basement, the tunnel AND the party barn: the
                           barn's room drawables, props and portals are placed through plan_works.rel(), its collision is vc_works_barn.ybn
  vc_hp_<cat>.*            our own furniture pack's pieces as static copies (Dynamic flag off)
-> resource/vineyard_compound/stream (recreated), site/xml/mlo_interiors.json. Run: py bld_meta.py"""
import json, math, copy, shutil, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
T = Path(__file__).resolve().parent; sys.path[:0] = [str(T), r'C:\Users\anton\Documents\Codex\TowerCity\work']
import mlo_meta as MM
import furn_kit as FK, plan_works as PW, plan_barn as PB, plan_house as PH, plan_gate as PG
M = T.parent; BD = M / 'site' / 'bld'; XO = M / 'site' / 'xml'; RES = M / 'resource' / 'vineyard_compound'; ST = RES / 'stream'; TB = MM.TB
SWING, SLIDE, ROLL = (67239936, 7), (604110848, 8), (604110848, 5)
LEAF = {'vc_door': SWING, 'vc_front': SWING, 'vc_slider': SLIDE, 'vc_toolwall': SLIDE, 'vc_recwall': SLIDE, 'vc_roll': ROLL}
MAP_DOOR = 1572864; TC = 'mp_heist_tuner_smshop_default'; EXT_LOD = 1500
C9HP = Path(r'C:\C9Test\cloud9\scripts\C9_HousingProps\stream'); DYNAMIC = 1 << 17
TV = Path(r'C:\Users\anton\Documents\Codex\MLO-Creation\tools\tv_pack\work\tc_prop_tv.ydr'); TV2 = Path(r'C:\Users\anton\Documents\Codex\graveyard_towyard\resource\tc_tv\stream\tc_prop_tv.ydr')
MIRROR = Path(r'C:\Users\anton\Documents\Codex\TowerCity\resource\tower_city\stream\tc_prop_mirror.ydr')      # a 1 x 1 m mirror_default panel facing -y
NT = lambda n, d: tuple(round(x, 4) for x in (n, d))


def joaat(t):
    h = 0
    for c in t.lower().encode(): h = (h + c) & 0xFFFFFFFF; h = (h + (h << 10)) & 0xFFFFFFFF; h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF; h ^= h >> 11; return (h + (h << 15)) & 0xFFFFFFFF


def compile_(name, kind):
    out = ST / f'{name}.{kind}'; out.unlink(missing_ok=True)
    r = subprocess.run([TB, 'compile', str(XO / f'{name}.{kind}.xml'), str(out)], capture_output=True, text=True); assert out.exists(), (r.stdout + r.stderr)[-600:]


def ship_hp(models):
    CAT = FK.C9; src = {'c9hp_' + m[6:] for m in models}; assert src <= set(CAT), sorted(src - set(CAT)); n = 0
    for cat in sorted({CAT[m]['cat'] for m in src}):
        want = {joaat(m): m for m in src if CAT[m]['cat'] == cat}
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, 'in').mkdir(); shutil.copy2(C9HP / f'c9hp_{cat}.ytyp', Path(tmp, 'in')); subprocess.run([TB, 'inspect', str(Path(tmp, 'in')), str(Path(tmp, 'out'))], capture_output=True, text=True)
            tree = ET.parse(Path(tmp, 'out', f'c9hp_{cat}.ytyp.xml'))
        root = tree.getroot(); arch = root.find('archetypes'); kept = 0
        for it in list(arch):
            nm = it.findtext('name'); h = int(nm[5:], 16) if nm.startswith('hash_') else joaat(nm)
            if h not in want: arch.remove(it); continue
            new = 'vc_hp_' + want[h][5:]
            for tag in ('name', 'assetName', 'physicsDictionary'): it.find(tag).text = new
            it.find('textureDictionary').text = f'vc_hp_{cat}'; fl = it.find('flags'); fl.set('value', str(int(fl.get('value')) & ~DYNAMIC)); kept += 1
        assert kept == len(want), (cat, kept, len(want)); root.find('name').text = f'vc_hp_{cat}'
        tree.write(XO / f'vc_hp_{cat}.ytyp.xml', encoding='UTF-8', xml_declaration=True); compile_(f'vc_hp_{cat}', 'ytyp'); shutil.copy2(C9HP / f'c9hp_{cat}.ytd', ST / f'vc_hp_{cat}.ytd'); n += 2
        for m in want.values(): shutil.copy2(C9HP / f'{m}.ydr', ST / f'vc_hp_{m[5:]}.ydr'); n += 1
    return n


def mlo(name, rooms, portals, props, guid0):
    """mlo_meta.mlo_ytyp, with room drawables placed (pos, heading) and prop draw distances by size. rooms: {id, name, drawable, bb_lo, bb_hi
    (in the MLO frame), own_lo, own_hi (the drawable's), pos, heading}."""
    root, arches = MM._types(name)
    for r in rooms: MM.base(arches, r['drawable'], r['own_lo'], r['own_hi'], 300, 150)
    lo = [min(r['bb_lo'][i] for r in rooms) for i in range(3)]; hi = [max(r['bb_hi'][i] for r in rooms) for i in range(3)]
    m = copy.deepcopy(MM.TMPL_MLO); arches.append(m)
    for t in ('name', 'assetName', 'physicsDictionary'): m.find(t).text = name
    for t, v in (('lodDist', 300), ('hdTextureDist', 150)): m.find(t).set('value', str(v))
    MM.setvec(m.find('bbMin'), lo); MM.setvec(m.find('bbMax'), hi); MM.setvec(m.find('bsCentre'), [(x + y) / 2 for x, y in zip(lo, hi)]); m.find('bsRadius').set('value', f'{math.dist(lo, hi) / 2:.4f}')
    ents = m.find('entities'); proto = copy.deepcopy(ents[0])
    for c in list(ents): ents.remove(c)

    def entity(arch, pos, heading, lod, flags=None, sc=None):
        e = copy.deepcopy(proto)
        if flags: e.find('flags').set('value', str(flags))
        if sc: e.find('scaleXY').set('value', f'{sc[0] if isinstance(sc, (list, tuple)) else sc:.3f}'); e.find('scaleZ').set('value', f'{sc[1] if isinstance(sc, (list, tuple)) else sc:.3f}')
        e.find('archetypeName').text = arch; e.find('guid').set('value', str(guid0 + len(ents))); MM.setvec(e.find('position'), pos); h = math.radians(heading)
        for k, v in zip('xyzw', (0, 0, -math.sin(h / 2), math.cos(h / 2))): e.find('rotation').set(k, f'{v:.7f}')
        e.find('lodDist').set('value', str(lod)); e.find('parentIndex').set('value', '-1'); e.find('lodLevel').text = 'LODTYPES_DEPTH_ORPHANHD'; ents.append(e); return len(ents) - 1
    ATT = {0: []}; PATT = {}
    for r in rooms: ATT[r['id']] = [entity(r['drawable'], r['pos'], r['heading'], 300)]
    for p in props:
        k = entity(p['model'], p['pos'], p['heading'], 120 if p.get('flags') else lod_of(p['model'], p.get('scale', 1)), p.get('flags'), p.get('scale'))
        (PATT.setdefault(p['portal'], []) if p.get('portal') is not None else ATT[p['room']]).append(k)
    rs = m.find('rooms')
    for c in list(rs): rs.remove(c)
    for rid, rn, rlo, rhi, tc in [(0, 'limbo', lo, hi, '')] + [(r['id'], r['name'], r['bb_lo'], r['bb_hi'], TC) for r in sorted(rooms, key=lambda r: r['id'])]:
        r = MM.node(rs, 'Item'); MM.node(r, 'name', rn); MM.vec(r, 'bbMin', rlo); MM.vec(r, 'bbMax', rhi); MM.node(r, 'blend', value=1); MM.node(r, 'timecycleName', tc or None); MM.node(r, 'secondaryTimecycleName', None)
        for t, v in (('flags', 0), ('portalCount', sum(1 for p in portals if rid in (p['from'], p['to']))), ('floorId', 0), ('exteriorVisibiltyDepth', -1)): MM.node(r, t, value=v)
        MM.node(r, 'attachedObjects', ' '.join(map(str, ATT[rid])) or None)
    ps = m.find('portals')
    for c in list(ps): ps.remove(c)
    for i, P in enumerate(portals):
        p = MM.node(ps, 'Item')
        for t, v in (('roomFrom', P['from']), ('roomTo', P['to']), ('flags', P['flags']), ('mirrorPriority', 0), ('opacity', 0), ('audioOcclusion', 0)): MM.node(p, t, value=v)
        cs = MM.node(p, 'corners')
        for x, y, z in P['corners']: MM.node(cs, 'Item', f'{x:.4f}, {y:.4f}, {z:.4f}, NaN')
        MM.node(p, 'attachedObjects', ' '.join(map(str, PATT.get(i, []))) or None)
    for t in ('entitySets', 'timeCycleModifiers'):
        for c in list(m.find(t)): m.find(t).remove(c)
    MM._close(root, name, XO); return lo, hi, sum(1 for p in portals if 0 in (p['from'], p['to'])), len(ents)


def bb_of(m):
    if m.startswith('vc_hp_'): return FK.bb('H:' + m[6:])
    return FK.bb(m)


def lod_of(m, sc):
    b = bb_of(m); sc = max(sc) if isinstance(sc, (list, tuple)) else sc; s = max(b[3] - b[0], b[4] - b[1], b[5] - b[2]) * sc
    return 25 if s < .3 else 40 if s < .6 else 60 if s < 1.2 else 90


def main():
    import os
    for d in (RES, XO):
        if d.exists(): shutil.rmtree(d)
    ST.mkdir(parents=True); XO.mkdir(parents=True)
    B = {k: json.load(open(BD / k / 'build.json')) for k in ('house', 'works', 'barn', 'gate')}; PLAN = {'house': PH, 'works': PW, 'barn': PB, 'gate': PG}
    for k in B:
        for f in (BD / k).iterdir():
            if f.suffix in ('.ydr', '.ybn'): shutil.copy2(f, ST / f.name)
    D = {n: v for b in B.values() for n, v in b['drawables'].items()}
    root, arches = MM._types('vc_bld')
    for k in B: MM.base(arches, f'vc_{k}_ext', D[f'vc_{k}_ext']['bb_lo'], D[f'vc_{k}_ext']['bb_hi'], EXT_LOD, 250)
    for n, (fl, sp) in LEAF.items():
        a = MM.base(arches, n, D[n]['bb_lo'], D[n]['bb_hi'], 150, 80, phys=True); a.find('flags').set('value', str(fl)); a.find('specialAttribute').set('value', str(sp))
    tv = FK.OWN['vc_tv'][0]; MM.base(arches, 'vc_tv', tv[:3], tv[3:], 120, 60); shutil.copy2(TV if TV.exists() else TV2, ST / 'vc_tv.ydr')
    mr = FK.OWN['vc_mirror'][0]; MM.base(arches, 'vc_mirror', [mr[0], -.005, mr[2]], [mr[3], .005, mr[5]], 60, 30); shutil.copy2(MIRROR, ST / 'vc_mirror.ydr')
    MM._close(root, 'vc_bld', XO); compile_('vc_bld', 'ytyp')
    # the map entities: shells and the roll-up doors
    ents = []
    for k, b in B.items():
        pc = PLAN[k].PC; h = math.radians(pc['h']); ents.append((f'vc_{k}_ext', (*pc['c'], 0.0), pc['h'], EXT_LOD, 32))
        for d in b['doors_ext']: ents.append((d['model'], (pc['c'][0] + d['u'] * math.cos(h) - d['v'] * math.sin(h), pc['c'][1] + d['u'] * math.sin(h) + d['v'] * math.cos(h), d['z']), pc['h'] + d['heading'], 200, MAP_DOOR))
    plain_ymap('vc_bld', ents, D, 84000)
    compile_('vc_bld', 'ymap')
    # the MLOs
    inter = []; out = {}
    ang, (du, dv) = PW.rel(); ca, sa = math.cos(ang), math.sin(ang); X = lambda p: (du + p[0] * ca - p[1] * sa, dv + p[0] * sa + p[1] * ca, p[2])
    for k, guid in (('house', 85000), ('works', 87000), ('gate', 89000)):
        rooms, portals, props = [], [], []
        for src, f, hd in ((k, lambda p: tuple(p), 0.0),) + ((('barn', X, math.degrees(ang)),) if k == 'works' else ()):
            b = B[src]; base = len(portals)
            for n, i in b['ids'].items():
                d = b['drawables'][f'vc_{n}']; lo, hi = d['bb_lo'], d['bb_hi']; cs = [f((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
                rooms.append(dict(id=i, name=n, drawable=f'vc_{n}', own_lo=lo, own_hi=hi, pos=f((0, 0, 0)), heading=hd, bb_lo=[min(c[j] for c in cs) for j in range(3)], bb_hi=[max(c[j] for c in cs) for j in range(3)]))
            portals += [{'from': p['frm'], 'to': p['to'], 'flags': p.get('flags', 0), 'corners': [f(c) for c in p['corners']]} for p in b['portals']]
            props += [dict(p, pos=f(p['pos']), heading=p['heading'] + hd, **({'portal': p['portal'] + base} if p.get('portal') is not None else {})) for p in b['props']]
        assert len({r['id'] for r in rooms}) == len(rooms) <= 31
        for p in props: assert p['model'] in LEAF or p['model'] in FK.OWN or p['model'].startswith('vc_hp_') or p['model'] in FK.VAN, p['model']
        lo, hi, exits, n = mlo(f'vc_{k}', rooms, portals, props, guid); pc = PLAN[k].PC
        MM.ymap(f'vc_{k}_milo_', 'mlo', [(f'vc_{k}', lo, hi)], (*pc['c'], 0.0), pc['h'], XO, guid + 1800, 500, 300, exits=exits)
        compile_(f'vc_{k}', 'ytyp'); compile_(f'vc_{k}_milo_', 'ymap')
        deps = sorted({FK.VAN[p['model']][6] for p in props if p['model'] in FK.VAN} | {'vc_hp_' + FK.C9['c9hp_' + p['model'][6:]]['cat'] for p in props if p['model'].startswith('vc_hp_')} | {'vc_bld'})
        inter.append({'name': f'vc_{k}', 'deps': deps, 'bounds': [f'vc_{k}'] + (['vc_works_barn'] if k == 'works' else [])}); out[k] = {'rooms': len(rooms), 'entities': n, 'exits': exits, 'portals': len(portals), 'deps': len(deps)}
    hp = ship_hp({p['model'] for b in B.values() for p in b['props'] if p['model'].startswith('vc_hp_')})
    json.dump(inter, open(XO / 'mlo_interiors.json', 'w'), indent=1)
    (RES / 'mlo-data.json').write_text(json.dumps([{'name': I['name'], 'position': [*PLAN[I['name'][3:]].PC['c'], 0.0], 'heading': PLAN[I['name'][3:]].PC['h'], 'bounds': I['bounds']} for I in inter], indent=1))
    print('BLD_META_PASS', json.dumps({**out, 'hp_files': hp, 'stream': len(list(ST.iterdir())), 'MB': round(sum(f.stat().st_size for f in ST.iterdir()) / 1e6, 1)}))


def plain_ymap(name, ents, D, guid0, stream=EXT_LOD):
    ym = ET.parse(MM.SRC / 'ss1_11_interior_v_rockclub_milo_.ymap.xml').getroot(); ym.find('name').text = name; ym.find('parent').text = None
    es = ym.find('entities'); proto = copy.deepcopy(es[0])
    for c in list(es): es.remove(c)
    wlo, whi = [1e9] * 3, [-1e9] * 3
    for i, (arch, pos, hd, lod, flags) in enumerate(ents):
        e = copy.deepcopy(proto); es.append(e); e.set('type', 'CEntityDef'); e.find('archetypeName').text = arch; e.find('guid').set('value', str(guid0 + i)); MM.setvec(e.find('position'), pos); h = math.radians(hd)
        for k, v in zip('xyzw', (0.0, 0.0, -math.sin(h / 2), math.cos(h / 2))): e.find('rotation').set(k, f'{v:.7f}')
        for t in ('defaultEntitySets', 'numExitPortals', 'MLOInstflags', 'groupId', 'floorId'):
            c = e.find(t)
            if c is not None: e.remove(c)
        for t, v in (('parentIndex', -1), ('lodDist', lod), ('flags', flags)): e.find(t).set('value', str(v))
        e.find('lodLevel').text = 'LODTYPES_DEPTH_ORPHANHD'; a, b = MM.world_box(pos, h, D[arch]['bb_lo'], D[arch]['bb_hi']); wlo = [min(x, y) for x, y in zip(wlo, a)]; whi = [max(x, y) for x, y in zip(whi, b)]
    for c in list(ym.find('physicsDictionaries')): ym.find('physicsDictionaries').remove(c)
    MM.setvec(ym.find('entitiesExtentsMin'), wlo); MM.setvec(ym.find('entitiesExtentsMax'), whi)
    MM.setvec(ym.find('streamingExtentsMin'), [v - stream for v in wlo]); MM.setvec(ym.find('streamingExtentsMax'), [v + stream for v in whi]); ym.find('contentFlags').set('value', '1'); MM.write(ym, XO / f'{name}.ymap.xml')


if __name__ == '__main__': main()
