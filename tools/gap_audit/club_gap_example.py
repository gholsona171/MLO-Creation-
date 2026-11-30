"""Light-gap audit of the club's inside (Antonio 2026-11-29: "Gaps in walls. Doorways had some gaps ... gaps where you could see
through to other floors"). Reads what build.py exported (../site/bb/tris_*.npy + mats_*.npy + build.json) and club_plan's rooms.
A ray from a point in a room must meet a face turned to it (faces are one-sided in game) inside the air the plan allows: the rooms, the
throats of the openings (through the walls' thickness), the stair well. From a room the game draws that room's own drawable and the
closed inside doors; everything else only past an opening.
  GAP    the ray leaves that air: through a wall, a floor's edge, a ceiling joint, a threshold
  DOOR   it passes a closed leafed door (over, under or beside the leaf)
  FLOOR  a doorway's floor (inside or outside doors) is missing, or more than STEP off the rooms' floor (rays straight down)
Aims: every room's floor / ceiling / corner seams at 0 .. 4 cm offsets every 0.15 m, every opening's perimeter, and random directions.
Proof: --plant <n> cuts one fault into the triangles read (1 a 2 cm slit at a wall's foot, 2 a ceiling triangle gone, 3 a lining
triangle gone, 4 a floor triangle gone upstairs, 5 the inside doors' leaves 5 cm short, 6 a side of the stair well gone): the check must report more cells than without.
Run: blender -b --python club_gap.py [-- --plant n]     [--room a,b]    -> ../site/club_gap.json, CLUB_GAP_PASS | CLUB_GAP_FAIL {...}"""
import bpy, json, math, random, sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T)); sys.path.insert(0, r'C:\Users\anton\Documents\Codex\TowerCity\work')
import club_plan as P, concept_v3 as C, geom as G
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PLANT = int(A[A.index('--plant') + 1]) if '--plant' in A else 0
BB = T.parent / 'site' / 'bb'; S = json.load(open(T.parent / 'site.json')); B = json.load(open(BB / 'build.json'))
H = math.radians(S['heading']); ch, sh = math.cos(H), math.sin(H)
EX, LN, PT, FF, ZX, SL, RF = P.EX, P.LN, P.PT, P.FF, P.ZONE_X, P.SLAB, P.RF
LEAF_TOL, STEP, HC = 0.015, 0.0125, 0.15
random.seed(7)
ONLY = A[A.index('--room') + 1].split(',') if '--room' in A else None


def local(t):
    x, y, z = t[..., 0] - S['x'], t[..., 1] - S['y'], t[..., 2] - S['z']
    return np.stack([x * ch + y * sh, -x * sh + y * ch, z], -1)


def load(name):
    t, k = np.load(BB / f'tris_{name}.npy').astype(float), np.load(BB / f'mats_{name}.npy'); return t, k


def tree(tri):
    v = [Vector(p) for p in tri.reshape(-1, 3)]; return BVHTree.FromPolygons(v, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tri))])


# ---- the rooms (as build.py makes them)
CLUB_PTS = P.RUN['club']; HALL_PTS = P.RUN['back'] + P.RUN['front'] + P.RUN['east'][1:-1]; nb = len(P.RUN['back'])
CLUB_IN = G.offset_edges(CLUB_PTS, [-(EX + LN)] * (len(CLUB_PTS) - 1) + [-LN])
HALL_IN = G.offset_edges(HALL_PTS, [-(EX + LN)] * len(HALL_PTS))
ROOMS = {}                                           # name: (polygon, z floor, z ceiling f(x, y), drawable)
for fl in (0, 1):
    for n, (x0, x1, y0, y1) in P.ROOMS[fl].items():
        h = PT / 2; q = G.clip_poly(G.rect(x0 + (h if x0 == 8.5 else 0), x1 - (h if x1 == 8.5 else 0), y0 + (h if y0 in (8, 18) else 0), y1 - (h if y1 in (8, 18) else 0)), CLUB_IN)
        ROOMS[n] = (q, FF * fl + .01, (lambda x, y, c=(FF if fl == 0 else RF) - SL - .03: c), 'bb_clubhouse')
ROOMS['hall'] = (HALL_IN, .01, lambda x, y: C.roof_z(x, y) - HC, 'bb_hall')
OUT = G.Outline(P.RUNS); XOP = [o for o in P.OPENINGS]


def inpoly(x, y, p):
    c = False
    for i in range(len(p)):
        (a, b), (d, e) = p[i - 1], p[i]
        if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a: c = not c
    return c


def dist(x, y, p):
    m = 9e9
    for i in range(len(p)):
        (a, b), (d, e) = p[i - 1], p[i]; L = (d - a) ** 2 + (e - b) ** 2 or 1e-9
        t = max(0, min(1, ((x - a) * (d - a) + (y - b) * (e - b)) / L)); m = min(m, math.hypot(x - a - t * (d - a), y - b - t * (e - b)))
    return m


def inside(q, name, tol):
    poly, z0, zc, _ = ROOMS[name]
    if not (z0 - tol <= q.z <= zc(q.x, q.y) + tol): return False
    return inpoly(q.x, q.y, poly) or dist(q.x, q.y, poly) <= tol


# ---- openings: (lo, hi, rooms it joins, leafed) boxes; exterior ones from the portals (thick, outward)
OPEN = []
for ax, at, d0, d1, fl, leaf in P.DOORS_IN:
    z = FF * fl + .01; w = PT / 2 + .03; zt = z + (2.15 if leaf else 2.6)
    lo, hi = ((d0, at - w, z - .02), (d1, at + w, zt)); OPEN.append(('in', lo, hi, leaf, f'door y{at:g} x{d0:g} f{fl}'))
for y0, y1, fl in P.ZONE_DOORS: OPEN.append(('zone', (ZX - LN - .03, y0, FF * fl), (ZX + EX + LN + .03, y1, FF * fl + 2.6), False, f'zone door y{y0:g} f{fl}'))
for y0, y1, z0, z1 in P.ZONE_GLASS: OPEN.append(('zone', (ZX - LN - .03, y0, z0), (ZX + EX + LN + .03, y1, z1), False, f'zone glass z{z0:g}'))
h0, h1, h2, h3 = P.STAIR_HOLE; OPEN.append(('stair', (h0, h2, FF - SL - .06), (h1, h3, FF + .03), False, 'stair hole'))


def in_box(q, lo, hi, tol=.012): return all(lo[i] - tol <= q[i] <= hi[i] + tol for i in range(3))


def locate(q):
    """every segment of the outer wall q stands in or by: [(run, run position, d)]. At a corner that is two: a point in an opening that
    ends on the corner was looked up on the other run and called wall (the lounge slider ends on the east tip)."""
    out = []
    for k, (run, s0, s1) in enumerate(OUT.seg):
        a_, b_ = OUT.pts[k], OUT.pts[(k + 1) % len(OUT.pts)]; ex, ey = (b_[0] - a_[0]) / (s1 - s0), (b_[1] - a_[1]) / (s1 - s0)
        u = (q.x - a_[0]) * ex + (q.y - a_[1]) * ey; d = (q.x - a_[0]) * ey - (q.y - a_[1]) * ex
        e = max(0, -u, u - (s1 - s0)) + max(0, abs(d + .15) - .25)
        out.append((e, run, s0 + u, d))
    m = min(q_[0] for q_ in out); return [q_[1:] for q_ in out if q_[0] <= m + 1e-3]


def xthroat(q, tol=.02):
    """the outside opening whose throat holds q, 'out' past the outer face, None in the wall."""
    for run, sp, d in locate(q):
        if d < -.42: continue
        for o in XOP:
            if o[0] == run and o[1] - tol <= sp <= o[2] + tol and o[3] - tol <= q.z <= o[4] + tol: return 'out' if d > -.02 else o
    return None


# ---- triangles per drawable; the planted fault
TRI = {}
for n in ('bb_hall', 'bb_clubhouse', 'bb_club_ext'):
    t, k = load(n); t = local(t) if abs(t[..., 0].mean() - S['x']) < 200 else t; TRI[n] = t[k == 0]
if PLANT:
    t = TRI['bb_clubhouse']; nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ar = np.linalg.norm(nrm, axis=1) / 2; u = nrm / np.maximum(2 * ar, 1e-12)[:, None]; c = t.mean(1)
    if PLANT == 1:
        m = (np.abs(u[:, 2]) < .1) & (t[:, :, 2].min(1) < .03) & (t[:, :, 2].max(1) > .3) & (c[:, 1] > 9) & (c[:, 1] < 17); i = np.where(m)[0]; i = i[np.argsort(-ar[i])[:2]]
        for j in i: t[j, t[j, :, 2] < .03, 2] = .03
    else:
        m = {2: (u[:, 2] < -.9) & (np.abs(c[:, 2] - (FF - SL - .03)) < .02), 3: (np.abs(u[:, 2]) < .1) & (c[:, 0] < 6) & (c[:, 2] > 1.0) & (c[:, 2] < 4), 4: (u[:, 2] > .9) & (np.abs(c[:, 2] - FF - .01) < .02), 5: np.zeros(len(t), bool),
             6: (np.abs(u[:, 2]) < .1) & (c[:, 2] > FF - SL - .02) & (c[:, 2] < FF) & (c[:, 0] > h0 - .01) & (c[:, 0] < h1 + .01) & (c[:, 1] > h2 - .01) & (c[:, 1] < h3 + .01) & (t[:, :, 2].min(1) > FF - SL - .04)}[PLANT]
        i = np.where(m)[0]; i = i[np.argsort(-ar[i])[:1]]; TRI['bb_clubhouse'] = np.delete(t, i, 0)
    print('PLANTED', PLANT, 'near', [list(np.round(c[j], 2)) for j in i], flush=True)
leaf_t, leaf_k = load('bb_door'); leaf_t = local(leaf_t); leaves = []
for p in B['props']:
    if p['model'] != 'bb_door': continue
    a = math.radians(p['heading']); q = leaf_t[leaf_k == 0].copy(); x, y = q[..., 0].copy(), q[..., 1].copy()
    q[..., 0], q[..., 1] = x * math.cos(a) - y * math.sin(a) + p['pos'][0], x * math.sin(a) + y * math.cos(a) + p['pos'][1]; q[..., 2] += p['pos'][2]; leaves.append(q)
LEAF = np.concatenate(leaves)
if PLANT == 5: LEAF[..., 2] = np.where(np.abs((LEAF[..., 2] % FF) - 2.115) < .03, LEAF[..., 2] - .05, LEAF[..., 2])          # every inside leaf 5 cm short
assert len(LEAF) and abs(leaf_t[..., 0]).max() < 3, 'the door leaf is not in its own frame'
TREE = {n: tree(np.concatenate([TRI[n], LEAF])) for n in ('bb_hall', 'bb_clubhouse')}
FLOORT = tree(np.concatenate([TRI['bb_hall'], TRI['bb_clubhouse'], TRI['bb_club_ext']]))        # (without the leaves)
ALL = tree(np.concatenate([TRI['bb_hall'], TRI['bb_clubhouse'], TRI['bb_club_ext'], LEAF]))


def see(tr, o, d, far=80.0):
    """(point, t) of the first face turned to the ray."""
    p, t = o.copy(), 0.0
    for _ in range(200):
        loc, n, i, dd = tr.ray_cast(p, d, far - t)
        if loc is None: return None, far
        t += dd
        if n.dot(d) < -1e-6: return loc, t
        p = loc + d * 1e-4; t += 1e-4
    return None, far


gaps = {}
def add(kind, q, what, o):
    k = (kind, round(q.x * 4) / 4, round(q.y * 4) / 4, round(q.z * 4) / 4); g = gaps.setdefault(k, {'n': 0, 'what': {}, 'from': [round(v, 2) for v in o], 'at': [round(v, 3) for v in q]})
    g['n'] += 1; g['what'][what] = g['what'].get(what, 0) + 1


def solid(o, tr):
    """inside a solid: most axis rays meet a back face first."""
    b = 0
    for d in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((0, 0, -1))):
        loc, n, i, dd = tr.ray_cast(o, d, 60)
        b += loc is not None and n.dot(d) > 0
    return b >= 3


def leave(o, d, name, t):
    """the point where the ray leaves room `name` (bisected between o and t)."""
    a, b, step = 0.0, None, .1
    x = 0.0
    while x < t + .3:
        x += step
        if not inside(o + d * x, name, .03): b = x; break
        a = x
    if b is None: return o + d * t
    for _ in range(20):
        m = (a + b) / 2; a, b = (m, b) if inside(o + d * m, name, .03) else (a, m)
    return o + d * b


def air(q):
    """what air the plan has at q: a room's name, an opening, or None."""
    for n in ROOMS:
        if inside(q, n, TOL[n]): return n
    for o in OPEN:
        if in_box(q, o[1], o[2]): return o
    return None


def near_open(q, r=.3):
    """an opening in view next to q: the game draws what is past it (whole drawables, not clipped to the opening)."""
    return any(all(lo[i] - r <= q[i] <= hi[i] + r for i in range(3)) for kind, lo, hi, leaf, what in OPEN) or xthroat(q, .3) is not None


TOL = {n: .03 for n in ROOMS}; TOL['hall'] = .06


def trace(name, o, d):
    poly, z0, zc, dr = ROOMS[name]; hit, t = see(TREE[dr], o, d)
    if hit is not None and inside(hit - d * .02, name, .05): return
    out = leave(o, d, name, t)
    if near_open(out):
        h2, t2 = see(ALL, o, d)
        if h2 is not None and inside(h2 - d * .02, name, .05): return
    q0 = out + d * .012; a0 = air(q0); pre = name
    if a0 is None:
        x = xthroat(q0)
        if x is None:
            if hit is not None and (hit - out).length < .06: return
            return ('GAP', out, f'{name}: wall, floor or ceiling')
        hit, t = see(ALL, out - d * .004, d, 6.0); u = 0.0
        while u < min(t, 2.0):                                             # through the outer wall's thickness
            x = xthroat(out + d * u)
            if x == 'out': return
            if x is None:
                q = out + d * u
                if inside(q, name, .05): u += .02; continue
                return ('GAP', q, f'{name}: outside opening') if t - u > .05 else None
            u += .02
        return
    hit, t = see(ALL, out - d * .004, d, 60.0); u, crossed = 0.0, None
    while u < t - .03:
        q = out + d * u; a1 = air(q)
        if a1 is None:
            if xthroat(q) is not None: return
            return ('GAP', q, f'{name} past ' + (a0 if isinstance(a0, str) else a0[4])) if t - u > .06 else None
        if not isinstance(a1, str) and a1[3]: crossed = a1
        if isinstance(a1, str) and a1 != name and crossed is not None and u > .02:
            return ('DOOR', q, crossed[4])
        u += .04


def shoot(name, o, d):
    """a finding counts when the ray's neighbours (0.4 mm aside) find it too: a ray along a shared edge can slip between two faces that meet."""
    r = trace(name, o, d)
    if r is None: return
    e = Vector((d.y, -d.x, 0)); e = (e if e.length > .01 else Vector((1, 0, 0))).normalized(); f = d.cross(e)
    if sum(trace(name, o + (e * i + f * j) * .0004, d) is not None for i, j in ((1, 1), (-1, 1), (1, -1), (-1, -1))) >= 3: add(*r, o)


rays = 0
for name, (poly, z0, zc, dr) in ROOMS.items():
    if ONLY and name not in ONLY: continue
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]; src = []
    step = 2.5 if name == 'hall' else 1.2
    x = min(xs) + .4
    while x < max(xs):
        y = min(ys) + .4
        while y < max(ys):
            if inpoly(x, y, poly) and dist(x, y, poly) > .35:
                for f in ((.12, .5, .92) if name != 'hall' else (.1, .25, .6, .85)):
                    o = Vector((x, y, z0 + .05 + f * (zc(x, y) - z0 - .1)))
                    if not solid(o, TREE[dr]): src.append(o)
            y += step
        x += step
    assert src, name
    tg = []
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]; L = math.dist(a, b); n = max(1, int(L / .15)); nx, ny = G.rnorm(a, b)
        for j in range(n + 1):
            X, Y = a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n
            for e in (-.04, -.015, -.004, .004, .015, .04): tg += [(X, Y, z0 + e), (X, Y, zc(X, Y) + e)]
            for e in (.012, .03): tg += [(X + nx * e, Y + ny * e, z0), (X + nx * e, Y + ny * e, zc(X, Y))]
            z = z0 + .3
            while z < zc(X, Y): tg.append((X, Y, z)); z += .6
        z = z0
        while z < zc(*b):
            for e in (-.02, -.005, .005, .02): tg += [(b[0] + e, b[1], z), (b[0], b[1] + e, z)]
            z += .2
    for kind, lo, hi, leaf, what in OPEN:
        m = [(lo[i] + hi[i]) / 2 for i in range(3)]
        if not (inside(Vector(m), name, .4)): continue
        flat = 1 if kind == 'in' else 0 if kind == 'zone' else 2; ax = [i for i in range(3) if i != flat]
        for u, v in ((ax[0], ax[1]), (ax[1], ax[0])):
            n = int((hi[u] - lo[u]) / .08)
            for j in range(n + 1):
                for edge in (lo[v], hi[v]):
                    for e in (-.08, -.05, -.03, -.01, .01, .03, .05, .08):
                        for side in (lo[flat], m[flat], hi[flat]):
                            q = [0, 0, 0]; q[u] = lo[u] + (hi[u] - lo[u]) * j / n; q[v] = edge + e; q[flat] = side; tg.append(tuple(q))
    for run, s0, s1, oz0, oz1, kind in XOP:                                # the outside openings' edges
        k0 = [k for k in OUT.segs(run) if OUT.seg[k][1] < s1 - 1e-6 and OUT.seg[k][2] > s0 + 1e-6]
        for k in k0:
            a_, b_ = max(s0, OUT.seg[k][1]), min(s1, OUT.seg[k][2]); n = max(1, int((b_ - a_) / .12))
            for j in range(n + 1):
                for dd in (-EX - LN + .01, -EX + .02, -EX / 2):
                    X, Y = OUT.at(k, a_ + (b_ - a_) * j / n, dd)
                    if not inside(Vector((X, Y, (oz0 + oz1) / 2)), name, .4): continue
                    for z_ in (oz0, oz1):
                        for e in (-.03, -.008, .008, .03): tg.append((X, Y, z_ + e))
    for q in tg:
        q = Vector(q); near = sorted(random.sample(src, min(14, len(src))), key=lambda o: (o - q).length)
        for o in near[:3] + near[-1:]:
            d = (q - o)
            if d.length > .05: shoot(name, o, d.normalized()); rays += 1
    for o in src:
        for _ in range(90 if name != 'hall' else 70):
            d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))); shoot(name, o, d.normalized()); rays += 1
# ---- the doorways' floors
for kind, lo, hi, leaf, what in OPEN:
    if kind == 'stair' or 'glass' in what: continue
    zf = FF * round(lo[2] / FF) + .01
    u = lo[0] + .055
    while u < hi[0] - .05:
        v = lo[1] + .055
        while v < hi[1] - .05:
            hit, t = min((see(FLOORT, Vector((u + j, v + j / 3, zf + .05)), Vector((0, 0, -1)), 3.0) for j in (0, .0007)), key=lambda q: q[1])
            if hit is None or abs(hit.z - zf) > STEP: add('FLOOR', Vector((u, v, zf)), f'{what}: ' + ('none' if hit is None else f'{hit.z - zf:+.3f}'), Vector((u, v, zf + .4)))
            v += .05
        u += .05
for run, s0, s1, oz0, oz1, kind in XOP:
    if kind not in ('door', 'backdoor', 'slider', 'bay', 'glassbay'): continue
    zf = (FF if oz0 > 2 else 0) + .01
    for k in OUT.segs(run):
        a_, b_ = max(s0, OUT.seg[k][1]), min(s1, OUT.seg[k][2])
        if b_ - a_ < .2: continue
        n = int((b_ - a_) / .1)
        for j in range(1, n):
            for dd in [-.40 + .01 * i for i in range(0, 39)]:
                X, Y = OUT.at(k, a_ + (b_ - a_) * j / n, dd); hit, t = see(FLOORT, Vector((X, Y, zf + .12)), Vector((0, 0, -1)), 3.0)
                if hit is None or not -.012 < hit.z - zf < .022: add('FLOOR', Vector((X, Y, zf)), f'{kind} {run} s{s0:.0f}: ' + ('none' if hit is None else f'{hit.z - zf:+.2f}'), Vector((X, Y, zf + .12)))
tot = {}
for (k, *_), g in gaps.items(): tot[k] = tot.get(k, 0) + 1
rows = sorted(({'kind': k[0], **g} for k, g in gaps.items()), key=lambda g: -g['n']); out = [g for g in rows if g['kind'] != 'GAP' or g['n'] >= 1]
json.dump(out, open(T.parent / 'site' / ('club_gap' + ('_' + ONLY[0] if ONLY else '') + ('_plant%d' % PLANT if PLANT else '') + '.json'), 'w'), indent=1)
what = {}
for g in out:
    for w, n in g['what'].items(): q = what.setdefault((g['kind'], w.split(': ')[0] if g['kind'] == 'FLOOR' else w), [0, 0]); q[0] += 1; q[1] += n
for (k, w), (c, n) in sorted(what.items(), key=lambda q: -q[1][1]): print('CG', k, w, 'cells', c, 'rays', n, flush=True)
print('CLUB_GAP_PASS' if not out else 'CLUB_GAP_FAIL', json.dumps({'rays': rays, 'cells': tot}), flush=True)
