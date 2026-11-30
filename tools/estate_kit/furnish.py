"""All furniture of the estate: place() for build_bld.py, built() draws what is made in the kit (counters, loaded shelves, the bar, the stage,
neon), main = the checks + review/furniture_*.png.  py furnish.py -> FURNISH_PASS"""
import math, sys
import furn_kit as FK
import furn_house, furn_works, furn_barn
import plan_house, plan_works, plan_barn, plan_gate


def place(what, ids): return FK.entities(what, ids), FK.colliders(what)


def built(what, TK, KB, B):
    P = B.P
    for b, n, (u0, v0, u1, v1), z, mat in FK.COUNTERS:
        if b == what: TK.box(n, (u0, v0, P.rooms[n]['z0'] + z), (u1, v1, P.rooms[n]['z0'] + z + .04), mat)
    for b, n, side, t, w, d, h, lv, mat, glow, z0 in FK.SHELVES:
        if b != what: continue
        r = P.rooms[n]; u0, u1, v0, v1 = P.inner(r); z = r['z0'] + z0; ax = 'u' if side in 'WE' else 'v'; at = {'W': u0, 'E': u1, 'S': v0, 'N': v1}[side]; sg = KB.sign(side)
        E = lambda a, b_, q0, q1, za, zb, m, col=False: KB.emit(n, ax, *sorted((at + sg * q0, at + sg * q1)), a, b_, za, zb, m, col)
        E(t - w / 2, t + w / 2, 0, .04, z, z + h, mat)
        for a in (t - w / 2, t + w / 2 - .035): E(a, a + .035, .04, d, z, z + h, mat)
        for k in range(lv + 1):
            za = z + (h - .035) * k / lv; E(t - w / 2 + .035, t + w / 2 - .035, .04, d - .004, za, za + .035, mat)
            if glow and k: E(t - w / 2 + .06, t + w / 2 - .06, .05, .07, za - .025, za - .002, 'sconce')
        KB.emit(n, ax, *sorted((at, at + sg * d)), t - w / 2, t + w / 2, z, z + h, mat, False) if False else TK.colbox(n, *[(p[0], p[1], p[2]) for p in (((t - w / 2, min(at, at + sg * d), z), (t + w / 2, max(at, at + sg * d), z + h)) if ax == 'v' else ((min(at, at + sg * d), t - w / 2, z), (max(at, at + sg * d), t + w / 2, z + h)))])
        if glow:
            c = at + sg * (d + .35)
            for q in (-w / 4, w / 4): TK.LIGHTS[n].append(((t + q, c) if ax == 'v' else (c, t + q)) + (z + h * .6, .28, 3.5, KB.WARM))
    for b, n, side, t, z, w, h, at, sg, mat, fl in FK.MIRRORS:                                  # frames + the mirror portals (playbook 02, Mirrors)
        if b != what: continue
        ax = 'u' if side in 'WE' else 'v'; c0, c1 = sorted((at, at + sg * .05)); a, e = t - w / 2, t + w / 2
        for p, q, za, zb in ((a - .03, e + .03, z - .03, z), (a - .03, e + .03, z + h, z + h + .03), (a - .03, a, z, z + h), (e, e + .03, z, z + h)): KB.emit(n, ax, c0, c1, p, q, za, zb, mat, False)
        KB.emit(n, ax, *sorted((at, at + sg * .015)), a, e, z, z + h, 'charcoal', False)
        KB.PORTALS.append(dict(frm=P.rooms[n]['id'], to=0, corners=B.quad(ax, at + sg * .034, a, e, z, z + h, -sg), kind='mirror', flags=fl))
    for b, n, u0, u1, v, z in FK.MEDIA:
        if b != what: continue
        TK.box(n, (u0, v, z), (u1, v + .12, z + 2.25), 'walnut'); TK.box(n, (u0 - .02, v - .015, z + 2.25), (u1 + .02, v + .135, z + 2.28), 'frame', False)
        TK.box(n, (u0 - .1, v + .12, z + .08), (u1 + .1, v + .55, z + .46), 'walnut'); TK.box(n, (u0 - .1, v + .12, z + .46), (u1 + .1, v + .56, z + .50), 'nero'); TK.box(n, (u0 - .02, v + .16, z), (u1 + .02, v + .50, z + .08), 'frame', False)
        k = u0 - .1 + (u1 - u0 + .2) / 4
        for i in range(3): TK.box(n, (k - .006, v + .55, z + .10), (k + .006, v + .575, z + .44), 'frame', False); k += (u1 - u0 + .2) / 4
        TK.box(n, (u0 + .05, v + .12, z + .52), (u1 - .05, v + .16, z + .54), 'sconce', False)
    F0 = P.F0
    if what == 'barn':
        a = furn_barn.BAR; n = 'barn'; h = F0 + a['h']
        TK.box(n, (a['u0'], a['v0'] + .08, F0), (a['u1'], a['v1'] - .02, h - .05), 'walnut'); TK.box(n, (a['u0'] - .06, a['v0'] - .04, h - .05), (a['u1'] + .06, a['v1'] + .04, h), 'nero')
        k = a['u0'] + .1
        while k < a['u1'] - .2: TK.box(n, (k, a['v0'] + .06, F0 + .15), (k + .04, a['v0'] + .08, h - .12), 'brass', False); k += .34
        TK.box(n, (a['u0'] + .04, a['v0'] + .03, h - .085), (a['u1'] - .04, a['v0'] + .05, h - .055), 'ledp', False)
        TK.box(n, (a['u0'], a['v0'] - .16, F0 + .16), (a['u1'], a['v0'] - .12, F0 + .20), 'brass', False)
        for i in range(6): u = a['u0'] + .4 + i; TK.box(n, (u, a['v0'] - .16, F0), (u + .04, a['v0'] + .08, F0 + .16), 'brass', False)
        for i in range(4): TK.LIGHTS[n].append((a['u0'] + .7 + i * 1.5, a['v0'] - .35, F0 + .75, .3, 3.0, (.62, .16, 1.0)))
        for u in (-.95, .5, 1.95): B.pendant(n, u, 4.25, F0 + 2.2, 1.2, 'u', .55, 6)
        # the DJ stage by the west partition: riser, led edge, light bar with moving colours; the dance floor
        TK.box(n, (-3.64, -1.75, F0), (-1.5, 1.25, F0 + .30), 'charcoal'); TK.box(n, (-1.5, -1.75, F0 + .20), (-1.47, 1.25, F0 + .25), 'ledp', False)
        TK.box(n, (-1.5, -.6, F0), (-1.2, .1, F0 + .15), 'charcoal')
        for i in range(5):
            for j in range(4):
                u, v = -1.0 + i * 1.0, -1.7 + j * 1.05; TK.box(n, (u, v, F0), (u + .97, v + 1.02, F0 + .012), ('nero', 'ledp', 'nero', 'ledb', 'nero')[(i + 2 * j) % 5], False)
        for i, (m, rgb) in enumerate((('ledp', (.62, .16, 1.0)), ('ledb', (.15, .45, 1.0)), ('ledr', (1.0, .10, .22)), ('ledb', (.15, .45, 1.0)), ('ledp', (.62, .16, 1.0)))):
            v = -1.5 + i * .65; TK.box(n, (-3.64, v - .05, F0 + 2.2), (-3.54, v + .05, F0 + 3.6), m, False); TK.LIGHTS[n].append((-3.1, v, F0 + 2.8, .35, 6.5, rgb))
        TK.beam(n, (-2.0, -2.2, F0 + 4.0), (-2.0, 2.2, F0 + 4.0), .12, 'frame')
        for i in range(4): v = -1.8 + i * 1.2; TK.box(n, (-2.1, v - .1, F0 + 3.72), (-1.9, v + .1, F0 + 3.92), 'frame', False); TK.box(n, (-2.07, v - .07, F0 + 3.69), (-1.93, v + .07, F0 + 3.72), ('ledp', 'ledb')[i % 2], False); TK.LIGHTS[n].append((-1.7, v, F0 + 3.4, .5, 8, ((.62, .16, 1.0), (.15, .45, 1.0))[i % 2]))
        for v in (-2.15, 2.15): TK.beam(n, (-2.0, v, F0 + 4.0), (-2.0, v, F0 + 5.2), .05, 'frame')
    if what == 'works':
        n = 'workshop'
        for u0, u1 in ((-11.3, -7.7), (-6.8, -3.2), (-2.3, 1.3), (2.0, 5.6)):                  # bay lines + a drain
            for u in (u0 - .06, u1): TK.box(n, (u, -1.8, F0), (u + .06, 6.2, F0 + .006), 'yellow_d', False)
        TK.box(n, (-11.4, -2.0, F0), (5.7, -1.94, F0 + .006), 'yellow_d', False)
        for u in (-9.5, -5.0):                                                                  # two-post lift frames
            for s in (-1, 1): TK.box(n, (u + s * 1.5 - .14, -1.2, F0), (u + s * 1.5 + .14, -.8, F0 + 3.3), 'orange'); TK.box(n, (u + s * 1.5 - .3, -1.4, F0), (u + s * 1.5 + .3, -.6, F0 + .03), 'dark', False)
            TK.box(n, (u - 1.36, -1.08, F0 + 3.18), (u + 1.36, -.92, F0 + 3.3), 'orange', False)
        n = 'lab'                                                                               # extract ducts over the benches
        z = plan_works.B0
        TK.box(n, (-11.4, -2.65, z + 2.85), (-.5, -2.15, z + 3.15), 'steel', False); TK.box(n, (-11.4, 1.0, z + 2.85), (-.5, 1.4, z + 3.15), 'steel', False)


def main():
    from pathlib import Path
    bad = []; rev = Path(__file__).resolve().parent.parent / 'review'; rev.mkdir(exist_ok=True)
    for b, P, Z in (('house', plan_house.PLAN, furn_house.ZONES), ('works', plan_works.PLAN, furn_works.ZONES), ('barn', plan_barn.PLAN, furn_barn.ZONES), ('gate', plan_gate.PLAN, [])):
        e = FK.check(b, P, Z); bad += [(b,) + q for q in e]; FK.sheet(b, P, rev / f'furniture_{b}.png')
        print(b, len(FK.PLACED[b]), 'pieces,', len(e), 'problems')
    miss = sorted({i['model'] for v in FK.PLACED.values() for i in v if not i['model'].startswith('#') and not FK.ytyp_ok(i['model'])})
    for q in bad: print('  ', *q)
    print('no ytyp:', miss) if miss else None
    print('FURNISH_PASS' if not bad and not miss else f'FURNISH_FAIL {len(bad) + len(miss)}'); sys.exit(bool(bad or miss))


if __name__ == '__main__': main()
