"""Draws a Plan (plan_kit.py) in Blender with Tower City's tc_kit: room linings, floors, ceilings (flat or vaulted), outer walls, stone
foot, slate gable roofs, black framed glass, doorways, portals, door leaves, light fixtures. Every part is cut from the same openings."""
import bpy, sys, math, json
import numpy as np
from pathlib import Path
T = Path(__file__).resolve().parent; sys.path[:0] = [str(T), r'C:\Users\anton\Documents\Codex\TowerCity\work']
import tc_kit as TK
from plan_kit import EX, LN, RT, SLATE
PORTALS, PROPS, DOORS_EXT = [], [], []
FAR = 120.0                                # beyond this the rooms are not drawn: dark panes stand behind the glass (drawable vc_<building>_far)
PL = .045                                  # the stone foot stands this proud of the render
WARM, SOFT, COOL = (1.0, .84, .64), (1.0, .92, .80), (.90, .95, 1.0)
LEAVES = {'vc_door': 'door', 'vc_front': 'front', 'vc_slider': 'slider', 'vc_roll': 'roll', 'vc_toolwall': 'toolwall', 'vc_recwall': 'recwall'}


def slate(rot):
    n = 1024; rng = np.random.default_rng(4); d = np.ones((n, n, 4), np.float32); h = np.zeros((n, n), np.float32); rows, cols = 18, 14     # 4 m tile
    ry = np.linspace(0, n, rows + 1).astype(int)
    for r in range(rows):
        off = (r % 2) * n / cols / 2 + rng.uniform(-6, 6)
        for c in range(cols):
            x0, x1 = int(off + c * n / cols), int(off + (c + 1) * n / cols); xi = np.arange(x0, x1) % n; y = np.arange(ry[r], ry[r + 1])
            g = rng.uniform(.165, .215); tint = np.array([.94, 1.0 + rng.uniform(-.01, .01), 1.12 + rng.uniform(-.02, .03)]) * g
            d[np.ix_(y, xi, range(3))] = tint; h[np.ix_(y, xi)] = np.linspace(1, .25, len(y))[:, None] + rng.uniform(-.08, .08)
            d[np.ix_(y, xi[:3], range(3))] *= .45; h[np.ix_(y, xi[:3])] = 0
        d[ry[r]:ry[r] + 4, :, :3] *= .4
    d[..., :3] *= (1 + .06 * rng.normal(0, 1, (n, n, 1))); d = np.clip(d, 0, 1)
    gy, gx = np.gradient(h * 5); nm = np.dstack([-gx, gy, np.ones_like(h)]); nm /= np.linalg.norm(nm, axis=2, keepdims=True); nn = np.ones((n, n, 4), np.float32); nn[..., :3] = nm * .5 + .5
    rough = np.full((n, n, 4), .6, np.float32)
    if rot: d, nn = np.rot90(d).copy(), np.rot90(nn).copy(); nn[..., 0], nn[..., 1] = nn[..., 1].copy(), 1 - nn[..., 0].copy()
    return TK.M.material('VC slate ' + 'vu'[rot], 'vc_slate_' + 'vu'[rot], d.astype(np.float32), nn.astype(np.float32), TK.M.spec_from(rough, .05, .3), .9, .25, 30)


def boards():
    d, n, s = TK._tinted('dark_wood', .46, .09, (1, .74, .52), .03, .18)
    return TK.M.material('VC timber', 'vc_timber', d, n, s, .6, .2, 25)


def materials():
    M, MAT = TK.M, TK.MAT
    d, n, r = M.maps('herringbone_parquet'); MAT['oak'] = M.material('VC oak parquet', 'vc_oak', d, n, M.spec_from(r, .1, .35), .5, .3, 40)
    tint = lambda key, asset, base, amp, rgb, lo, hi, bump=.4, spec=.1, fall=20: MAT.__setitem__(key, M.material('VC ' + key, 'vc_' + key, *TK._tinted(asset, base, amp, rgb, lo, hi), bump, spec, fall))
    tint('render', 'grey_plaster', .90, .02, (.985, .995, 1.0), .02, .08, .5, .05)
    MAT['timber'] = boards()                                                    # boards: soffits and bands
    tint('beam', 'dark_wood', .44, .07, (1, .74, .52), .03, .18, .6, .2, 25)     # one piece of timber: beams, treads, mantel
    d, n, r = M.maps('black_walnut_veneer_01'); x = M.norm(M.lum(d)); d[..., :3] = np.clip(np.array([.30, .205, .135]) * (1 + .22 * x)[..., None], 0, 1); MAT['walnut'] = M.material('VC walnut', 'vc_walnut', d, n, M.spec_from(r, .06, .25), .5, .2, 40)
    d, n, r = (np.tile(p.reshape(p.shape[0] // 4, 4, p.shape[1] // 4, 4, 4).mean((1, 3)), (4, 4, 1)) for p in M.maps('dirty_carpet')); x = M.norm(M.lum(d))      # (the photo is 1 m of carpet)
    for key, base, amp, rgb in (('greycarpet', .34, .035, (1, .985, .965)), ('felt', .13, .02, (1, 1, 1.12))):
        e = d.copy(); e[..., :3] = np.clip(base + x * amp, 0, 1)[..., None] * np.array(rgb); MAT[key] = M.material('VC ' + key, 'vc_' + key, e, n, M.spec_from(r, 0, .02), .5, .02, 8)
    tint('shopwall', 'grey_plaster', .66, .02, (1, .96, .89), .03, .1)
    tint('wall', 'concrete_wall_006', .46, .04, (1, .985, .965), .02, .08, .8, .06)
    tint('cream', 'marble_01', .74, .05, (1, .97, .92), .1, .35, .4, .25, 60)
    d, n, s = TK._tinted('dark_wood', .58, .08, (1, .80, .56), .05, .25); MAT['oakpanel'] = M.material('VC oak panel', 'vc_oakpanel', d, n, s, .5, .2, 30)
    MAT['charcoal'] = TK.flat('VC charcoal', (.075, .075, .08), .02, .03)
    MAT['frame'] = TK.flat('VC black frame', (.03, .03, .032), .02, .35)
    MAT['winglass'] = TK.clear_glass('VC window glass', (.40, .48, .52), .22)
    MAT['trim'] = TK.flat('VC door trim', (.05, .05, .052), .02, .15)
    MAT['epoxy'] = TK.flat('VC workshop floor', (.30, .31, .32), .03, .22)
    MAT['labtile'] = TK.flat('VC lab wall', (.80, .83, .83), .02, .10)
    MAT['ledr'] = TK.flat('VC led red', (1.0, .10, .22), 0, 0, True, 5.0); MAT['ledb'] = TK.flat('VC led blue', (.15, .45, 1.0), 0, 0, True, 5.0); MAT['ledp'] = TK.flat('VC led violet', (.62, .16, 1.0), 0, 0, True, 5.0)
    MAT['redpaint'] = TK.flat('VC red paint', (.45, .03, .03), .03, .4); MAT['orange'] = TK.flat('VC lift orange', (.75, .30, .04), .03, .4)
    MAT['slate_u'], MAT['slate_v'] = slate(0), slate(1)                         # (_u: courses run along u)
    import struct_mats                                                          # the vineyard's own stone (shared with the walls)
    MAT['vstone'] = struct_mats.stone(TK)


# ---------------------------------------------------------------- walls
def emit(key, ax, c0, c1, a, b, z0, z1, mat, col=True):
    """a piece of wall: plane axis ax, across c0..c1, along a..b, heights z0 / z1 = numbers or functions of the run."""
    if not callable(z0) and not callable(z1):
        if z1 - z0 < 1e-4 or b - a < 1e-4: return
        if ax == 'v': TK.box(key, (a, c0, z0), (b, c1, z1), mat, col)
        else: TK.box(key, (c0, a, z0), (c1, b, z1), mat, col)
        return
    f0 = z0 if callable(z0) else (lambda t: z0); f1 = z1 if callable(z1) else (lambda t: z1)
    if max(f1(a) - f0(a), f1(b) - f0(b)) < 1e-3 or b - a < 1e-4: return
    g1 = lambda t: max(f1(t), f0(t) + 5e-4)
    if ax == 'v': TK.prism(key, a, b, c0, c1, f0, g1, mat, col)
    else: TK.vprism(key, c0, c1, a, b, f0, g1, mat, col)


def wall(key, ax, c0, c1, s0, s1, z0, top, holes, mat, col=True):
    """holes = [(a, b, h0, h1)], heights numbers or functions; top likewise."""
    cuts = {s0, s1} | {c for h in holes for c in h[:2] if s0 < c < s1}
    for f in [top] + [h[3] for h in holes]:
        if callable(f) and s0 < f.mid < s1: cuts.add(f.mid)
    cuts = sorted(cuts); V = lambda f, t: f(t) if callable(f) else f
    if not any(callable(x) for x in [top] + [h[3] for h in holes]):
        for a, b, c, d in TK.rects_minus(s0, s1, z0, top, [(h[0], h[1], h[2], h[3]) for h in holes]): emit(key, ax, c0, c1, a, b, c, d, mat, col)
        return
    for a, b in zip(cuts, cuts[1:]):
        m = (a + b) / 2; hs = sorted([h for h in holes if h[0] < m < h[1]], key=lambda h: V(h[2], m)); cur = z0
        for h in hs:
            if V(h[2], m) > V(cur, m): emit(key, ax, c0, c1, a, b, cur, h[2], mat, col)
            cur = h[3]
        emit(key, ax, c0, c1, a, b, cur, top, mat, col)


def clip_top(f, z):
    """min(f, z): the opening's head inside a room whose ceiling is z (number or function)."""
    if not callable(f) and not callable(z): return min(f, z)
    if callable(f) and callable(z): return f                                    # (a gable hole lies under the vault by construction)
    if callable(f) and not callable(z): return z if f(f.mid) > z else f
    return f if f <= z(z.mid) else z


def sill0(o):
    """where a wall's hole starts under an opening: a floor's thickness lower where a sill / threshold block fills it."""
    return o['z0'] - (.30 if (len(o['rooms']) == 2 and o['kind'] != 'gglass') or o['kind'] in ('slider', 'front', 'roll', 'single', 'hole') else 0)


def sign(side): return 1 if side in 'WS' else -1                               # inward direction on the plane's axis


class Builder:
    def __init__(s, P):
        s.P = P

    def holes(s, ax, at):
        return [o for o in s.P.openings if o['ax'] == ax and abs(o['at'] - at) < 1e-6]

    # ---------------- the outside
    def blocks(s, skip_roof=()):
        P = s.P
        for n, b in P.blocks.items():
            own = b.get('own', 'NSEW'); top = P.top(n); z0 = P.F0 + .12; zf = P.F0 - P.foot; gy = b['roof'][0] == 'gy'
            if b['roof'][0] == 'none': continue
            for side, ax, at, s0, s1 in (('S', 'v', b['v0'], b['u0'], b['u1']), ('N', 'v', b['v1'], b['u0'], b['u1']), ('W', 'u', b['u0'], b['v0'], b['v1']), ('E', 'u', b['u1'], b['v0'], b['v1'])):
                if side not in own: continue
                sg = sign(side); c0, c1 = sorted((at, at + sg * EX)); f0, f1 = sorted((at - sg * PL, at + sg * EX))
                if side in 'EW': s0, s1 = s0 + (EX if 'S' in own else 0), s1 - (EX if 'N' in own else 0)
                gable = top and ((side in 'NS') == gy)
                if top is None: zt = b['eave'] - .25
                elif gable: zt = (lambda t, top=top: top(t) - SLATE); zt.mid = top.mid
                else: zt = b['eave'] - SLATE
                H = s.holes(ax, at)
                wall('ext', ax, c0, c1, s0, s1, z0, zt, [(o['s0'], o['s1'], max(sill0(o), z0 - .4), o['z1']) for o in H], 'render')
                e0, e1 = (PL if 'W' in own else -PL, PL if 'E' in own else -PL) if side in 'NS' else (0, 0)
                wall('ext', ax, f0, f1, s0 - e0, s1 + e1, zf, z0, [(o['s0'] - (.02 if o['kind'] == 'roll' else 0), o['s1'] + (.02 if o['kind'] == 'roll' else 0), sill0(o), o['z1'] if not callable(o['z1']) else z0 + 1) for o in H if o['z0'] < z0], 'vstone')
            if n not in skip_roof: s.roof(n, b, top)

    def roof(s, n, b, top, ov=.38, verge=.16):
        if top is None:
            u0, u1, v0, v1 = b['u0'], b['u1'], b['v0'], b['v1']; own = b.get('own', 'NSEW'); e = b['eave']
            o = lambda k: .55 if k in own else 0
            TK.box('ext', (u0 - o('W'), v0 - o('S'), e - .25), (u1 + o('E'), v1 + o('N'), e - .04), 'charcoal')
            TK.box('ext', (u0 - o('W') + .12 * ('W' in own), v0 - o('S') + .12, e - .04), (u1 + o('E') - .12 * ('E' in own), v1 + o('N') - .12, e), 'conc')
            for k, lo, hi in (('S', (u0 - o('W'), v0 - o('S')), (u1 + o('E'), v0 - o('S') + .12)), ('N', (u0 - o('W'), v1 + o('N') - .12), (u1 + o('E'), v1 + o('N')))):
                TK.box('ext', (*lo, e - .04), (*hi, e + .12), 'charcoal')
            for k, lo, hi in (('W', (u0 - o('W'), v0 - o('S') + .12), (u0 - o('W') + .12, v1 + o('N') - .12)), ('E', (u1 + o('E') - .12, v0 - o('S') + .12), (u1 + o('E'), v1 + o('N') - .12))):
                if k in own: TK.box('ext', (*lo, e - .04), (*hi, e + .12), 'charcoal')
            return
        gy = b['roof'][0] == 'gy'; m = 'slate_v' if gy else 'slate_u'
        a0, a1, l0, l1 = (b['u0'], b['u1'], b['v0'], b['v1']) if gy else (b['v0'], b['v1'], b['u0'], b['u1'])
        lin = lambda t: b['eave'] + top.slope * ((a1 - a0) / 2 - abs(t - top.mid))
        for p, q in ((a0 - ov, top.mid), (top.mid, a1 + ov)):
            f0, f1 = (lambda t: lin(t) - SLATE), lin
            if gy: TK.prism('ext', p, q, l0 - verge, l1 + verge, f0, f1, m)
            else: TK.vprism('ext', l0 - verge, l1 + verge, p, q, f0, f1, m)
        zr = lin(top.mid); w = .16                                              # ridge cap, gutters, verge boards
        R = (lambda x0, x1, y0, y1, z0, z1, mat: TK.box('ext', (x0, y0, z0), (x1, y1, z1), mat, False)) if gy else (lambda x0, x1, y0, y1, z0, z1, mat: TK.box('ext', (y0, x0, z0), (y1, x1, z1), mat, False))
        R(top.mid - w, top.mid + w, l0 - verge - .02, l1 + verge + .02, zr - .10, zr + .05, 'charcoal')
        for a, sg in ((a0 - ov, -1), (a1 + ov, 1)):
            x0, x1 = sorted((a, a + sg * .13)); R(x0, x1, l0 - verge, l1 + verge, lin(a) - .16, lin(a) - .03, 'frame')
        for a, sg in ((a0, -1), (a1, 1)):                                       # boxed eaves: white soffit closing the wall head to the slate
            x0, x1 = sorted((a, a + sg * .26)); R(x0, x1, l0, l1, lin(a + sg * ov) - .10, lin(a + sg * .27) - SLATE, 'render')
        for a in (a0 + .0, a1 - .0):                                            # downpipes at the corners
            sg = -1 if a == a0 else 1
            for l in (l0 + .5, l1 - .5):
                x0, x1 = sorted((a + sg * .03, a + sg * .12)); R(x0, x1, l - .045, l + .045, s.P.F0 + .12, lin(a) - top.slope * ov - .12, 'frame')

    # ---------------- the rooms
    def rooms(s):
        for n, r in s.P.rooms.items(): s.room(n, r)

    def room(s, n, r):
        P = s.P; u0, u1, v0, v1 = P.inner(r); z0 = r['z0']; c = P.ceil(r)
        TK.box(n, (u0, v0, z0 - .04), (u1, v1, z0), r['floor'], col=False) if not r.get('holes') else [TK.box(n, (a, d, z0 - .04), (b, e, z0), r['floor'], col=False) for a, b, d, e in TK.rects_minus(u0, u1, v0, v1, r['holes'])]
        for a, b, d, e in TK.rects_minus(*r['rect'], r.get('holes', [])):
            TK.box(n, (max(a, u0), max(d, v0), z0 - .24), (min(b, u1), min(e, v1), z0 - .04), 'conc', col=False); TK.colbox(n, (a, d, z0 - .30), (b, e, z0))
        for side, ax, at, s0, s1 in (('S', 'v', v0, u0, u1), ('N', 'v', v1, u0, u1), ('W', 'u', u0, v0, v1), ('E', 'u', u1, v0, v1)):
            if side in r.get('nowall', ''): continue
            sg = sign(side); c0, c1 = sorted((at - sg * LN, at))
            if side in 'NS': s0, s1 = s0 - LN, s1 + LN
            hs = [(o['s0'], o['s1'], max(sill0(o) if len(o['rooms']) == 2 else o['z0'], z0), clip_top(o['z1'], c)) for o in P.openings if any(q == (n, side) for q in o['rooms'])]
            zt = c if not callable(c) or c.ax != ax else c(at)                  # (a vault's side wall: up to the roof plane at its face)
            wall(n, ax, c0, c1, s0, s1, z0, zt, hs, r.get('sides', {}).get(side, r['wall']))
            if not r.get('bare'): s.skirting(n, r, side, ax, at, sg, s0, s1, hs)
        if callable(c):                                                         # vaulted: two boarded slopes and a ridge beam
            a0, a1, l0, l1 = (u0, u1, v0, v1) if c.ax == 'u' else (v0, v1, u0, u1)
            for p, q in ((a0 - LN + .015, c.mid), (c.mid, a1 + LN - .015)):
                if c.ax == 'u': TK.prism(n, p, q, l0 - LN + .015, l1 + LN - .015, c, lambda t: c(t) + .05, r['ceil'], col=False)
                else: TK.vprism(n, l0 - LN + .015, l1 + LN - .015, p, q, c, lambda t: c(t) + .05, r['ceil'], col=False)
        else:
            TK.box(n, (u0 - LN, v0 - LN, c), (u1 + LN, v1 + LN, c + .04), r['ceil'], col=False)

    def skirting(s, n, r, side, ax, at, sg, s0, s1, hs):
        c0, c1 = sorted((at, at + sg * .018)); z0 = r['z0']; cur = s0 + LN + .02; e = s1 - LN - .02
        for a, b in sorted((h[0] - .07, h[1] + .07) for h in hs if h[2] < z0 + .1) + [(e, e)]:
            if a - cur > .05: emit(n, ax, c0, c1, cur, min(a, e), z0, z0 + .11, 'trim' if r['wall'] in ('charcoal', 'walnut', 'felt') else 'plaster', False)
            cur = max(cur, b)

    # ---------------- openings
    def openings(s):
        for o in s.P.openings: s.opening(o)

    def depth(s, o):
        """the plane's crossing: (lowest coordinate, highest coordinate, outward side: -1 / +1 / 0 for a room on both sides)."""
        P = s.P; lo = hi = o['at']; low = high = None
        for n, sd in o['rooms']:
            k = P.off(P.rooms[n], sd)
            if sd in 'EN': lo = o['at'] - k; low = n
            else: hi = o['at'] + k; high = n
        ext = [b for b in P.blocks.values() for sd, ed, sg in (('W', b['u0'], 1), ('E', b['u1'], -1), ('S', b['v0'], 1), ('N', b['v1'], -1))
               if sd in b.get('own', 'NSEW') and (sd in 'WE') == (o['ax'] == 'u') and abs(ed - o['at']) < 1e-6]
        return lo, hi, low, high

    def opening(s, o):
        P = s.P; ax, at, a, b, k = o['ax'], o['at'], o['s0'], o['s1'], o['kind']; lo, hi, low, high = s.depth(o); z0, z1 = o['z0'], o['z1']
        key = low or high
        if k == 'hole': return                                                  # (cut only: the tunnel's two doorways, built by build_bld)
        if low and high:                                                       # room <-> room
            rl, rh = P.rooms[low], P.rooms[high]; pl = (lo + hi) / 2
            if hi - lo > .3:                                                    # a thick wall between two blocks: portal at the thin room's face
                pl = at
            PORTALS.append(dict(frm=rl['id'], to=rh['id'], corners=s.quad(ax, pl, a, b, z0, z1, 1), kind=k)); pi = len(PORTALS) - 1
            t = 'trim'
            for c, d in ((a, a + .04), (b - .04, b)): emit(key, ax, lo, hi, c, d, z0, z1, t, False)
            emit(key, ax, lo, hi, a + .04, b - .04, z1 - .05, z1, t, False); emit(key, ax, lo, hi, a, b, z0 - .28, z0, rl['floor'], False)
            TK.colbox(key, *(((a, lo, z0 - .3), (b, hi, z0)) if ax == 'v' else ((lo, a, z0 - .3), (hi, b, z0))))
            for rn, c0, c1 in ((low, lo - .015, lo), (high, hi, hi + .015)):
                for c, d in ((a - .07, a), (b, b + .07)): emit(rn, ax, c0, c1, c, d, z0, z1 + .07, t, False)
                emit(rn, ax, c0, c1, a, b, z1, z1 + .07, t, False)
            if k == 'door':
                z = z0 + 1.025; m = (lo + hi) / 2
                PROPS.append(dict(room=rl['id'], model='vc_door', pos=(m, a + .04, z) if ax == 'u' else (a + .04, m, z), heading=90.0 if ax == 'u' else 0.0, flags=TK.DOOR_FLAGS, portal=pi))
            if k == 'tool':                                                     # a sliding wall panel on the face of room o['face']
                fr = P.rooms[o['face']]; side = next(sd for n, sd in o['rooms'] if n == o['face']); s.slide_leaf(o, side, o['leaf'], 1.4, .05 + .03, pi, lo if side in 'EN' else hi)
            return
        n, side = o['rooms'][0]; sg = sign(side); r = P.rooms[n]; owned = P.owned(r, side)
        inner = at + sg * P.off(r, side); mid = at + sg * EX / 2
        for rn, sd in o['rooms']:                                               # one portal per room behind the opening (a tall gable: both storeys)
            rr = P.rooms[rn]; za, zb = P.zrange(rr); top = z1(z1.mid) if callable(z1) else z1
            PORTALS.append(dict(frm=rr['id'], to=0, corners=s.quad(ax, inner, a, b, max(z0, za), min(top, zb), -sg), kind=k))
        pi = len(PORTALS) - 1
        if k in ('glass', 'slider', 'gglass'): s.glazing(o, ax, mid, sg)
        if k in ('glass', 'slider', 'gglass', 'front'):
            for p, q in ((a, z1.mid), (z1.mid, b)) if callable(z1) else ((a, b),): emit('far', ax, *sorted((mid + sg * .06, mid + sg * .08)), p, q, z0, z1, 'darkglass', False)
        if k == 'slider': s.slide_leaf(o, side, 'vc_slider', 1.6, .12, pi, mid)
        if k == 'front':
            for c, d in ((a, a + .05), (b - .05, b)): emit('ext', ax, mid - .05, mid + .05, c, d, z0, z1, 'frame', False)
            emit('ext', ax, mid - .05, mid + .05, a + .05, b - .05, z1 - .05, z1, 'frame', False)
            z = z0 + (z1 - z0 - .06) / 2; q = (90.0 if ax == 'u' else 0.0)
            for hinge, h in ((a + .06, q), (b - .06, q + 180)): PROPS.append(dict(room=r['id'], model=o.get('leaf', 'vc_front'), pos=(mid, hinge, z) if ax == 'u' else (hinge, mid, z), heading=h, flags=TK.DOOR_FLAGS, portal=pi))
        if k == 'single':
            z = z0 + 1.025; PROPS.append(dict(room=r['id'], model='vc_door', pos=(mid, a + .04, z) if ax == 'u' else (a + .04, mid, z), heading=90.0 if ax == 'u' else 0.0, flags=TK.DOOR_FLAGS, portal=pi))
            for c, d in ((a, a + .04), (b - .04, b)): emit('ext', ax, *sorted((at, inner)), c, d, z0, z1, 'frame', False)
            emit('ext', ax, *sorted((at, inner)), a + .04, b - .04, z1 - .05, z1, 'frame', False)
        if k == 'roll':
            DOORS_EXT.append(dict(model='vc_roll', u=mid if ax == 'u' else (a + b) / 2, v=(a + b) / 2 if ax == 'u' else mid, z=z0 + (z1 - z0) / 2, heading=90.0 if ax == 'u' else 0.0))
            for c, d in ((a - .12, a), (b, b + .12)): emit('ext', ax, *sorted((at - sg * .07, at)), c, d, z0, z1 + .12, 'frame', False)
            emit('ext', ax, *sorted((at - sg * .07, at)), a, b, z1, z1 + .12, 'frame', False)
        if k in ('slider', 'front', 'roll', 'single'):                          # the sill: floor out to the wall's face
            c0, c1 = sorted((at - sg * PL, inner)); emit(n, ax, c0, c1, a, b, z0 - .30, z0, 'vstone' if k != 'roll' else 'epoxy', True)
        elif z0 > P.F0 + .3 and owned:                                          # a window board
            c0, c1 = sorted((mid + sg * .05, inner + sg * .03)); emit(n, ax, c0, c1, a, b, z0, z0 + .025, 'trim', False)

    def quad(s, ax, pl, a, b, z0, z1, into): return TK.portal_u(pl, a, b, z0, z1, into) if ax == 'u' else TK.portal_v(pl, a, b, z0, z1, into)

    def slide_leaf(s, o, side, model, w, inset, pi, plane):
        """a native sliding leaf covering the bay; it parks over the wall / glass beside it."""
        ax, a, b, z0 = o['ax'], o['s0'], o['s1'], o['z0']; sg = sign(side); c = plane + sg * inset
        if side == 'N': p, h = (b - w, c), 180.0
        elif side == 'S': p, h = (a + w, c), 0.0
        elif side == 'E': p, h = (c, a + w), 90.0
        else: p, h = (c, b - w), 270.0
        rid = s.P.rooms[next(n for n, sd in o['rooms'] if sd == side)]['id']
        PROPS.append(dict(room=rid, model=model, pos=(*p, z0), heading=h, flags=TK.DOOR_FLAGS, portal=pi))

    def glazing(s, o, ax, mid, sg):
        P = s.P; a, b, z0, z1, k = o['s0'], o['s1'], o['z0'], o['z1'], o['kind']; f = z1 if callable(z1) else (lambda t: z1)
        side = o['rooms'][0][1]; g0, g1 = a, b
        if k == 'slider': g0, g1 = (a, b - 1.6) if side in 'NW' else (a + 1.6, b)
        E = lambda p, q, za, zb, m='frame', d=.05: emit('ext', ax, mid - d, mid + d, p, q, za, zb, m, False)
        E(a, a + .06, z0, f(a) if not callable(z1) else (lambda t: f(t) - .14)); E(b - .06, b, z0, f(b) if not callable(z1) else (lambda t: f(t) - .14))
        if callable(z1):
            for p, q in ((a, z1.mid), (z1.mid, b)): emit('ext', ax, mid - .07, mid + .07, p, q, (lambda t: f(t) - .14), f, 'frame', False)
        else: E(a + .06, b - .06, z1 - .06, z1)
        E(max(a, g0) + (.06 if g0 == a else 0), g1 - (.06 if g1 == b else 0), z0, z0 + .06)
        n = max(1, round((g1 - g0) / (1.5 if k != 'gglass' else 1.35))); xs = [g0 + (g1 - g0) * i / n for i in range(n + 1)]
        if callable(z1): xs = sorted(set(round(x, 4) for x in xs) | {round(z1.mid, 4)}); xs = [x for i, x in enumerate(xs) if i == 0 or x - xs[i - 1] > .3 or x == round(z1.mid, 4)]
        bands = []
        if k == 'gglass':                                                       # the timber band at each floor between two rooms
            for rn, _ in o['rooms']:
                zf = P.rooms[rn]['z0']
                if zf > z0 + 1: bands.append((zf - .36, zf + .02))
            for za, zb in bands:
                emit('ext', ax, *sorted((mid - sg * .16, mid - sg * .02)), a + .06, b - .06, za, zb, 'timber', False)
                emit('ext', ax, *sorted((mid - sg * .02, mid + sg * (EX / 2 + LN))), a + .06, b - .06, za + .02, zb - .03, 'charcoal')
        for x in xs[1:-1]: emit('ext', ax, mid - .05, mid + .05, x - .03, x + .03, z0 + .06, (lambda t: f(t) - .1) if callable(z1) else z1 - .06, 'frame', False)
        for p, q in zip(xs, xs[1:]):
            V = [(p, z0), (q, z0), (q, f(q)), (p, f(p))]
            TK.glass_pane('ext', [((t, mid, z) if ax == 'v' else (mid, t, z)) for t, z in V], 'winglass')
            if ax == 'v': TK.colprism('ext', p, q, mid - .03, mid + .03, lambda t: z0, f)
            else: TK.colvprism('ext', mid - .03, mid + .03, p, q, lambda t: z0, f)

    # ---------------- light fixtures (every light sits at a fixture you can see)
    def downlights(s, n, step=2.4, margin=.7, e=.42, fo=6.0, rgb=WARM, avoid=(), z=None):
        P = s.P; r = P.rooms[n]; u0, u1, v0, v1 = P.inner(r); c = z if z is not None else P.ceil(r); k = 0
        nu = max(1, round((u1 - u0 - 2 * margin) / step) + 1); nv = max(1, round((v1 - v0 - 2 * margin) / step) + 1)
        for i in range(nu):
            for j in range(nv):
                u = u0 + margin + (u1 - u0 - 2 * margin) * (i / (nu - 1) if nu > 1 else .5); v = v0 + margin + (v1 - v0 - 2 * margin) * (j / (nv - 1) if nv > 1 else .5)
                if any(a0 < u < a1 and b0 < v < b1 for a0, a1, b0, b1 in avoid): continue
                TK.box(n, (u - .09, v - .09, c - .025), (u + .09, v + .09, c + .01), 'steel', col=False); TK.box(n, (u - .07, v - .07, c - .055), (u + .07, v + .07, c - .01), 'lamp', col=False)
                TK.LIGHTS[n].append((u, v, c - .15, e, fo, rgb)); k += 1
        return k

    def pendant(s, n, u, v, zb, L=1.6, along='u', e=1.0, fo=9.0, rgb=WARM, mat='lamp'):
        P = s.P; c = P.ceil(P.rooms[n]); hx, hy = (L / 2, .05) if along == 'u' else (.05, L / 2)
        TK.box(n, (u - hx, v - hy, zb + .03), (u + hx, v + hy, zb + .09), 'frame', col=False); TK.box(n, (u - hx + .03, v - hy + .015, zb), (u + hx - .03, v + hy - .015, zb + .045), mat, col=False)
        for sg in (-1, 1):
            cu, cv = (u + sg * (L / 2 - .25), v) if along == 'u' else (u, v + sg * (L / 2 - .25)); zt = c(cu if c.ax == 'u' else cv) if callable(c) else c
            TK.box(n, (cu - .006, cv - .006, zb + .09), (cu + .006, cv + .006, zt + .03), 'steel', col=False)
        TK.LIGHTS[n].append((u, v, zb - .12, e, fo, rgb))

    def ring(s, n, u, v, zb, rad=.7, e=1.2, fo=11.0, rgb=WARM):
        """a round chandelier ring on one rod."""
        P = s.P; c = P.ceil(P.rooms[n]); zt = c(u if c.ax == 'u' else v) if callable(c) else c; N = 20
        pts = [(u + rad * math.cos(6.28318 * i / N), v + rad * math.sin(6.28318 * i / N), zb) for i in range(N)]
        for i in range(N):
            p, q = pts[i], pts[(i + 1) % N]; TK.beam(n, p, q, .05, 'frame'); TK.beam(n, (p[0], p[1], zb - .045), (q[0], q[1], zb - .045), .035, 'sconce')
        for i in (0, 5, 10, 15): TK.beam(n, pts[i], (u, v, zb + .5), .012, 'steel')
        TK.box(n, (u - .012, v - .012, zb + .5), (u + .012, v + .012, zt + .03), 'steel', col=False); TK.LIGHTS[n].append((u, v, zb - .2, e, fo, rgb))

    def wall_lamp(s, n, side, t, z, e=.35, fo=4.5, rgb=WARM):
        P = s.P; r = P.rooms[n]; u0, u1, v0, v1 = P.inner(r); sg = sign(side); ax = 'u' if side in 'WE' else 'v'; at = {'W': u0, 'E': u1, 'S': v0, 'N': v1}[side]
        emit(n, ax, *sorted((at, at + sg * .07)), t - .05, t + .05, z, z + .3, 'frame', False); emit(n, ax, *sorted((at + sg * .07, at + sg * .09)), t - .035, t + .035, z + .03, z + .27, 'sconce', False)
        c = at + sg * .22; TK.LIGHTS[n].append(((c, t) if ax == 'u' else (t, c)) + (z + .15, e, fo, rgb))

    def ext_lamp(s, u, v, z, side, e=.5, fo=6.0):
        sg = {'W': (-1, 0), 'E': (1, 0), 'S': (0, -1), 'N': (0, 1)}[side]; a, b = (u, u + sg[0] * .10) if sg[0] else (u - .06, u + .06), (v, v + sg[1] * .10) if sg[1] else (v - .06, v + .06)
        TK.box('ext', (min(a), min(b), z), (max(a), max(b), z + .34), 'frame', col=False)
        q = (u + sg[0] * .115, v + sg[1] * .115); TK.box('ext', (q[0] - (.015 if sg[0] else .04), q[1] - (.015 if sg[1] else .04), z + .04), (q[0] + (.015 if sg[0] else .04), q[1] + (.015 if sg[1] else .04), z + .30), 'sconce', col=False)
        TK.LIGHTS['ext'].append((u + sg[0] * .3, v + sg[1] * .3, z + .15, e, fo, WARM))


def far_panes(name):
    """vc_<building>_far: nothing close up (its near model is one speck inside a wall), the dark panes from FAR m on."""
    from v13_kit import new_drawable, LODLevel
    root, lo, hi = new_drawable(name, TK.PARTS['far'], uv=.25)
    o = next(c for c in root.children if c.type == 'MESH'); med = o.data; TK.paint_vcol(o, TK.VCOL_EXT)
    import bmesh
    speck = med.copy(); speck.name = name + '_near'; bm = bmesh.new(); bm.from_mesh(speck); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=bm.faces[1:], context='FACES'); bm.faces.ensure_lookup_table(); c = bm.faces[0].calc_center_median()
    for v in bm.verts: v.co = c + (v.co - c) * .001
    bm.to_mesh(speck); bm.free()
    o.data = speck; o.sz_lods.get_lod(LODLevel.HIGH).mesh = speck; o.sz_lods.get_lod(LODLevel.MEDIUM).mesh = med
    p = root.drawable_properties; p.lod_dist_high = FAR; p.lod_dist_med = 9998.0
    TK._export(root, TK.OUT); return {'bb_lo': list(lo), 'bb_hi': list(hi), 'lights': 0}


def leaf_geometry(keys):
    """door leaves in their own frames (origin = hinge / slide end / pivot); taken back out of the solids."""
    n = len(TK.SOLIDS)
    if 'door' in keys:
        TK.box('door', (0, -.02, -1.025), (.92, .02, 1.025), 'oakpanel'); TK.box('door', (.80, -.035, -.08), (.85, .035, -.02), 'dark', col=False)
        for y0, y1 in ((.035, .055), (-.055, -.035)): TK.box('door', (.70, y0, -.065), (.85, y1, -.040), 'dark', col=False)
    if 'front' in keys:                                                         # half of the glass front pair: 0.93 x 2.42, black frame, brass pull
        H, W = 2.42 / 2, .93
        for x0, x1 in ((0, .10), (W - .10, W)): TK.box('front', (x0, -.03, -H), (x1, .03, H), 'frame', col=False)
        for z0, z1 in ((-H, -H + .25), (H - .12, H)): TK.box('front', (.10, -.03, z0), (W - .10, .03, z1), 'frame', col=False)
        TK.glass_pane('front', [(.10, 0, -H + .25), (W - .10, 0, -H + .25), (W - .10, 0, H - .12), (.10, 0, H - .12)], 'winglass'); TK.colbox('front', (0, -.03, -H), (W, .03, H))
        for y in (-.09, .065): TK.box('front', (W - .075, y, -.45), (W - .045, y + .025, .65), 'brass', col=False)
    if 'slider' in keys:
        for x0, x1 in ((-1.6, -1.54), (-.06, 0)): TK.box('slider', (x0, -.03, 0), (x1, .03, 2.7), 'frame', col=False)
        for z0, z1 in ((0, .07), (2.63, 2.7)): TK.box('slider', (-1.54, -.03, z0), (-.06, .03, z1), 'frame', col=False)
        TK.glass_pane('slider', [(-1.54, 0, .07), (-.06, 0, .07), (-.06, 0, 2.63), (-1.54, 0, 2.63)], 'winglass'); TK.colbox('slider', (-1.6, -.03, 0), (0, .03, 2.7))
    if 'roll' in keys:                                                          # black glazed sectional garage door 3.6 x 3.4
        H = 1.7
        for k in range(4):
            z0 = -H + k * .85; TK.box('roll', (-1.8, -.03, z0), (1.8, .03, z0 + .10), 'frame', col=False); TK.box('roll', (-1.8, -.03, z0 + .75), (1.8, .03, z0 + .845), 'frame', col=False)
            for x in (-1.8, -.92, -.04, .84, 1.72): TK.box('roll', (x, -.03, z0 + .10), (x + .08, .03, z0 + .75), 'frame', col=False)
            for x in (-1.72, -.84, .04, .92): TK.box('roll', (x, -.012, z0 + .10), (x + .80, .012, z0 + .75), 'darkglass', col=False)
        TK.colbox('roll', (-1.8, -.04, -H), (1.8, .04, H))
    for kk, mat in (('toolwall', 'charcoal'), ('recwall', 'felt')):
        if kk not in keys: continue
        TK.box(kk, (-1.4, -.02, .01), (0, .02, 2.28), mat)
        if kk == 'toolwall':
            for x in (-1.38, -.05): TK.box(kk, (x, .02, .03), (x + .03, .035, 2.26), 'steel', col=False)
            for z in (.5, 1.0, 1.5, 2.0): TK.box(kk, (-1.35, .02, z), (-.05, .03, z + .03), 'steel', col=False)
        else:
            for i in range(5): TK.box(kk, (-1.36 + i * .27, .02, .1), (-1.36 + i * .27 + .23, .05, 2.2), 'velvet' if i % 2 else 'felt', col=False)
    del TK.SOLIDS[n:]
