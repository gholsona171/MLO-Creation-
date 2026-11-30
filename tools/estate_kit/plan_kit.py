"""Building plans as data (pure Python): what kit_bld.py draws, bld_meta.py wires up, furnish checks against and the gates read.
Frame: the piece's own (u, v) metres round its centre, z = world z. A wall plane = (axis, at): 'u' -> the plane u = at (runs along v).
Every room draws its own linings (LN thick) inside its rect; an outer wall (EX thick) is drawn inside the block's outline on the sides the
block owns. Openings are cut from everything on their plane."""
import math
EX, LN = .30, .06
RT, SLATE = .36, .10                       # vault ceiling under the roof plane, slate thickness


class Plan:
    def __init__(s, name, piece, F0, blocks, rooms, openings, foot=2.5):
        s.name, s.piece, s.F0, s.blocks, s.foot = name, piece, F0, {b['name']: b for b in blocks}, foot
        s.rooms = {r['name']: r for r in rooms}; s.openings = openings
        for i, r in enumerate(rooms): r['id'] = i + 1
        for o in openings: o['rooms'] = s._touch(o)

    def top(s, bn):
        """the roof plane of a block (top of the slate) as a function of the cross coordinate, or None (flat)."""
        b = s.blocks[bn]; rf = b['roof']
        if rf[0] in ('flat', 'none'): return None
        c, half = ((b['u0'] + b['u1']) / 2, (b['u1'] - b['u0']) / 2) if rf[0] == 'gy' else ((b['v0'] + b['v1']) / 2, (b['v1'] - b['v0']) / 2)
        f = lambda t: b['eave'] + rf[1] * (1 - abs(t - c) / half)
        f.mid = c; f.slope = rf[1] / half; return f

    def owned(s, r, side):
        """is this side of the room on an outer wall its block owns?"""
        b = s.blocks[r['block']]; u0, u1, v0, v1 = r['rect']
        edge = {'W': (u0, b['u0']), 'E': (u1, b['u1']), 'S': (v0, b['v0']), 'N': (v1, b['v1'])}[side]
        return abs(edge[0] - edge[1]) < 1e-6 and side in b.get('own', 'NSEW')

    def off(s, r, side): return (EX + LN) if s.owned(r, side) else LN

    def inner(s, r):
        u0, u1, v0, v1 = r['rect']; o = {k: s.off(r, k) for k in 'NSEW'}
        return u0 + o['W'], u1 - o['E'], v0 + o['S'], v1 - o['N']

    def ceil(s, r):
        """the room's ceiling: a height, or a function of the cross coordinate (vault; .mid = the ridge, .ax = 'u' | 'v')."""
        if r['z1'] != 'vault': return r['z1']
        t = s.top(r['block']); f = lambda q: t(q) - RT
        f.mid = t.mid; f.ax = 'u' if s.blocks[r['block']]['roof'][0] == 'gy' else 'v'; return f

    def zrange(s, r):
        c = s.ceil(r); return r['z0'], (c(c.mid) if callable(c) else c)

    def side_of(s, r, o):
        """which side of room r the opening's plane is ('N'..) or None."""
        u0, u1, v0, v1 = r['rect']; zr = s.zrange(r)
        z0 = o['z0']; z1 = o['z1'] if not callable(o['z1']) else o['z1'](o['z1'].mid)
        if min(z1, zr[1]) - max(z0, zr[0]) < .3: return None
        a, b = (v0, v1) if o['ax'] == 'u' else (u0, u1)
        if o['s0'] < a - 1e-6 or o['s1'] > b + 1e-6: return None
        for side, pl in (('W', u0), ('E', u1)) if o['ax'] == 'u' else (('S', v0), ('N', v1)):
            if abs(pl - o['at']) < 1e-6: return side
        return None

    def _touch(s, o):
        return [(n, sd) for n, r in s.rooms.items() for sd in [s.side_of(r, o)] if sd]

    def room_at(s, u, v, z):
        for n, r in s.rooms.items():
            u0, u1, v0, v1 = r['rect']; a, b = s.zrange(r)
            if u0 <= u <= u1 and v0 <= v <= v1 and a - .4 <= z <= b: return n
        return None

    def check(s):
        bad = []
        for o in s.openings:
            n = len(o['rooms'])
            if o['kind'] in ('door', 'open', 'tool') and n != 2: bad.append((o['kind'], o['ax'], o['at'], o['s0'], 'needs two rooms', o['rooms']))
            if o['kind'] in ('glass', 'slider', 'front', 'roll', 'gglass') and not n: bad.append((o['kind'], o['ax'], o['at'], o['s0'], 'touches no room'))
        for a in s.rooms.values():
            for b in s.rooms.values():
                if a['id'] < b['id']:
                    (au0, au1, av0, av1), (bu0, bu1, bv0, bv1) = a['rect'], b['rect']; za, zb = s.zrange(a), s.zrange(b)
                    if min(au1, bu1) - max(au0, bu0) > .01 and min(av1, bv1) - max(av0, bv0) > .01 and min(za[1], zb[1]) - max(za[0], zb[0]) > .05: bad.append((a['name'], b['name'], 'rooms overlap'))
        reach = set(n for o in s.openings for n, _ in o['rooms'] if len(o['rooms']) == 1 and o['kind'] in ('slider', 'front', 'roll', 'single'))
        for _ in s.rooms:
            for o in s.openings:
                ns = [n for n, _ in o['rooms']]
                if len(ns) == 2 and o['kind'] in ('door', 'open', 'tool') and any(n in reach for n in ns): reach |= set(ns)
        bad += [(n, 'not reachable') for n in s.rooms if n not in reach]
        top = lambda o: o['z1'](o['z1'].mid) if callable(o['z1']) else o['z1']
        for i, a in enumerate(s.openings):
            for b in s.openings[i + 1:]:
                if a['ax'] == b['ax'] and abs(a['at'] - b['at']) < .01 and min(a['s1'], b['s1']) - max(a['s0'], b['s0']) > .01 and min(top(a), top(b)) - max(a['z0'], b['z0']) > .01:
                    bad.append((a['kind'], b['kind'], a['at'], a['s0'], b['s0'], 'openings overlap'))
        return bad


def op(kind, ax, at, s0, s1, z0, z1, **k): return dict(kind=kind, ax=ax, at=at, s0=s0, s1=s1, z0=z0, z1=z1, **k)


def room(name, block, rect, z0, z1, floor='oak', wall='plaster', ceil='plaster', **k):
    return dict(name=name, block=block, rect=rect, z0=z0, z1=z1, floor=floor, wall=wall, ceil=ceil, **k)
