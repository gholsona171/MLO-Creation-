"""Block Party built into the club (life.py is the one list; the drawings used the same one): the materials, our own pieces (stage, dance
floor, truss, photo walls, bottle cabinets, studio desk, booth, stalls ...), the pictures, the glass, every light at its fixture, Rockstar's furniture as MLO
entities, and collision for the pieces Rockstar gives none (../vanilla/life/arch.tsv). build.py calls materials() and build()."""
import math, numpy as np
from pathlib import Path
import bpy
from mathutils import Vector
import life as L, fit as F
T = Path(__file__).resolve().parent; VIOLET = L.VIOLET
HALL = ('hall', 'mezz'); ROOM = lambda r: 'lifehall' if r in HALL else 'lifeclub'
# collision of ours: no collision of its own (arch.tsv), or one the game does not use on a placed entity (no static flag): the planter
PLANTER, BOOTH, ROPE = 'ch_prop_ch_planter_01', 'ch_chint09_seating_booth', 'vw_prop_vw_barrier_rope_01a'
OWN = (PLANTER, ROPE)                                       # (the rope's own collision lets people through: walked, rig 2026-11-30)
SMALL = 30                                                  # draw distance of what stands on tables and shelves; everything else 80


def materials(TK):
    M = TK.MAT; f = TK.flat
    M['shopwall'] = f('BB club wall', (.075, .068, .09), .03, .05)          # the hall's walls: near black, a little violet (the game shows about twice what the drawing did: rig 2026-11-30)
    M['plaster'] = f('BB lounge wall', (.10, .07, .14), .03, .05)         # the clubhouse's: dark violet
    M['ceil'] = f('BB ceiling', (.055, .055, .06), .03, .03)                  # matte, as the hall's
    M['bronze'] = M['brass'] = f('BB rail steel', (.36, .36, .38), .05, .4)
    M['l_carpet'] = f('BB carpet', (.11, .03, .19), .10, .02); M['washfloor'] = f('BB wash floor', (.22, .22, .225), .10, .10); M['l_foam'] = f('BB foam', (.13, .13, .14), .12, .02); M['l_stall'] = f('BB stall', (.24, .235, .25), .03, .15)
    M['glowV'] = f('BB glow violet', (.66, .40, 1.0), 0, 0, True, 4.0); M['glowB'] = f('BB glow blue', (.25, .48, 1.0), 0, 0, True, 4.0); M['glowP'] = f('BB glow pink', (1.0, .22, .55), 0, 0, True, 4.0)
    M['tileV'] = f('BB tile violet', (.62, .38, .95), 0, .2, True, 1.6); M['tileB'] = f('BB tile blue', (.24, .45, .95), 0, .2, True, 1.6); M['tileP'] = f('BB tile pink', (.95, .30, .42), 0, .2, True, 1.6); M['tileD'] = f('BB tile dark', (.05, .05, .06), 0, .6)


NAME = {'carpet': 'l_carpet', 'foam': 'l_foam', 'stall': 'l_stall', 'oak': 'l_stall'}


def picture(TK, tex, emis):
    key = f'BB pic {tex}{" lit" if emis else ""}'
    if key not in TK.MAT:
        im = bpy.data.images.load(str(T.parent / 'tex' / 'life' / f'{tex}.png')); w, h = im.size; p2 = lambda n: 2 ** int(math.log2(n)); w, h = min(p2(w), 2048), min(p2(h), 1024)
        im.scale(w, h); px = np.array(im.pixels[:], np.float32).reshape(h, w, 4); bpy.data.images.remove(im); px[..., 3] = 1
        m = TK.tex_mat(key, px, emis, 1.6, .2); m['preserve_authored_uv'] = True; TK.KEEP.add(m.name); TK.MAT[key] = m
    return TK.MAT[key]


def bounds_boxes(it):
    """collision of one piece of furniture that has none: [(8 corners)], from its own footprint, its back to +y of its heading."""
    bx, bz = it['poly'], (it['bot'], it['top']); a = math.radians(it['h']); cx, cy = sum(p[0] for p in bx) / 4, sum(p[1] for p in bx) / 4
    loc = [L.rot(p[0] - cx, p[1] - cy, -it['h']) for p in bx]; hw, hd = max(abs(q[0]) for q in loc), max(abs(q[1]) for q in loc)
    def solid(u0, u1, v0, v1, z0, z1): return [(cx + L.rot(u, v, it['h'])[0], cy + L.rot(u, v, it['h'])[1], z) for z in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    z0, z1 = bz
    if it['model'] == BOOTH:                                # the seat, the back, the two ends (open to the front)
        return [solid(-hw, hw, hd - .75, hd, z0, z0 + .45), solid(-hw, hw, hd - .22, hd, z0 + .45, z1), solid(-hw, -hw + .18, -hd, hd - .22, z0, z1), solid(hw - .18, hw, -hd, hd - .22, z0, z1)]
    if it['model'] == PLANTER: r = .24; return [solid(-r, r, -r, r, z0, z0 + .95)]
    if it['model'] == ROPE: return [solid(-hw, hw, -.06, .06, z0, z0 + .95)] if hw > hd else [solid(-.06, .06, -hd, hd, z0, z0 + .95)]
    return [solid(-hw, hw, -hd, hd, z0, z1)]


def build(TK, G):
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]; n = dict(solids=0, cols=0, panes=0, pics=0, lights=0, props=0, boxed=[])
    for s in L.SOLIDS:
        r = ROOM(s['room'])
        if s['mat']: TK.mesh(r, s['verts'], s['faces'], NAME.get(s['mat'], s['mat']), False, 'life'); n['solids'] += 1
        if s['col']: G.colsolid(r, s['verts'], s['faces']); n['cols'] += 1
    for s in L.PANES:
        r = ROOM(s['room']); TK.glass_pane(r, s['pts'], 'winglass'); n['panes'] += 1
        a, b = s['pts'][0], s['pts'][1]; d = math.dist(a[:2], b[:2]); ox, oy = -(b[1] - a[1]) / d * .03, (b[0] - a[0]) / d * .03; z0, z1 = a[2], s['pts'][2][2]
        if s['col']: G.colsolid(r, [(x, y, z) for z in (z0, z1) for x, y in ((a[0] - ox, a[1] - oy), (b[0] - ox, b[1] - oy), (b[0] + ox, b[1] + oy), (a[0] + ox, a[1] + oy))], faces); n['cols'] += 1
    for s in L.PICS: F.quad(TK, ROOM(s['room']), s['pts'], picture(TK, s['tex'], s['emis']), 'life_pic'); n['pics'] += 1
    for room, x, y, z, e, fo, rgb in L.LIGHTS: TK.LIGHTS[ROOM(room)].append((x, y, z, e, fo, rgb)); n['lights'] += 1
    A = {r[0]: r for r in (q.split('\t') for q in (T.parent / 'vanilla' / 'life' / 'arch.tsv').read_text(encoding='utf-8-sig').split('\n')) if len(r) > 4}
    for it in L.PROPS:
        G.PROPS.append({'room': TK.ROOM[ROOM(it['room'])], 'model': it['model'], 'pos': tuple(it['pos']), 'heading': it['heading'], 'life': True, 'lod': SMALL if it['kind'] == 'on' and it['top'] - it['bot'] < .7 else 80}); n['props'] += 1
        if it['kind'] in ('floor', 'seat') and (A[it['model']][3] == '0' or it['model'] in OWN):
            n['boxed'].append([it['model'], round(it['x'], 2), round(it['y'], 2)])
            for vs in bounds_boxes(it): G.colsolid(ROOM(it['room']), vs, faces); n['cols'] += 1
    assert n['props'] == len(L.PROPS) and n['lights'] == len(L.LIGHTS)
    return n
