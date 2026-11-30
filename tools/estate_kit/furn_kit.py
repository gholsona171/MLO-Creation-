"""Furniture by rule: every piece placed by its bounding box (centre where it is asked for, back to a wall, or standing on another piece),
never by its pivot. A piece's front is its -Y side: heading 0 = front to -v, 90 = +u, 180 = +v, 270 = -u. Sizes: survey/props_b3258.json
(vanilla, exact bounds + ytyp of the server's own build) and C9_HousingProps (our own pack, shipped as static vc_hp_* copies). Names starting 'H:' = our pack."""
import json, math
from pathlib import Path
from plan_kit import LN
T = Path(__file__).resolve().parent
VAN = json.load(open(T.parent / 'survey' / 'props_b3258.json', encoding='utf-8-sig'))   # prop_dump.ps1: every archetype of the build
C9 = json.load(open(r'C:\Users\anton\Documents\Codex\graveyard_towyard\survey\c9hp_catalog.json'))
HP = json.load(open(T.parent / 'survey' / 'hp_bounds.json'))                # hp_bounds.py: our pack's real boxes
OWN = {'vc_tv': ([-2.01, -.0953, 0, 2.01, 0, 2.282], 'vc_props'), 'vc_mirror': ([-.5, 0, -.5, .5, 0, .5], 'vc_props')}
MIRRORS, MEDIA = [], []                                                     # (building, room, side, t, z, w, h, mat, flags); (building, room, u0, u1, back v, z0)
MIRROR_FLAGS = 4
FACE = {'S': 0.0, 'E': 90.0, 'N': 180.0, 'W': 270.0}                        # heading for a front that looks that way
BACK = {'N': 0.0, 'S': 180.0, 'E': 270.0, 'W': 90.0}                        # back against that wall
PLACED = {}                                                                 # building -> items


def bb(m):
    if m.startswith('H:'):
        return HP[m[2:]]
    if m in OWN: return OWN[m][0]
    assert m in VAN, f'{m} is not in the prop catalogue'
    return VAN[m][:6]


def ytyp(m): return OWN[m][1] if m in OWN else VAN[m][6]
def model(m): return 'vc_hp_' + m[2:] if m.startswith('H:') else m


class Room:
    def __init__(s, bld, plan, name, z=None, rect=None):
        s.bld, s.P, s.n = bld, plan, name; r = plan.rooms[name]; s.u0, s.u1, s.v0, s.v1 = rect or plan.inner(r); s.z = r['z0'] if z is None else z
        s.items = PLACED.setdefault(bld, [])

    def put(s, m, cu, cv, h=0.0, z=0.0, kind='floor', sc=1.0, off=None):
        """the piece's bounding-box centre at (cu, cv), its underside z over the floor; heading h."""
        b = [x * sc for x in bb(m)]; a = math.radians(h); ca, sa = math.cos(a), math.sin(a)
        mx, my = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2; pu, pv = cu - (mx * ca - my * sa), cv - (mx * sa + my * ca)
        hw, hd = (b[3] - b[0]) / 2, (b[4] - b[1]) / 2
        poly = [(cu + x * ca - y * sa, cv + x * sa + y * ca) for x, y in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
        it = dict(room=s.n, model=m, u=pu, v=pv, z=s.z + z - b[2], h=h % 360, kind=kind, poly=poly, bot=s.z + z, top=s.z + z + b[5] - b[2], cu=cu, cv=cv, w=2 * hw, d=2 * hd, sc=sc, rz=s.z)
        if 'sofacorn' in m:                                                     # an L: its corner is at the back right (+x, +y), arms 1.15 m deep
            D = 1.15; it['shape'] = [(cu + x * ca - y * sa, cv + x * sa + y * ca) for x, y in ((-hw, hd - D), (hw - D, hd - D), (hw - D, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
        s.items.append(it); return it

    def wall(s, side, t, m, z=0.0, kind=None, out=0.0, sc=1.0, turn=0):
        """back to that wall, centred at t along it; turn = extra heading for models whose front is not -Y."""
        b = [x * sc for x in bb(m)]; w, d = b[3] - b[0], b[4] - b[1]
        if turn % 180: w, d = d, w
        k = d / 2 + out + .004; h = BACK[side] + turn
        c = {'N': (t, s.v1 - k), 'S': (t, s.v0 + k), 'E': (s.u1 - k, t), 'W': (s.u0 + k, t)}[side]
        return s.put(m, *c, h, z, kind or ('wall' if z > .25 else 'floor'), sc)

    def on(s, base, m, x=0.0, y=0.0, h=0.0, top=None, sc=1.0):
        """on a piece: x to its right, y toward its back (its own frame), heading relative to it; top = the surface over the floor."""
        a = math.radians(base['h']); cu, cv = base['cu'] + x * math.cos(a) - y * math.sin(a), base['cv'] + x * math.sin(a) + y * math.cos(a)
        return s.put(m, cu, cv, base['h'] + h, (base['top'] - s.z) if top is None else top, 'on', sc)

    def mirror(s, side, t, z, w, h, mat='frame', flags=None):
        """a framed mirror flat on that wall, its glass w x h centred at t, its lower edge z over the floor: our own panel (its own entity) + a mirror portal (furnish.built)."""
        at = {'N': s.v1, 'S': s.v0, 'E': s.u1, 'W': s.u0}[side]; sg = 1 if side in 'WS' else -1; c = at + sg * .034; u, v = (c, t) if side in 'EW' else (t, c)
        q = ((t - w / 2 - .03, min(at, at + sg * .05)), (t + w / 2 + .03, max(at, at + sg * .05))); poly = [(q[i][0], q[j][1]) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
        if side in 'EW': poly = [(b, a) for a, b in poly]
        s.items.append(dict(room=s.n, model='vc_mirror', u=u, v=v, z=s.z + z + h / 2, h=BACK[side], kind='wall', poly=poly, bot=s.z + z - .03, top=s.z + z + h + .03, cu=u, cv=v, w=w, d=.05, sc=1.0, rz=s.z, scale=(w, h)))
        MIRRORS.append((s.bld, s.n, side, t, s.z + z, w, h, at, sg, mat, MIRROR_FLAGS if flags is None else flags))

    def media(s, u0, u1, v):
        """a walnut media wall standing in the room, its back face at v, looking to +v: a panel with a television hung on it, a low console under it (furnish.built)."""
        MEDIA.append((s.bld, s.n, u0, u1, v, s.z)); poly = [(u0 - .1, v), (u1 + .1, v), (u1 + .1, v + .56), (u0 - .1, v + .56)]
        s.items.append(dict(room=s.n, model='#media', kind='floor', poly=poly, bot=s.z, top=s.z + 2.25, cu=(u0 + u1) / 2, cv=v + .28, w=u1 - u0 + .2, d=.56, sc=1, rz=s.z, h=180.0, u=0, v=0, z=0))

    def rug(s, m, cu, cv, h=0.0, sc=1.0): return s.put(m, cu, cv, h, .012, 'rug', sc)

    def seats(s, table, m, n, side, gap=.10, tuck=.12):
        """n chairs along one long side of a table ('front' / 'back' / 'left' / 'right'), facing it."""
        b = bb(m); d = b[4] - b[1]; L, D = (table['w'], table['d']) if side in ('front', 'back') else (table['d'], table['w'])
        for i in range(n):
            t = -L / 2 + L * (i + .5) / n; o = D / 2 + d / 2 - tuck
            x, y, h = {'front': (t, -o, 180), 'back': (t, o, 0), 'left': (-o, t, 90), 'right': (o, t, 270)}[side]
            a = math.radians(table['h']); s.put(m, table['cu'] + x * math.cos(a) - y * math.sin(a), table['cv'] + x * math.sin(a) + y * math.cos(a), table['h'] + h, 0, 'seat')


# ---------------------------------------------------------------- pieces made in the kit (furnish.built draws them)
COUNTERS, SHELVES = [], []
COUNTER = COUNTERS


def SHELF(bld, r, side, t, w, d, h, levels, mat, fill, glow=False, z0=0.0):
    """a loaded shelf unit against a wall: fill = [(model, pitch)] cycled along every level (levels step out of phase)."""
    SHELVES.append((bld, r.n, side, t, w, d, h, levels, mat, glow, z0)); sg = {'W': 1, 'E': -1, 'S': 1, 'N': -1}[side]
    at = {'W': r.u0, 'E': r.u1, 'S': r.v0, 'N': r.v1}[side]; rect = (t - w / 2, t + w / 2) + tuple(sorted((at, at + sg * d)))
    poly = [(rect[0], rect[2]), (rect[1], rect[2]), (rect[1], rect[3]), (rect[0], rect[3])] if side in 'SN' else [(rect[2], rect[0]), (rect[3], rect[0]), (rect[3], rect[1]), (rect[2], rect[1])]
    r.items.append(dict(room=r.n, model='#shelf', kind='floor', poly=poly, bot=r.z + z0, top=r.z + z0 + h, cu=sum(p[0] for p in poly) / 4, cv=sum(p[1] for p in poly) / 4, w=w, d=d, sc=1, rz=r.z, h=BACK[side], u=0, v=0, z=0))
    if not fill: return
    n0 = len(r.items)
    for k in range(levels):
        q = -w / 2 + .08; i = k * 2; gap = (h - .035) / levels - .05
        while True:
            m, pitch = fill[i % len(fill)]; i += 1
            if i > k * 2 + 400 or q + pitch > w / 2 - .06: break
            b = bb(m)
            if b[5] - b[2] > gap or b[4] - b[1] > d - .06: continue
            r.put(m, *((t + q + pitch / 2, at + sg * (d / 2 + .01)) if side in 'SN' else (at + sg * (d / 2 + .01), t + q + pitch / 2)), BACK[side] + ((i * 37) % 9 - 4), z0 + (h - .035) * k / levels + .037, 'on'); q += pitch
    assert len(r.items) - n0 >= levels, f'{bld} {r.n}: a bare shelf (nothing in its fill fits {d} deep, {h} / {levels} high)'


def ytyp_ok(m): return m.startswith('H:') or bool(ytyp(m))


# ---------------------------------------------------------------- what the builder takes
SEATS = ('sofa', 'chair', 'stool', 'bench', 'couch', 'armchair', 'bed', 'lounger', 'sectional', 'loveseat', 'ottoman', 'pouf', 'daybed', 'recliner', 'seat')
NOCOL = ('plant', 'lamp', 'rug', 'flower', 'vase', 'curtain', 'shower')


def entities(bld, ids):
    out = []
    for it in PLACED.get(bld, []):
        if it['model'].startswith('#'): continue
        e = dict(room=ids[it['room']], model=model(it['model']), pos=[round(it['u'], 4), round(it['v'], 4), round(it['z'], 4)], heading=round(it['h'], 2))
        if 'scale' in it or it['sc'] != 1.0: e['scale'] = it.get('scale') or it['sc']
        out.append(e)
    return out


def colliders(bld):
    """a backup box per standing piece at a square heading (seats to seat height)."""
    out = []
    for it in PLACED.get(bld, []):
        if 'shape' in it or it['kind'] not in ('floor', 'seat') or it['model'].startswith('#') or any(k in it['model'] for k in NOCOL) or abs(it['h'] / 90 - round(it['h'] / 90)) > .01: continue
        us, vs = [p[0] for p in it['poly']], [p[1] for p in it['poly']]; h = it['top'] - it['bot']
        if h < .15 or it['bot'] > it['rz'] + .3: continue
        if any(k in it['model'] for k in SEATS): h = min(h, .45)
        out.append((it['room'], (min(us), min(vs), it['bot']), (max(us), max(vs), it['bot'] + h)))
    return out


# ---------------------------------------------------------------- checks (needs shapely: run furnish.py)
def check(bld, P, zones=()):
    """leaves its room / stands in a wall; two standing pieces in one another; blocks a doorway; tall piece before a window; keep-clear zones."""
    from shapely.geometry import Polygon, box
    bad = []; IT = PLACED.get(bld, []); poly = [Polygon(i.get('shape', i['poly'])) for i in IT]
    for i, it in enumerate(IT):
        r = P.rooms[it['room']]; u0, u1, v0, v1 = P.inner(r); c = P.ceil(r); zc = c if not callable(c) else 1e9
        if not box(u0 - .01, v0 - .01, u1 + .01, v1 + .01).contains(poly[i]): bad.append((it['room'], it['model'], 'leaves its room', [round(x, 2) for x in poly[i].bounds], [round(x, 2) for x in (u0, v0, u1, v1)]))
        if it['model'] == 'vc_mirror' and not (it['bot'] - it['rz'] < 1.2 and 1.75 < it['top'] - it['rz'] < 2.35): bad.append((it['room'], it['model'], 'nobody sees himself in it', round(it['bot'] - it['rz'], 2), round(it['top'] - it['rz'], 2)))
        if it['sc'] != 1.0 and it['model'] in VAN and VAN[it['model']][-1] != 'ASSET_TYPE_DRAWABLE': bad.append((it['room'], it['model'], 'a fragment cannot be scaled'))
        if it['top'] > zc + .01 and it['bot'] < zc - .6: bad.append((it['room'], it['model'], 'through the ceiling', round(it['top'] - zc, 2)))
    solid = [i for i, it in enumerate(IT) if it['kind'] in ('floor', 'seat', 'wall')]
    for a, i in enumerate(solid):
        for j in solid[a + 1:]:
            A, B = IT[i], IT[j]
            if A['room'] != B['room'] or min(A['top'], B['top']) - max(A['bot'], B['bot']) < .02: continue
            ov = poly[i].intersection(poly[j]).area
            lim = .12 if 'seat' in (A['kind'], B['kind']) else .004
            if ov > lim: bad.append((A['room'], A['model'], 'in', B['model'], round(ov, 3)))
    for o in P.openings:
        for n, side in o['rooms']:
            r = P.rooms[n]; a, b = o['s0'], o['s1']; dp = {'door': .95, 'open': .7, 'slider': .8, 'front': 1.3, 'roll': 1.2, 'tool': 1.0, 'single': 1.0, 'hole': .9}.get(o['kind'])
            if o['kind'] == 'slider': a, b = (b - 1.6, b) if side in 'NW' else (a, a + 1.6)
            u0, u1, v0, v1 = P.inner(r); tall = o['kind'] in ('glass', 'gglass') or o['kind'] == 'slider'
            z = lambda d: {'N': box(a, v1 - d, b, v1), 'S': box(a, v0, b, v0 + d), 'E': box(u1 - d, a, u1, b), 'W': box(u0, a, u0 + d, b)}[side]
            for i in solid:
                it = IT[i]
                if it['room'] != n or it['bot'] > o['z0'] + 2.0 or it['top'] < o['z0'] + .02: continue
                if dp and poly[i].intersection(z(dp)).area > .01: bad.append((n, it['model'], 'blocks a', o['kind'], round(o['s0'], 2), side))
                elif tall and it['kind'] != 'seat' and it['top'] > max(o['z0'], it['rz']) + 1.0 and 'plant' not in it['model'] and 'lamp' not in it['model'] and poly[i].intersection(z(.5)).area > .02: bad.append((n, it['model'], 'stands before a window', side, round(o['s0'], 2)))
    for n, q, why in zones:
        for i in solid:
            if IT[i]['room'] == n and poly[i].intersection(box(*q)).area > .01: bad.append((n, IT[i]['model'], why))
    return bad


def sheet(bld, P, out):
    from PIL import Image, ImageDraw, ImageFont
    S = 46; f = ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf', 11); lv = sorted({round(r['z0'], 2) for r in P.rooms.values()}); ims = []
    us = [r['rect'][k] for r in P.rooms.values() for k in (0, 1)]; vs = [r['rect'][k] for r in P.rooms.values() for k in (2, 3)]; U0, U1, V0, V1 = min(us) - .5, max(us) + .5, min(vs) - .5, max(vs) + .5
    for z in lv:
        im = Image.new('RGB', (int((U1 - U0) * S), int((V1 - V0) * S)), 'white'); d = ImageDraw.Draw(im); Q = lambda p: ((p[0] - U0) * S, (V1 - p[1]) * S)
        for n, r in P.rooms.items():
            if abs(r['z0'] - z) > .01: continue
            u0, u1, v0, v1 = P.inner(r); d.rectangle([Q((u0, v1)), Q((u1, v0))], outline=(60, 60, 60), width=3); d.text(Q((u0 + .1, v1 - .1)), n, font=f, fill=(150, 60, 60))
            for o in P.openings:
                if any(q[0] == n for q in o['rooms']) and o['z0'] < z + 2.2:
                    p = ((o['at'], o['s0']), (o['at'], o['s1'])) if o['ax'] == 'u' else ((o['s0'], o['at']), (o['s1'], o['at'])); d.line([Q(p[0]), Q(p[1])], fill=(230, 140, 30) if o['kind'] != 'glass' else (90, 170, 230), width=6)
        for it in PLACED.get(bld, []):
            if abs(it['rz'] - z) > .01: continue
            col = {'rug': (210, 190, 220), 'wall': (200, 140, 40), 'on': (150, 170, 90), 'seat': (60, 130, 160)}.get(it['kind'], (40, 70, 150)); pts = [Q(p) for p in it['poly']]; d.line(pts + pts[:1], fill=col, width=2)
            if it['kind'] in ('floor', 'seat'):
                a = math.radians(it['h']); d.line([Q((it['cu'], it['cv'])), Q((it['cu'] + math.sin(a) * .35, it['cv'] - math.cos(a) * .35))], fill=(200, 40, 40), width=2)
            if it['kind'] == 'floor': d.text(Q((min(p[0] for p in it['poly']), it['cv'] + .1)), it['model'].replace('H:', '')[-18:], font=f, fill=(20, 20, 20))
        ims.append(im)
    W = sum(i.width for i in ims); H = max(i.height for i in ims); s = Image.new('RGB', (W, H), 'white'); x = 0
    for i in ims: s.paste(i, (x, 0)); x += i.width
    s.save(out)
