"""Builds one of the estate's buildings: blender -b --python build_bld.py -- house | works | barn | gate   -> site/bld/<name>/*.ydr, *.ybn,
build.json (drawables, portals, props, garage doors). Room drawables vc_<room>, shell vc_<name>_ext."""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Matrix, Vector
T = Path(__file__).resolve().parent; sys.path[:0] = [str(T), r'C:\Users\anton\Documents\Codex\TowerCity\work']
WHAT = sys.argv[sys.argv.index('--') + 1]
import tc_kit as TK, kit_bld as KB, plan_works as PW, plan_barn as PB, plan_house as PH, plan_gate as PG
PLAN = {'house': PH, 'works': PW, 'barn': PB, 'gate': PG}[WHAT].PLAN
OUT = T.parent / 'site' / 'bld' / WHAT; OUT.mkdir(parents=True, exist_ok=True)
for f in OUT.glob('*'):
    if f.is_file(): f.unlink()
ENCLOSED = {'lab', 'packing', 'stash', 'armory', 'hstair', 'tunnel', 'cellar'}
IDS = {n: r['id'] + (PW.BARN_ID0 if WHAT == 'barn' else 0) for n, r in PLAN.rooms.items()}
if WHAT == 'works': IDS['tunnel'] = PW.TUN_ID
for n, r in PLAN.rooms.items(): r['id'] = IDS[n]
LEAVES = {'house': ('door', 'front', 'slider', 'roll', 'toolwall', 'recwall')}.get(WHAT, ())     # (the shared door leaves are built once, with the house)
TK.set_origin(*PLAN.piece['c'], PLAN.piece['h'])
import v13_materials as _VM; _VM.TEX = OUT / 'tex'                                  # (each run keeps its textures apart: runs go in parallel)
TK.init(OUT, IDS, ext_keys=('ext',) + LEAVES, vcol={n: 'enclosed' if n in ENCLOSED else 'glazed' for n in IDS})
TK.EMBED.update(LEAVES)
for k in LEAVES: TK.EMBEDCOLS[k] = []
KB.materials(); B = KB.Builder(PLAN); P = PLAN; F0 = P.F0
B.blocks(); B.rooms(); B.openings()
box, colbox, emit = TK.box, TK.colbox, KB.emit


def stair_v(n, base, d, z0, z1, cross, floor='conc'):
    """a straight flight along v (d = +1 / -1 climbing direction), solid, dark nosing line, its ramp collision."""
    TK.stair(n, 'v', base, d, z0, z1, cross, mat=floor, nosing='frame', fill_to=z0)


def floating_stair(n, base, z0, z1, cross):
    """the foyer's stair: timber treads on one black spine, frameless glass on the open side (climbs +v)."""
    R, GO = TK.RISE, TK.GO; N = TK.stair_plan(z0, z1); foot, top = base - GO, base + (N - 1) * GO; c0, c1 = cross; m = (c0 + c1) / 2
    nose = lambda a: z0 + (a - foot) / GO * R; sp = lambda a: nose(a) - .06 - R
    for i in range(N - 1):
        a0 = base + i * GO; zt = z0 + (i + 1) * R; box(n, (c0, a0, zt - .06), (c1, a0 + GO + .02, zt), 'beam', False)
        box(n, (m - .08, a0 + .04, sp(a0 + .04) - .04), (m + .08, a0 + GO - .04, zt - .06), 'frame', False)
    TK.vprism(n, m - .10, m + .10, base, top + .03, lambda a: max(sp(a) - .22, z0 - .0), lambda a: max(sp(a), z0 + .01), 'frame', False)
    TK.colvprism(n, c0, c1, foot, top, lambda a: nose(a) - .5, nose, stairs=True)
    g0, ge, cap = foot + .40, top - .06, z1 + .90; u0, u1 = c1 + .01, c1 + .03
    out = [(g0, nose(g0) - .20), (ge, nose(ge) - .20), (ge, min(nose(ge) + .95, cap)), (g0, nose(g0) + .95)]
    vs = [(u0, a, z) for a, z in out] + [(u1, a, z) for a, z in out]
    TK.mesh(n, vs, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'railglass', True, 'stairglass')
    TK.beam(n, (c1 + .02, g0, nose(g0) + .975), (c1 + .02, ge, min(nose(ge) + .95, cap) + .025), .045, 'frame')


def rail(n, p0, p1, z):
    """frameless glass balustrade with a black cap and shoe."""
    (u0, v0), (u1, v1) = p0, p1; h = .012
    a0, a1, b0, b1 = min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1)
    g = lambda k: ((a0 - k, b0), (a1 + k, b1)) if u0 == u1 else ((a0, b0 - k), (a1, b1 + k))
    lo, hi = g(h); box(n, (*lo, z + .08), (*hi, z + 1.0), 'railglass', False)
    for k, za, zb in ((.03, z, z + .08), (.03, z + 1.0, z + 1.05)): lo, hi = g(k); box(n, (*lo, za), (*hi, zb), 'frame', False)
    lo, hi = g(.04); colbox(n, (*lo, z), (*hi, z + 1.05))


def trusses(n, c, axis, at, a0, a1, tie, w=.14):
    """exposed timber rafter frames under a vault: c = its ceiling function over a0..a1 (the cross axis), at = run positions, tie beam height."""
    for l in at:
        pt = (lambda t, z: (t, l, z)) if axis == 'u' else (lambda t, z: (l, t, z))
        sl = (c(c.mid) - c(a0)) / (c.mid - a0)
        off = .02 + w / 2 * math.sqrt(1 + sl * sl)
        for e, f in ((a0, 1), (a1, .76)): TK.beam(n, pt(e, c(e) - off), pt(c.mid, c(c.mid) - off), w * f, 'beam')
        k = (tie + .1 - c(a0) + off) / sl; TK.beam(n, pt(a0 + max(k, 0), tie), pt(a1 - max(k, 0), tie), w * .52, 'beam')
        TK.beam(n, pt(c.mid, tie + .07), pt(c.mid, c(c.mid) - off - .06), w * .28, 'beam')


def house():
    F1 = PH.F1; n = 'foyer'; b0, b1 = PH.BRIDGE; G = PH.GALLERY_U; ui0, ui1, vi0, vi1 = P.inner(P.rooms[n]); s0, s1 = PH.STAIR['cross']
    for lo, hi in (((G, vi0), (ui1, vi1)), ((ui0, b0), (G, b1))):                  # the gallery and the bridge
        box(n, (*lo, F1 - .30), (*hi, F1 - .04), 'plaster', False); box(n, (*lo, F1 - .04), (*hi, F1), 'oak', False); colbox(n, (*lo, F1 - .30), (*hi, F1))
    for lo, hi in (((G - .03, vi0), (G, b0)), ((G - .03, b1), (G, vi1)), ((ui0, b0 - .03), (G - .03, b0)), ((ui0, b1), (G - .03, b1 + .03))): box(n, (*lo, F1 - .31), (*hi, F1 - .0), 'frame', False)
    floating_stair(n, PH.STAIR['base'], F0, F1, PH.STAIR['cross'])
    rail(n, (G - .06, vi0 + .02), (G - .06, b0 - .06), F1); rail(n, (G - .06, b1 + .06), (G - .06, vi1 - .02), F1)
    rail(n, (s1 + .06, b0 + .03), (G - .10, b0 + .03), F1); rail(n, (ui0, b1 - .03), (G - .10, b1 - .03), F1)
    u0, u1, v0, v1, zt = PH.CHIMNEY                                                 # the chimney and the great room's fire
    box('ext', (u0, v0, F0 - 4.3), (u1 + .02, v1, zt), 'vstone'); box('ext', (u0 - .12, v0 - .12, zt), (u1 + .14, v1 + .12, zt + .18), 'charcoal')
    for du in (.35, .8): box('ext', (u0 + du - .12, (v0 + v1) / 2 - .12, zt + .18), (u0 + du + .12, (v0 + v1) / 2 + .12, zt + .6), 'frame', False)
    uw = P.inner(P.rooms['great'])[0]; c0, c1 = 3.7, 6.9                            # breast with a long open hearth, stone, timber mantel
    for a, b, d, e in TK.rects_minus(c0, c1, F0, PH.CG, [(c0 + .5, c1 - .5, F0 + .35, F0 + 1.15)]): box('great', (uw, a, d), (uw + .55, b, e), 'vstone')
    box('great', (uw, c0 + .5, F0 + .35), (uw + .06, c1 - .5, F0 + 1.15), 'nero', False); box('great', (uw + .06, c0 + .5, F0 + .35), (uw + .55, c1 - .5, F0 + .37), 'nero', False)
    box('great', (uw + .55, c0 - .1, F0), (uw + 1.0, c1 + .1, F0 + .30), 'nero'); box('great', (uw, c0 - .15, F0 + 1.45), (uw + .72, c1 + .15, F0 + 1.57), 'beam')
    for i in range(9): box('great', (uw + .22, c0 + .75 + i * .2, F0 + .37), (uw + .32, c0 + .87 + i * .2, F0 + .45 + .05 * (i % 3)), 'cove', False)
    TK.LIGHTS['great'].append((uw + .8, (c0 + c1) / 2, F0 + .7, .8, 5.5, (1.0, .55, .22)))
    for rn, at in (('master', (1.6, 5.0, 8.4)), ('bed2', (3.6, 6.5, 9.4))):
        r = P.rooms[rn]; c = P.ceil(r); i = P.inner(r); trusses(rn, c, 'u', at, i[0], i[1], F1 + 3.6)
    # light fixtures
    B.ring('great', -9.5, 6.2, F0 + 2.55, 1.0, 1.5, 11); B.downlights('great', 2.6, 1.1, .38, 5.5, avoid=[(-10.8, -8.2, 4.9, 7.5)])
    for u in (-12.6, -10.6): B.pendant('kitchen', u, -6.2, F0 + 2.05, 1.5, 'v', .8, 6.5)
    B.pendant('kitchen', -6.2, -6.5, F0 + 2.2, 2.2, 'v', 1.0, 8); B.downlights('kitchen', 2.7, 1.0, .36, 5.5, avoid=[(-13, -10, -7.4, -5), (-7, -5.4, -8, -5)])
    for v in (-6.0, -1.2, 7.4): B.ring('foyer', -.4, v, F0 + 4.1 if v != 7.4 else F0 + 4.1, .75, 1.3, 11)
    for v in (-7.5, -4.6, -1.6, 1.2, 7.6): KB_down(n, (PH.GALLERY_U + 3.4) / 2, v, F1 - .30)
    for v in (3.3, 4.8): KB_down(n, -.4, v, F1 - .30)
    B.downlights('cinema', 2.8, .9, .16, 4.5, KB.SOFT)
    for t in (3.2, 6.2, 9.2): B.wall_lamp('cinema', 'E', t, F0 + 1.7, .3, 4); B.wall_lamp('cinema', 'W', t + (.9 if t < 4 else 0), F0 + 2.45 if t < 4 else F0 + 1.7, .3, 4) if t != 3.2 else None
    B.downlights('office', 2.5, .9, .42, 5.5); B.downlights('guest', 2.6, .9, .42, 5.5)
    B.ring('master', -9.0, 6.4, F1 + 3.0, .9, 1.4, 12); [B.wall_lamp('master', 'S', t, F1 + 1.5, .35, 4) for t in (-11.9, -8.1)]; [B.wall_lamp('master', 'E', t, F1 + 1.9, .35, 5) for t in (1.0, 7.5, 10)]; [B.wall_lamp('master', 'W', t, F1 + 1.9, .35, 5) for t in (4.2, 6.8, 11.2)]
    B.ring('bed2', 9.5, 6.4, F1 + 3.0, .8, 1.3, 12); [B.wall_lamp('bed2', 'W', t, F1 + 1.9, .35, 5) for t in (2.2, 7.5, 10.5)]; [B.wall_lamp('bed2', 'E', t, F1 + 1.9, .3, 5) for t in (2.0, 6.5, 11)]
    for rn in ('mbath', 'dressing', 'bed3', 'bath'): B.downlights(rn, 2.4, .8, .42, 5.5)
    for u, v, sd in ((-15.5, 5.9 + 1, 'W'), (-15.5, 3.8, 'W'), (-15.5, -1.6, 'W'), (-15.5, -9.5, 'W'), (15.5, 2, 'E'), (15.5, -6, 'E'), (15.5, 11, 'E'), (-14.6, 12, 'N'), (-3.2, 12, 'N'), (4.2, 12, 'N'), (14.8, 12, 'N'), (-14.6, -12, 'S'), (-3.2, -12, 'S'), (4.4, -12, 'S'), (14.6, -12, 'S')): B.ext_lamp(u, v, F0 + 2.3, sd)
    for s0, s1 in ((7.2, 11.0), (-.2, 3.4)):                                        # garden steps down to the pool terrace (3 x 0.20)
        for k in (1, 2): box('ext', (-15.55 - .40 * k, s0 - .15 * k, F0 - 1.2), (-15.55 - .40 * (k - 1), s1 + .15 * k, F0 - .20 * k), 'limestone', False)
        TK.colprism('ext', -16.75, -15.5, s0 - .1, s1 + .1, lambda a: F0 - 1.2, lambda a: F0 - .6 + (a + 16.75) / 1.25 * .6, stairs=True)
    for k in (1, 2): box('ext', (-2.1 - .15 * k, 9.05 + .40 * (k - 1), F0 - 1.2), (3.1 + .15 * k, 9.05 + .40 * k, F0 - .18 * k), 'limestone', False)     # and to the north terrace (3 x 0.18)
    TK.colvprism('ext', -2.2, 3.2, 9.0, 10.25, lambda a: F0 - 1.2, lambda a: F0 - (a - 9.0) / 1.25 * .55)
    # the entrance canopy: timber soffit, black edge, two posts
    box('ext', (-1.6, -11.6, F0 + 2.75), (2.6, -9.0, F0 + 2.95), 'timber'); box('ext', (-1.68, -11.68, F0 + 2.72), (2.68, -11.6, F0 + 3.0), 'frame', False)
    for u in (-1.68, 2.6): box('ext', (u, -11.6, F0 + 2.72), (u + .08, -9.0, F0 + 3.0), 'frame', False)
    for u in (-1.5, 2.38): box('ext', (u, -11.5, F0 - .6), (u + .12, -11.38, F0 + 2.75), 'frame')
    for u in (-.4, 1.4):
        box('ext', (u - .08, -10.4, F0 + 2.72), (u + .08, -10.24, F0 + 2.76), 'sconce', False); TK.LIGHTS['ext'].append((u, -10.3, F0 + 2.6, .5, 6, KB.WARM))


def KB_down(n, u, v, c, e=.40, fo=5.5, rgb=KB.WARM):
    box(n, (u - .09, v - .09, c - .025), (u + .09, v + .09, c + .01), 'steel', col=False); box(n, (u - .07, v - .07, c - .055), (u + .07, v + .07, c - .01), 'lamp', col=False)
    TK.LIGHTS[n].append((u, v, c - .15, e, fo, rgb))


def works():
    n = 'hstair'; u0, u1, v0, v1 = P.inner(P.rooms[n]); H = PW.HOLE
    for a, b, c, d in TK.rects_minus(u0, u1, v0, v1, [H]): box(n, (a, c, F0 - .30), (b, d, F0), 'conc')
    TK.stair(n, 'v', PW.STAIR['base'], -1, PW.B0, F0, PW.STAIR['cross'], mat='conc', nosing='yellow', fill_to=PW.B0)
    rail(n, (H[0] - .05, H[2] + .03), (H[0] - .05, H[3]), F0); rail(n, (H[0] - .09, H[3] + .05), (u1, H[3] + .05), F0)
    # the tunnel: straight run, then a skewed end that meets the barn's doorway
    n = 'tunnel'; t0, (a, b) = PW.T0, PW.TV; zf = lambda u: PW.B0 - .1 * (PW.PLAN.blocks['shop']['u0'] - u) / (PW.PLAN.blocks['shop']['u0'] - t0); zc = lambda u: zf(u) + 2.3
    TE = -12.05; TK.prism(n, t0, TE, a, b, lambda u: zf(u) - .3, zf, 'conc'); TK.prism(n, t0, TE, a - .2, b + .2, zc, lambda u: zc(u) + .2, 'wall')
    for c, d in ((a - .2, a), (b, b + .2)): TK.prism(n, t0, TE, c, d, lambda u: zf(u) - .3, zc, 'wall')
    (p0, q0), (p1, q1) = PW.DOORWAY; zb = PB.B0; quad = [(t0, a), (t0, b), (p0, q0), (p1, q1)]                     # (p0: v_barn 4.3 = the north corner, p1: 5.7)

    def slab(pts, z0, z1, mat): TK.mesh(n, [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)
    slab(quad, zb - .3, zb, 'conc'); slab(quad, zb + 2.3, zb + 2.5, 'wall')
    for (xa, ya), (xb, yb) in (((t0, b), (p0, q0)), ((p1, q1), (t0, a))):
        L = math.hypot(xb - xa, yb - ya); nx, ny = (yb - ya) / L * .2, -(xb - xa) / L * .2
        cx, cy = sum(x for x, _ in quad) / 4, sum(y for _, y in quad) / 4
        if (xa + nx - cx) ** 2 + (ya + ny - cy) ** 2 < (xa - nx - cx) ** 2 + (ya - ny - cy) ** 2: nx, ny = -nx, -ny
        slab([(xa, ya), (xb, yb), (xb + nx, yb + ny), (xa + nx, ya + ny)], zb - .3, zb + 2.3, 'wall')
    KB.emit('lab', 'u', TE, -11.64, a, b, PW.B0 - .3, PW.B0, 'conc'); KB.PORTALS.append(dict(frm=IDS['lab'], to=PW.TUN_ID, corners=TK.portal_u(-12, a, b, PW.B0, PW.B0 + 2.2, -1), kind='hole'))
    for c, d in ((a, a + .05), (b - .05, b)): KB.emit('lab', 'u', -12, -11.64, c, d, PW.B0, PW.B0 + 2.2, 'frame', False)
    KB.emit('lab', 'u', -12, -11.64, a + .05, b - .05, PW.B0 + 2.15, PW.B0 + 2.2, 'frame', False)
    for k in range(6):                                                              # caged bulkhead lamps on the tunnel wall, pipes along it
        u = -14 - k * 3.4; z = zf(u) + 1.95; box(n, (u - .16, a, z - .08), (u + .16, a + .05, z + .08), 'frame', False); box(n, (u - .13, a + .05, z - .055), (u + .13, a + .08, z + .055), 'sconce', False); TK.LIGHTS[n].append((u, a + .25, z, .32, 5, KB.SOFT))
    for z, w in ((2.12, .07), (1.75, .05)): TK.prism(n, t0 + .05, TE - .02, b - .06 - w, b - .06, lambda u: zf(u) + z, lambda u: zf(u) + z + w, 'steel', False)
    for k in range(5): u = -13.5 - k * 4; box(n, (u - .04, b - .17, zf(u) + 1.70), (u + .04, b, zf(u) + 2.22), 'frame', False)
    # workshop: steel portal frames under the vault, strip lights, the retaining face outside is the land's own
    r = P.rooms['workshop']; c = P.ceil(r); i = P.inner(r); trusses('workshop', c, 'v', (-9, -4.5, 0, 4.4), i[2], i[3], F0 + 4.75, .16)
    for u in (-9.5, -5.0, -.5, 3.6):
        for v in (-3.6, .3, 3.6): B.pendant('workshop', u, v, F0 + 4.05, 1.8, 'u', .95, 9.5, KB.SOFT)
    B.downlights('gear', 2.4, .9, .45, 5.5, KB.SOFT)
    for u in (-9.5, -6, -2.5):
        for v in (-4.4, 0, 4.4): B.pendant('lab', u, v, PW.B0 + 2.75, 1.5, 'u', .75, 6.5, KB.COOL)
    for rn, rgb in (('packing', KB.SOFT), ('stash', KB.WARM), ('armory', KB.SOFT)): B.downlights(rn, 2.2, .9, .48, 5.5, rgb)
    for v in (-5.8, -2.2): B.wall_lamp('hstair', 'S' if v < -5 else 'N', 8.0, F0 + 1.8, .45, 5.5);
    B.wall_lamp('hstair', 'N', 8.0, PW.B0 + 1.9, .45, 5.5); B.wall_lamp('hstair', 'S', 8.0, PW.B0 + 1.9, .45, 5.5)
    for u in (-7.25, -2.75, 1.65, 5.95, 11.6): B.ext_lamp(u, 7.0, F0 + 2.7, 'N', .55, 7)


def barn():
    n = 'cellar'; u0, u1, v0, v1 = P.inner(P.rooms[n]); zt = F0
    box(n, (u0, v0, zt - .30), (u1, PB.STAIR_TOP, zt), 'conc'); box(n, (u0, 2.35, zt - .30), (u1, v1, zt), 'conc')
    TK.stair(n, 'v', PB.STAIR['base'], -1, PB.B0, F0, PB.STAIR['cross'], mat='conc', nosing='yellow', fill_to=PB.B0)
    rail(n, (u0, 2.30), (u1, 2.30), F0)
    t = PB.TUNNEL; KB.PORTALS.append(dict(frm=PW.TUN_ID, to=IDS['cellar'], corners=TK.portal_u(-10, t['v0'], t['v1'], PB.B0, t['z1'], 1), kind='hole'))
    KB.emit(n, 'u', -10.045, u0, t['v0'], t['v1'], PB.B0 - .3, PB.B0, 'conc')
    for c, d in ((t['v0'], t['v0'] + .05), (t['v1'] - .05, t['v1'])): KB.emit(n, 'u', -10, u0, c, d, PB.B0, t['z1'], 'frame', False)
    KB.emit(n, 'u', -10, u0, t['v0'] + .05, t['v1'] - .05, t['z1'] - .05, t['z1'], 'frame', False)
    B.wall_lamp(n, 'N', -9.0, PB.B0 + 1.8, .4, 5); B.wall_lamp(n, 'S', -9.0, F0 + 1.8, .4, 5); B.wall_lamp(n, 'E', .6, F0 + 1.2, .35, 5)
    r = P.rooms['barn']; c = P.ceil(r); i = P.inner(r); trusses('barn', c, 'v', (-1.6, 1.6, 4.8, 8.0), i[2], i[3], F0 + 5.0, .18)
    box('ext', (-1.9, -6.97, F0 - 1.2), (9.4, -6.55, F0 - .175), 'limestone', False); TK.colvprism('ext', -1.9, 9.4, -7.05, -6.5, lambda a: F0 - 1.2, lambda a: F0 - .35 + (a + 7.05) / .55 * .35)   # the step down to the terrace (2 x 0.175)
    u0, u1, v0, v1, z = PB.CANOPY                                                    # the terrace canopy: timber roof on black posts
    box('ext', (u0, v0, z - .22), (u1, v1, z), 'timber'); box('ext', (u0 - .08, v0 - .08, z - .28), (u1 + .08, v0, z + .05), 'frame', False)
    for a in (u0 - .08, u1): box('ext', (a, v0, z - .28), (a + .08, v1, z + .05), 'frame', False)
    for k in range(5): a = u0 + .1 + (u1 - u0 - .34) * k / 4; box('ext', (a, v0 + .12, F0 - 2.5), (a + .14, v0 + .26, z - .22), 'frame')
    for k in range(6): a = u0 + 1.4 + k * 3.4; box('ext', (a - .09, -8.4, z - .25), (a + .09, -8.22, z - .21), 'sconce', False); TK.LIGHTS['ext'].append((a, -8.3, z - .4, .5, 6, KB.WARM))
    u0, u1, v0, v1, zt = PB.CHIMNEY; box('ext', (u0, v0, F0 - 5), (u1, v1, zt), 'vstone'); box('ext', (u0 - .12, v0 - .12, zt), (u1 + .12, v1 + .12, zt + .18), 'charcoal')
    for u, v in ((8, 0), (4.8, 0), (1.6, 0)): B.ring('barn', u - 1.6, v, F0 + 4.0, .9, 1.2, 11)
    B.downlights('studio', 2.0, .8, .35, 5, KB.SOFT); B.downlights('wc', 2.0, .8, .45, 5)
    for u, v, sd in ((9.4, 6.5, 'N'), (4.2, 6.5, 'N'), (-.2, 6.5, 'N'), (-9.4, 6.5, 'N'), (10, 5.9, 'E'), (10, -5.9, 'E'), (-10, 3.2, 'W'), (-10, -3.2, 'W')): B.ext_lamp(u, v, F0 + 2.3, sd)


def gate():
    B.downlights('guard', 2.0, .8, .5, 5, KB.SOFT)
    for u, v, sd in ((-2.25, 1.6, 'W'), (2.25, -1.8, 'E'), (1.9, 2.25, 'N'), (-1.9, -2.25, 'S')): B.ext_lamp(u, v, F0 + 2.2, sd)


globals()[WHAT]()
import furnish
FP, FC = furnish.place(WHAT, IDS)
for d in FC: TK.colbox(d[0], d[1], d[2])
furnish.built(WHAT, TK, KB, B)
KB.leaf_geometry(LEAVES)
if WHAT == 'barn':                                                                 # its interior collision goes into the workshop MLO's frame
    a, (du, dv) = PW.rel(); REL = Matrix.Translation((du, dv, 0)) @ Matrix.Rotation(a, 4, 'Z'); _mc = TK.merge_cols

    def merge(objs):
        interior = objs is TK.COLS; out = _mc(objs)
        if interior:
            for o in out: o.data.transform(REL)
        return out
    TK.merge_cols = merge
SOFTEN = .62                                                                        # (r1: the rooms washed out by day and glared at night)
for n in IDS: TK.LIGHTS[n][:] = [(u, v, z, e * SOFTEN, fo, *c) for u, v, z, e, fo, *c in TK.LIGHTS[n]]
info = TK.export_all({n: f'vc_{n}' for n in IDS}, {'ext': f'vc_{WHAT}_ext', **{k: 'vc_' + k for k in LEAVES}}, {'house': 'vc_house', 'works': 'vc_works', 'barn': 'vc_works_barn', 'gate': 'vc_gate'}[WHAT], f'vc_{WHAT}_col')
json.dump({'drawables': info, 'portals': KB.PORTALS, 'props': KB.PROPS + FP, 'doors_ext': KB.DOORS_EXT, 'ids': IDS, 'rooms': {n: {'z': P.zrange(P.rooms[n]) if n in P.rooms else [PB.B0, PB.B0 + 2.5]} for n in IDS}}, open(OUT / 'build.json', 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f'{WHAT}.blend'))
print('BLD_PASS', WHAT, json.dumps({'portals': len(KB.PORTALS), 'props': len(KB.PROPS), 'furniture': len(FP), 'lights': sum(len(v) for v in TK.LIGHTS.values())}), flush=True)
