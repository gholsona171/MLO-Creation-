"""Block Boyz, the life inside: BLOCK PARTY (Antonio picked concept C, 2026-11-30) as ONE list that the drawings, the build and the checks all
read: PROPS (Rockstar's own models, b3258, by bounding box), SOLIDS / PANES / PICS / LIGHTS (our own pieces). Building frame, metres.
A prop's front is its -y (read off the real meshes, concepts_life/out/sheet_*.png; TURN lists the ones that are not). Headings: 0 front to
the south (-y), 90 east, 180 north, 270 west. Pure Python + shapely for the check. Run: py -3 life.py -> LIFE_PASS {...} | LIFE_FAIL"""
import json, math, sys
from pathlib import Path
import club_plan as P, concept_v3 as C
T = Path(__file__).resolve().parent; FF = P.FF; FIN = .01
BB = {k: v for k, v in json.load(open(T.parent / 'concepts_life' / 'props_bb.json')).items()}      # the real meshes' boxes (propkit.py)
TURN = {'ch_chint09_seating_booth': 180, 'ch_chint02_urinal_flat': 270}      # the booth's open side is +y, the urinal's bowl +x
PROPS, SOLIDS, PANES, PICS, LIGHTS = [], [], [], [], []
VIOLET, BLUE, PINK, WARM, TEAL = (.55, .12, 1.0), (.12, .35, 1.0), (1.0, .10, .55), (1.0, .86, .68), (.45, 1.0, .85)
floor = lambda room: FIN + (FF if room in ('mezz', 'landing', 'meeting', 'office', 'presoffice') else 0.0)


# ---------------- placing
def rot(x, y, h): a = math.radians(h); return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def prop(room, m, x, y, h=0.0, z=0.0, kind='floor', tuck=None):
    """the model's bounding-box centre at (x, y), its underside z over the room's floor, its front turned to h. tuck: the piece it may stand into."""
    b = BB[m]; hh = (h + TURN.get(m, 0)) % 360; mx, my = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2; ox, oy = rot(mx, my, hh); hw, hd = (b[3] - b[0]) / 2, (b[4] - b[1]) / 2
    poly = [(x + rot(u, v, hh)[0], y + rot(u, v, hh)[1]) for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
    it = dict(room=room, model=m, pos=[round(x - ox, 4), round(y - oy, 4), round(floor(room) + z - b[2], 4)], heading=hh, kind=kind, poly=poly, bot=floor(room) + z, top=floor(room) + z + b[5] - b[2], x=x, y=y, h=h, tuck=tuck)
    PROPS.append(it); return it


def size(m): b = BB[m]; w, d = b[3] - b[0], b[4] - b[1]; return (d, w, b[5] - b[2]) if TURN.get(m, 0) % 180 else (w, d, b[5] - b[2])
def back(room, m, side, at, t, z=0.0, kind='floor', out=.004):
    """back to a straight wall: side = the wall's side of the room (N / S / E / W), at its face, t along it."""
    d = size(m)[1] / 2 + out
    return prop(room, m, *{'N': (t, at - d, 0), 'S': (t, at + d, 180), 'E': (at - d, t, 270), 'W': (at + d, t, 90)}[side], z, kind)


def on(room, m, x, y, z, h=0.0): return prop(room, m, x, y, h, z, 'on')


class At:
    """our own pieces in a frame at (x, y) on the room's floor, its front (-y) turned to h."""
    def __init__(s, room, x, y, h=0.0, z=0.0): s.room, s.x, s.y, s.h, s.z = room, x, y, h, floor(room) + z; s.foot = []
    def p(s, u, v, w): a, b = rot(u, v, s.h); return (round(s.x + a, 4), round(s.y + b, 4), round(s.z + w, 4))
    def box(s, u0, u1, v0, v1, w0, w1, mat, col=False):
        vs = [s.p(u, v, w) for w in (w0, w1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        SOLIDS.append(dict(room=s.room, mat=mat, col=col, verts=vs, faces=[(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))
        s.foot += [s.p(u, v, 0)[:2] for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]; return s
    def drum(s, r, w0, w1, mat, col=False, n=28):
        vs = [s.p(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), w) for w in (w0, w1) for i in range(n)]
        SOLIDS.append(dict(room=s.room, mat=mat, col=col, verts=vs, faces=[tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]))
        s.foot += [s.p(u, v, 0)[:2] for u, v in ((-r, -r), (r, -r), (r, r), (-r, r))]; return s
    def pane(s, u0, v0, u1, v1, w0, w1, col=True): PANES.append(dict(room=s.room, pts=[s.p(u0, v0, w0), s.p(u1, v1, w0), s.p(u1, v1, w1), s.p(u0, v0, w1)], col=col)); return s
    def pic(s, u0, u1, v, w0, w1, tex, emis): PICS.append(dict(room=s.room, tex=tex, emis=emis, pts=[s.p(u0, v, w0), s.p(u1, v, w0), s.p(u1, v, w1), s.p(u0, v, w1)])); return s
    def light(s, u, v, w, e, fo, rgb): LIGHTS.append((s.room,) + s.p(u, v, w) + (e, fo, rgb)); return s
    def piece(s, name, kind='floor'):
        loc = [rot(q[0] - s.x, q[1] - s.y, -s.h) for q in s.foot]; us, vs = [q[0] for q in loc], [q[1] for q in loc]     # its box in its own frame
        poly = [s.p(u, v, 0)[:2] for u, v in ((min(us), min(vs)), (max(us), min(vs)), (max(us), max(vs)), (min(us), max(vs)))]
        KIT.append(dict(room=s.room, model='#' + name, kind=kind, poly=poly, x=sum(q[0] for q in poly) / 4, y=sum(q[1] for q in poly) / 4, h=s.h)); return s
KIT = []


def truss(room, x0, y0, x1, y1, z, rods, sec=.3):
    """a straight box truss (four chords, ladder rungs and a diagonal a bay) at height z, hung on rods at the given distances along it."""
    L = math.dist((x0, y0), (x1, y1)); h = math.degrees(math.atan2(y1 - y0, x1 - x0)); t = At(room, x0, y0, h, z - floor(room)); s, c = sec / 2, .02
    for v in (-s, s):
        for w in (-s, s): t.box(0, L, v - c, v + c, w - c, w + c, 'steel')
    n = max(2, round(L / .6)); step = L / n
    for i in range(1, n):
        u = i * step
        for v in (-s, s): t.box(u - .012, u + .012, v - .012, v + .012, -s + c, s - c, 'steel')
        for w in (-s, s): t.box(u - .012, u + .012, -s + c, s - c, w - .012, w + .012, 'steel')
    for u in rods:
        q = t.p(u, 0, 0); t.box(u - .012, u + .012, -.012, .012, s - .05, C.roof_z(q[0], q[1]) - .15 - z + .05, 'steel')


def head(room, x, y, z, rgb, e=1.6, fo=9.0):
    """a club light under a truss: bracket, can, a lit lens and the real light 10 cm under it."""
    t = At(room, x, y, 0, z - floor(room)); t.box(-.10, .10, -.02, .02, -.22, -.16, 'charcoal').box(-.10, -.08, -.02, .02, -.42, -.22, 'charcoal').box(.08, .10, -.02, .02, -.42, -.22, 'charcoal')
    t.drum(.078, -.56, -.28, 'charcoal', n=16).drum(.065, -.585, -.555, {VIOLET: 'glowV', BLUE: 'glowB', PINK: 'glowP'}[rgb], n=16).light(0, 0, -.70, e, fo, rgb)


# ---------------- the hall: stage, dance floor, light truss
def stage():
    s = At('hall', 57.4, 22.4)
    s.box(-3.5, 3.5, -2.3, 2.3, 0, .56, 'charcoal', True).box(-3.54, 3.54, -2.34, 2.3, .56, .60, 'nero', True)
    s.box(-3.5, 3.5, -2.325, -2.30, .50, .53, 'glowV').box(-3.5, 3.5, -2.325, -2.30, .06, .09, 'glowV')
    for u in (-2.6, 2.6):                                           # two flights of two steps up the front
        s.box(u - .7, u + .7, -2.66, -2.345, 0, .38, 'charcoal', True).box(u - .7, u + .7, -2.98, -2.66, 0, .19, 'charcoal', True)
    s.box(-3.3, 3.3, 2.06, 2.22, .60, 4.30, 'charcoal', True)      # the LED wall
    s.pic(-3.2, 3.2, 2.045, .75, 4.2, 'ledwall', True)
    s.light(-1.6, 1.0, 2.6, 1.0, 5.0, VIOLET).light(1.6, 1.0, 2.6, 1.0, 5.0, VIOLET)
    for u in (-2.4, 0, 2.4): s.light(u, -2.6, .42, .35, 2.4, VIOLET)
    s.piece('stage')
    prop('hall', 'sf_prop_sf_dj_desk_02a', 57.4, 22.3, 180, .6, 'on')
    for x in (54.6, 60.2): prop('hall', 'ba_prop_battle_club_speaker_med', x, 22.0, 0, .6, 'on')
    prop('hall', 'ba_prop_club_smoke_machine', 55.6, 20.9, 0, .6, 'on')
    for x, y, h in ((52.6, 20.9, 22), (62.0, 18.6, 310)):           # the stacks: a sub with a full-range on it
        b = prop('hall', 'ba_prop_battle_club_speaker_dj', x, y, h); prop('hall', 'ba_prop_battle_club_speaker_large', x, y, h, b['top'] - b['bot'], 'on')


def dancefloor():
    s = At('hall', 56.4, 15.4); nx, ny = 14, 10; q = .6
    s.box(-4.28, 4.28, -3.08, 3.08, 0, .03, 'charcoal').box(-4.28, 4.28, -3.08, 3.08, 0, .045, None, True)
    for i in range(nx):
        for j in range(ny):
            u, v = -4.2 + i * q, -3.0 + j * q; k = ('tileV', 'tileB', 'tileP', 'tileD')[(i * 3 + j * 5 + (i * j) % 3) % 4]
            SOLIDS.append(dict(room='hall', mat=k, col=False, verts=[s.p(a, b, .045) for a, b in ((u + .015, v + .015), (u + q - .015, v + .015), (u + q - .015, v + q - .015), (u + .015, v + q - .015))], faces=[(0, 1, 2, 3)]))
    for u, v, c in ((-2.6, -1.6, VIOLET), (0, -1.6, BLUE), (2.6, -1.6, PINK), (-2.6, 1.6, PINK), (0, 1.6, VIOLET), (2.6, 1.6, BLUE)): s.light(u, v, .35, .5, 3.2, c)
    s.piece('dancefloor', 'flat')


def trusses():
    x0, x1, y0, y1, z = 52.2, 60.6, 12.2, 18.7, 5.3
    for a in ((x0, y0, x1, y0), (x0, y1, x1, y1)): truss('hall', *a, z, (.8, 7.6))
    for a in ((x0, y0 + .17, x0, y1 - .17), (x1, y0 + .17, x1, y1 - .17)): truss('hall', *a, z, (2.78,))
    cs = (VIOLET, PINK, BLUE)
    for i, x in enumerate((53.4, 55.4, 57.4, 59.4)): head('hall', x, y0, z - .14, cs[i % 3]); head('hall', x, y1, z - .14, cs[(i + 1) % 3])
    for i, y in enumerate((14.0, 16.9)): head('hall', x0, y, z - .14, cs[i]); head('hall', x1, y, z - .14, cs[i + 1])
    for x in (52.9, 59.9):                                          # the line arrays hang at the stage end
        prop('hall', 'ba_prop_battle_club_speaker_array', x, y1 + .02, 0, z - 1.35, 'hung'); At('hall', x, y1 + .02, 0, z - 1.35).box(-.012, .012, -.012, .012, .90, 1.22, 'steel')
    ax0, ax1, ay0, ay1, az = 24.0, 50.0, 9.4, 14.9, 7.4             # the long ring over the trucks and the aisle (above the pendants and the mezzanine's eye line)
    for y in (ay0, ay1): truss('hall', ax0, y, ax1, y, az, (1.0, 7.0, 13.0, 19.0, 25.0))
    for x in (ax0, ax1): truss('hall', x, ay0 + .17, x, ay1 - .17, az, (2.6,))
    for i, x in enumerate((26.0, 31.0, 36.0, 41.0, 46.0)): head('hall', x, ay0, az - .14, cs[i % 3], 1.6, 10.0); head('hall', x + 1.5, ay1, az - .14, cs[(i + 2) % 3], 1.6, 10.0)


def booth(room, x, y, h, dress=0, low='sf_int1_coff_tab002'):
    b = prop(room, 'ch_chint09_seating_booth', x, y, h); u, v = rot(0, -.62, h); t = prop(room, low, x + u, y + v, 0, 0, 'seat', b)
    z = t['top'] - t['bot']
    if dress == 0: on(room, 'ba_prop_club_champset', t['x'], t['y'], z, h)
    elif dress == 1:
        on(room, 'ba_prop_battle_ice_bucket', t['x'], t['y'], z); on(room, 'ba_prop_battle_champ_open', t['x'] + .24, t['y'] + .1, z)
        for i in range(4): on(room, 'ba_prop_battle_shot_glass_01', t['x'] - .22 + .1 * i, t['y'] - .25, z)
    else:
        on(room, 'prop_bottle_cognac', t['x'], t['y'] + .1, z); on(room, 'ex_prop_ashtray_luxe_02', t['x'] + .22, t['y'] - .1, z)
        for i in range(3): on(room, 'ba_prop_battle_shot_glass_01', t['x'] - .25 + .13 * i, t['y'] - .2, z)
    LIGHTS.append((room, t['x'], t['y'], t['top'] + .25, .22, 2.4, TEAL))       # its lit top
    return b


def high(room, x, y, stools=(0, 180), dress=True):
    t = prop(room, 'ba_prop_int_glam_table', x, y)
    for h in stools: u, v = rot(0, .62, h); prop(room, 'ba_prop_int_glam_stool', x + u, y + v, h, 0, 'seat', t)
    if dress: on(room, 'ba_prop_battle_champ_closed_02', x + .08, y + .06, t['top'] - t['bot']); on(room, 'ba_prop_battle_shot_glass_01', x - .12, y - .1, t['top'] - t['bot'])


def podium(x, y):
    s = At('hall', x, y); s.drum(.62, 0, .64, 'charcoal', True).drum(.60, .64, .70, 'nero', True).drum(.64, .56, .60, 'glowV').drum(.64, .04, .08, 'glowV')
    for a in (0, 120, 240): u, v = rot(.8, 0, a); s.light(u, v, .5, .3, 2.2, VIOLET)
    s.piece('podium'); prop('hall', 'prop_strip_pole_01', x, y, 0, .70, 'on')


def photowall(room, side, at, t, w, h=2.4):
    """a step-and-repeat board on a straight wall, two lit bars over it."""
    f = {'N': At(room, t, at - .004, 0), 'S': At(room, t, at + .004, 180), 'E': At(room, at - .004, t, 270), 'W': At(room, at + .004, t, 90)}[side]
    f.box(-w / 2, w / 2, -.06, 0, .1, .1 + h, 'charcoal').pic(-w / 2 + .03, w / 2 - .03, -.075, .13, .07 + h, 'photowall', False)
    for u in (-w / 4, w / 4):
        f.box(u - .3, u + .3, -.42, -.36, h + .16, h + .2, 'charcoal').box(u - .28, u + .28, -.41, -.37, h + .13, h + .155, 'lamp').box(u - .01, u + .01, -.36, -.06, h + .165, h + .185, 'steel').light(u, -.39, h + .02, .5, 3.0, WARM)
    f.box(-w / 2, w / 2, -.08, -.04, .04, .07, 'glowV').piece('photowall', 'wall')


def bottles(room, side, at, t, w, levels=4):
    """a lit bottle cabinet on a straight wall."""
    f = {'N': At(room, t, at - .004, 0), 'S': At(room, t, at + .004, 180), 'E': At(room, at - .004, t, 270), 'W': At(room, at + .004, t, 90)}[side]
    f.box(-w / 2, w / 2, -.03, 0, 0, 2.2, 'nero').box(-w / 2, -w / 2 + .03, -.36, -.03, 0, 2.2, 'charcoal', True).box(w / 2 - .03, w / 2, -.36, -.03, 0, 2.2, 'charcoal', True).box(-w / 2, w / 2, -.36, 0, 2.2, 2.24, 'charcoal')
    f.box(-w / 2 + .03, w / 2 - .03, -.36, -.03, 0, .8, 'charcoal', True); kinds = ('prop_bottle_cognac', 'ba_prop_battle_champ_closed', 'prop_bottle_macbeth', 'prop_bottle_brandy', 'ba_prop_battle_champ_closed_02', 'ba_prop_battle_whiskey_bottle_s'); k = 0
    for i in range(3):
        z = .80 + i * .47
        if i: f.box(-w / 2 + .03, w / 2 - .03, -.34, -.03, z - .03, z, 'steel')
        f.box(-w / 2 + .05, w / 2 - .05, -.05, -.04, z + .02, z + .035, 'glowV'); n = int((w - .2) / .17)
        for j in range(n):
            q = f.p(-w / 2 + .12 + j * (w - .24) / max(1, n - 1), -.19, 0); m = kinds[k % len(kinds)]; k += 1; on(room, m, q[0], q[1], z, f.h)
        f.light(0, -.22, z + .40, .18, 1.6, VIOLET)
    f.piece('bottles')


def hall():
    stage(); dancefloor(); trusses()
    booth('hall', 53.4, 5.9, 180, 0); booth('hall', 57.6, 6.3, 180, 1)
    high('hall', 51.6, 10.0); high('hall', 60.6, 9.4, (90, 270))
    podium(28.6, 9.0); podium(39.6, 9.2)
    for b in [b[0] for b in C.BAYS[1:]]: prop('hall', 'ba_prop_battle_club_speaker_large', b, 28.95, 0)
    photowall('hall', 'W', P.ZONE_X + P.EX + P.LN, 8.75, 3.2)
    c = At('hall', 18.65, 8.75); c.box(-1.1, 1.1, -1.5, 1.5, 0, .02, 'carpet').piece('carpet', 'flat')
    for y in (7.05, 10.45): prop('hall', 'vw_prop_vw_barrier_rope_01a', 18.9, y, 0)
    kinds = ('prop_bottle_cognac', 'ba_prop_battle_whiskey_bottle_s', 'prop_bottle_macbeth', 'ba_prop_battle_champ_closed', 'prop_bottle_brandy', 'ba_prop_battle_champ_closed_02')
    for lv, z in enumerate((1.53, 1.98)):                            # the back bar's two shelves (fit.BACKBAR)
        for i in range(28):
            y = 16.0 + i * .45
            on('hall', kinds[(i * 2 + lv) % 6], 17.50, y, z - FIN, 90)
    for y, k in ((18.2, 0), (21.4, 1), (24.6, 0)):                   # on the bar counter
        z = 1.08 - FIN
        on('hall', 'ba_prop_club_champset' if k == 0 else 'ba_prop_battle_ice_bucket', 19.55, y, z, 90)
    for y in (17.4, 19.8, 22.6, 25.6): on('hall', 'ba_prop_battle_shot_glass_01', 19.8, y, 1.08 - FIN); on('hall', 'ba_prop_battle_shot_glass_01', 19.72, y + .14, 1.08 - FIN)
    prop('hall', 'ch_prop_casino_bin_01a', 17.75, 11.35); prop('hall', 'sf_prop_sf_flightcase_01a', 62.1, 16.2, 270); prop('hall', 'sf_prop_sf_flightcase_01b', 52.2, 23.2, 0)
    # the mezzanine
    booth('mezz', 17.30 + .73, 26.2, 90, 2); booth('mezz', 17.30 + .73, 8.8, 90, 0); high('mezz', 21.0, 11.6, (90, 270))
    prop('mezz', 'ba_prop_battle_club_speaker_med', 18.0, 16.6, 90); prop('mezz', 'ba_prop_battle_club_speaker_med', 18.0, 20.6, 90)


def club():
    yN, yS = 8.0 - P.PT / 2, 18.0 - P.PT / 2; yl, yr = 8.0 + P.PT / 2, 18.0 + P.PT / 2; xw, xe, xz = 8.5 - P.PT / 2, 8.5 + P.PT / 2, P.ZONE_X - P.LN
    # pool room
    booth('poolroom', 5.2, 4.9, 90, 2)
    for x, y, s in ((7.7, 1.5, (90, 270)), (14.9, 5.4, (90, 270))): high('poolroom', x, y, s)
    for x, m in ((8.2, 'ch_prop_arcade_degenatron_01a'), (9.15, 'ch_prop_arcade_street_01b'), (10.1, 'ch_prop_arcade_invade_01a')): back('poolroom', m, 'N', yN, x)
    tv('poolroom', 'N', yN, 12.3, 1.45); sign('poolroom', 'N', yN, 9.15, 2.1, 1.05, 2.15, 'arched')
    # lobby
    s = At('lobby', 5.0, 12.6, 180); s.box(-1.5, 1.5, -.4, .4, 0, 1.02, 'charcoal', True).box(-1.55, 1.55, -.45, .45, 1.02, 1.08, 'nero', True).box(-1.45, 1.45, -.42, -.40, .95, .98, 'glowV').box(-1.45, 1.45, -.42, -.40, .05, .08, 'glowV').pic(-.45, .45, -.42, .20, .85, 'mono', True)
    s.light(0, -.7, .6, .35, 2.6, VIOLET).piece('reception'); on('lobby', 'vw_prop_casino_phone_01a', 5.9, 12.5, 1.08, 0); on('lobby', 'h4_prop_h4_cash_stack_01a', 4.1, 12.5, 1.08, 0)
    prop('lobby', 'ex_prop_offchair_exec_03', 5.0, 11.6, 180)
    photowall('lobby', 'N', yS, 6.2, 3.4); back('lobby', 'sf_prop_sf_sofa_chefield_01a', 'N', yS, 9.9); prop('lobby', 'ch_prop_ch_planter_01', 15.9, 17.3)
    # upstairs: landing
    b = booth('landing', 7.2, yS - .74, 0, 1); prop('landing', 'ch_prop_ch_planter_01', 10.0, 17.2)
    back('landing', 'ch_prop_arcade_street_01a', 'N', yS, 14.2)
    # meeting room
    t = prop('meeting', 'ex_off2a_boardtable', 9.6, 2.6)
    for x in (8.0, 9.05, 10.15, 11.2): prop('meeting', 'ex_prop_offchair_exec_03', x, 1.15, 180, 0, 'seat', t); prop('meeting', 'ex_prop_offchair_exec_03', x, 4.05, 0, 0, 'seat', t)
    prop('meeting', 'ex_prop_offchair_exec_01', 6.95, 2.6, 90, 0, 'seat', t)
    on('meeting', 'ba_prop_battle_ice_bucket', 9.6, 2.6, .80); on('meeting', 'prop_bottle_cognac', 9.95, 2.55, .80); on('meeting', 'ex_prop_ashtray_luxe_02', 8.8, 2.5, .80); on('meeting', 'sf_prop_sf_cash_roll_01a', 10.6, 2.7, .80)
    bottles('meeting', 'N', yN, 8.0, 2.4); prop('meeting', 'ch_prop_ch_planter_01', 15.9, 6.9)
    # president
    d = prop('presoffice', 'ex_office2a_desk', 12.8, 23.8); prop('presoffice', 'sf_prop_sf_offchair_exec_01a', 12.8, 25.25, 0, 0, 'seat', d)
    for x in (12.0, 13.6): prop('presoffice', 'ex_prop_offchair_exec_01', x, 22.35, 180, 0, 'seat', d)
    on('presoffice', 'h4_prop_h4_cash_stack_01a', 13.6, 23.8, .80); on('presoffice', 'vw_prop_casino_phone_01a', 11.8, 23.9, .80, 180); on('presoffice', 'ba_prop_battle_trophy_no1', 12.5, 23.4, .80)
    prop('presoffice', 'sf_int3_rug_004', 12.8, 23.3, 90, .004, 'flat'); back('presoffice', 'sf_prop_sf_sofa_chefield_01a', 'E', xz, 21.4); back('presoffice', 'h4_prop_h4_safe_01a', 'E', xz, 25.4)
    sign('presoffice', 'S', yr, 10.4, 1.8, .9, 1.5, 'arched'); tv('presoffice', 'S', yr, 14.9, 1.25, 'ledwall', 2.4); bottles('presoffice', 'W', xe, 24.0, 2.0)
    prop('presoffice', 'ch_prop_ch_planter_01', 9.2, 18.9)
    # studio
    s = At('office', 4.6, 23.6); s.box(-1.5, 1.5, -.5, .5, .70, .78, 'oak', True).box(-1.5, -1.42, -.45, .45, 0, .70, 'charcoal', True).box(1.42, 1.5, -.45, .45, 0, .70, 'charcoal', True).box(-1.42, 1.42, -.45, -.40, .1, .70, 'charcoal', True).box(-1.3, 1.3, -.52, -.49, .72, .75, 'glowV').piece('studio desk')
    on('office', 'sf_prop_sf_s_mixer_02a', 4.17, 23.68, .78, 0); on('office', 'sf_prop_sf_s_mixer_02a', 5.03, 23.68, .78, 0); on('office', 'ba_prop_battle_club_speaker_small', 3.4, 23.35, .78, 180); on('office', 'ba_prop_battle_club_speaker_small', 5.8, 23.35, .78, 180)
    prop('office', 'ex_prop_offchair_exec_03', 4.6, 24.75, 0); prop('office', 'sf_prop_sf_headphones_dj', 5.3, 23.5, 0, .79, 'on')
    b = At('office', 7.505, 22.1, 270); w, dd, zt = 1.15, .88, 2.3                    # the vocal booth: glass on a steel frame, an open doorway in front
    for u, v in ((-w, -dd), (w, -dd), (-w, dd), (w, dd), (-.45, -dd), (.45, -dd)): b.box(u - .03, u + .03, v - .03, v + .03, 0, zt, 'charcoal', True)
    for a in ((-w, w, -dd - .03, -dd + .03), (-w, w, dd - .03, dd + .03)): b.box(a[0], a[1], a[2], a[3], zt, zt + .06, 'charcoal')
    for u in (-w, w): b.box(u - .03, u + .03, -dd + .03, dd - .03, zt, zt + .06, 'charcoal'); b.pane(u, -dd + .03, u, dd - .03, .05, zt)
    b.pane(-w + .03, -dd, -.48, -dd, .05, zt).pane(.48, -dd, w - .03, -dd, .05, zt).box(-w, w, dd + .031, dd + .045, .0, zt, 'foam').light(0, 0, zt - .25, .35, 3.0, WARM).box(-.12, .12, -.12, .12, zt - .02, zt + .06, 'charcoal').box(-.09, .09, -.09, .09, zt - .035, zt - .015, 'lamp').box(-w + .03, -.12, -.02, .02, zt, zt + .05, 'charcoal').box(.12, w - .03, -.02, .02, zt, zt + .05, 'charcoal').piece('vocal booth')
    prop('office', 'h4_prop_h4_mic_dj_01a', 7.75, 22.1, 270, 0, 'in'); q = b.p(0, -dd - .05, 0); prop('office', 'sf_prop_sf_lightbox_rec_on_01a', q[0] - .035, q[1], 270, zt + .06, 'wall'); prop('office', 'sf_prop_sf_lightbox_rec_01a', q[0] + .02, q[1], 270, zt + .05, 'wall')
    back('office', 'sf_prop_sf_sofa_chefield_01a', 'S', yr, 6.2); prop('office', 'sf_prop_sf_guitars_rack_01a', 7.9, 25.4, 270); prop('office', 'sf_prop_sf_amp_01a', 7.95, 24.3, 270); prop('office', 'sf_prop_sf_flightcase_01b', 2.4, 20.6, 90)
    for y in (24.2, 24.8, 25.4): back('office', 'sf_prop_sf_lp_plaque_01a', 'E', xw, y, 1.55, 'wall')
    tv('office', 'S', yr, 6.2, 1.35, 'ledwall', 2.0)
    wc(yr, xw, xe, xz)


def stalls(room, side, at, y0, n, w=1.12, d=1.55):
    """n toilet stalls along a straight west / east wall, their doors standing half open."""
    f = At(room, at, y0, 270 if side == 'E' else 90); sg = 1 if side == 'E' else -1                 # local +v into the wall; u along it
    us = [(-sg * w * i) for i in range(n + 1)]
    f = At(room, at, y0, 270 if side == 'E' else 90)
    for i in range(n + 1): u = us[i]; f.box(u - .015, u + .015, -d + .05, -.004, .12, 2.05, 'stall', True).box(u - .03, u + .03, -d - .03, -d + .05, 0, 2.08, 'steel')
    for i in range(n):
        a, b = sorted((us[i], us[i + 1])); c = (a + b) / 2; q = f.p(c, 0, 0); back(room, 'prop_toilet_01', side, at, q[1], 0, 'in')
        f.box(a + .03, a + .22, -d - .012, -d + .012, .12, 2.05, 'stall', True).box(b - .10, b - .03, -d - .012, -d + .012, .12, 2.05, 'stall', True)
        h = At(room, *f.p(a + .22, -d, 0)[:2], f.h - 70); h.box(0, .76, -.012, .012, .12, 2.05, 'stall')
    f.piece('stalls')


def sinks(room, side, at, t, n, pitch=1.2):
    f = {'S': At(room, t, at + .004, 180), 'E': At(room, at - .004, t, 270)}[side]; w = n * pitch
    f.box(-w / 2, w / 2, -.50, 0, .74, .80, 'nero', True).box(-w / 2 + .05, w / 2 - .05, -.44, -.02, .30, .74, 'charcoal', True).box(-w / 2, w / 2, -.03, 0, 1.05, 1.95, 'nero').box(-w / 2, w / 2, -.04, -.03, 1.97, 2.0, 'lamp').light(0, -.35, 1.95, .35, 2.6, WARM)
    for i in range(n): q = f.p(-w / 2 + pitch * (i + .5), -.25, 0); on(room, 'v_res_mbsink', q[0], q[1], .80, f.h)
    f.piece('sinks')


def wc(yr, xw, xe, xz):
    stalls('mens', 'E', xw, 22.4, 3); sinks('mens', 'S', yr, 6.3, 2)
    for y in (20.1, 21.2): back('mens', 'ch_chint02_urinal_flat', 'E', xw, y, .35, 'wall')
    back('mens', 'prop_handdry_01', 'S', yr, 4.6, 1.15, 'wall')
    stalls('womens', 'W', xe, 21.2, 4); sinks('womens', 'S', yr, 10.2, 2); sinks('womens', 'E', xz, 22.5, 2, 1.1)
    back('womens', 'prop_handdry_01', 'S', yr, 13.6, 1.15, 'wall'); prop('womens', 'ch_prop_casino_bin_01a', 16.4, 19.0); prop('mens', 'ch_prop_casino_bin_01a', 8.1, 18.8)


def sign(room, side, at, t, w, h, z, tex):
    f = {'N': At(room, t, at - .004, 0), 'S': At(room, t, at + .004, 180)}[side]
    f.box(-w / 2 - .06, w / 2 + .06, -.035, 0, z - .06, z + h + .06, 'charcoal').pic(-w / 2, w / 2, -.05, z, z + h, tex, True).box(-w / 2 - .06, w / 2 + .06, -.055, -.035, z - .05, z - .02, 'glowV').light(0, -.6, z + h / 2, .35, 2.6, VIOLET)


def tv(room, side, at, t, z, tex='ledwall', w=2.2):
    """a flat screen on a straight wall showing the club's own picture."""
    f = {'N': At(room, t, at - .004, 0), 'S': At(room, t, at + .004, 180), 'E': At(room, at - .004, t, 270)}[side]; h = w * .5
    f.box(-w / 2 - .03, w / 2 + .03, -.06, 0, z - .03, z + h + .03, 'charcoal').pic(-w / 2, w / 2, -.075, z, z + h, tex, True).light(0, -.6, z + h / 2, .25, 2.4, VIOLET)


def lounge(room, x, y, h, gap=1.45, m='sf_prop_sf_sofa_chefield_01a', dress=0):
    """two sofas facing each other over a lit table, on a carpet."""
    for k in (0, 180):
        u, v = rot(0, gap, h + k); prop(room, m, x + u, y + v, h + k)
    t = prop(room, 'sf_int1_coff_tab002', x, y, h); z = t['top'] - t['bot']; LIGHTS.append((room, x, y, t['top'] + .25, .22, 2.4, TEAL))
    on(room, ('ba_prop_club_champset', 'ba_prop_battle_ice_bucket', 'prop_bottle_cognac')[dress], x, y, z, h)
    At(room, x, y, h).box(-1.7, 1.7, -2.1, 2.1, 0, .02, 'carpet').piece('carpet', 'flat')


def strip(room, side, at, a, b, z, every=2.4):
    """a violet LED line along a straight wall, its real lights just off it."""
    if side in 'NS': f = At(room, (a + b) / 2, at - (.004 if side == 'N' else -.004), 0 if side == 'N' else 180)
    else: f = At(room, at - (.004 if side == 'E' else -.004), (a + b) / 2, 270 if side == 'E' else 90)
    L = b - a; f.box(-L / 2, L / 2, -.05, 0, z - .03, z + .05, 'charcoal').box(-L / 2 + .02, L / 2 - .02, -.068, -.05, z - .01, z + .03, 'glowV'); n = max(1, round(L / every))
    for i in range(n): f.light(-L / 2 + L * (i + .5) / n, -.25, z, .28, 3.2, VIOLET)


def foam(room, at, a, b, z0, z1, q=.5):
    """acoustic panels on the studio's east wall."""
    f = At(room, at - .004, (a + b) / 2, 270); L = b - a; n, m = round(L / q), round((z1 - z0) / q)
    for i in range(n):
        for j in range(m): f.box(-L / 2 + L * i / n + .01, -L / 2 + L * (i + 1) / n - .01, -.05 - .02 * ((i + j) % 2), 0, z0 + (z1 - z0) * j / m + .01, z0 + (z1 - z0) * (j + 1) / m - .01, 'foam' if (i + j) % 2 else 'carpet')


def more():
    yN, yS = 8.0 - P.PT / 2, 18.0 - P.PT / 2; yl, yr = 8.0 + P.PT / 2, 18.0 + P.PT / 2; xw, xe, xz = 8.5 - P.PT / 2, 8.5 + P.PT / 2, P.ZONE_X - P.LN; zc = P.FF - P.SLAB - .17
    xh = P.ZONE_X + P.EX + P.LN
    strip('hall', 'W', xh, 4.2, 28.4, P.FF - P.SLAB - .12); strip('mezz', 'W', xh, 4.2, 14.4, 2.95); strip('mezz', 'W', xh, 17.6, 28.4, 2.95)
    booth('hall', 61.0, 7.4, 225, 2); high('hall', 55.5, 9.6, (0, 90, 225)); high('hall', 50.6, 6.6, (45, 225))
    # lobby
    lounge('lobby', 10.6, 13.4, 0); strip('lobby', 'N', yS, 2.0, 16.9, zc); sign('lobby', 'N', yS, 9.9, 1.1, 1.1, 1.35, 'mono'); prop('lobby', 'ch_prop_ch_planter_01', 2.6, 16.4)
    prop('lobby', 'vw_prop_vw_barrier_rope_01a', 5.0, 14.1, 0); on('lobby', 'ba_prop_battle_trophy_dancer', 5.0, 12.5, 1.08, 180)
    # pool room
    strip('poolroom', 'N', yN, 2.4, 16.9, zc); prop('poolroom', 'ch_prop_ch_planter_01', 16.3, 7.3); high('poolroom', 13.2, .2, (20, 200))
    # landing
    strip('landing', 'N', yS, 2.0, 16.9, zc); lounge('landing', 10.4, 13.2, 0, dress=1); sign('landing', 'N', yS, 7.2, 1.9, .95, 1.55, 'arched'); back('landing', 'ch_prop_arcade_degenatron_01a', 'N', yS, 15.1); high('landing', 4.4, 11.6, (0, 180)); prop('landing', 'ch_prop_ch_planter_01', 2.5, 17.0)
    # meeting
    strip('meeting', 'N', yN, 2.4, 16.9, zc); tv('meeting', 'N', yN, 13.9, 1.2, 'ledwall', 2.4); back('meeting', 'sf_prop_sf_sofa_chefield_01a', 'E', xz, 5.2); At('meeting', 9.6, 2.6).box(-2.6, 2.6, -1.6, 2.0, 0, .02, 'carpet').piece('carpet', 'flat')
    prop('meeting', 'ch_prop_ch_planter_01', 2.9, 6.6); back('meeting', 'h4_prop_h4_safe_01a', 'N', yN, 6.1)
    # president
    strip('presoffice', 'S', yr, 8.6, 16.9, zc); strip('presoffice', 'E', xz, 18.2, 26.6, zc); prop('presoffice', 'sf_int1_coff_tab002', 15.1, 21.4); LIGHTS.append(('presoffice', 15.1, 21.4, P.FF + .76, .22, 2.4, TEAL)); on('presoffice', 'ba_prop_club_champset', 15.1, 21.4, .5)
    for y in (20.8, 21.4, 22.0): back('presoffice', 'sf_prop_sf_lp_plaque_01a', 'E', xz, y, 1.5, 'wall')
    prop('presoffice', 'ch_prop_ch_planter_01', 16.4, 18.7); prop('presoffice', 'ch_prop_ch_planter_01', 9.4, 27.0)
    # studio
    strip('office', 'E', xw, 18.2, 27.2, zc); foam('office', xw, 18.3, 20.8, .6, 2.6); At('office', 4.6, 25.0).box(-1.6, 1.6, -.8, .8, 0, .02, 'carpet').piece('carpet', 'flat'); prop('office', 'sf_prop_sf_drum_kit_01a', 4.9, 21.1, 180); prop('office', 'ch_prop_ch_planter_01', 2.6, 18.9)
    # washrooms
    strip('mens', 'E', xw, 18.2, 27.4, zc); strip('womens', 'W', xe, 18.2, 27.6, zc); strip('womens', 'E', xz, 18.2, 27.2, zc)
    for x, y in ((13.2, 23.6), (12.1, 24.6)): prop('womens', 'apa_mp_h_stn_foot_stool_01', x, y)
    prop('womens', 'ch_prop_ch_planter_01', 9.3, 27.0); prop('womens', 'ch_prop_ch_planter_01', 16.3, 25.6); prop('mens', 'ch_prop_ch_planter_01', 7.8, 27.0); prop('womens', 'ch_prop_casino_bin_01a', 16.6, 20.8); back('mens', 'prop_soap_disp_01', 'S', yr, 4.95, 1.15, 'wall')


hall(); club(); more()
# ---------------- the check
BAYW = P.BAY_DOOR[0] / 2
KEEP = {'hall': [('drive-in 1', 20.8, 26.2, -4, 2.0), ('drive-in 2', 37.8, 43.2, -4, -.5), ('the aisle', 22.5, 51.0, 11.0, 15.2), ('the zone door', 17.3, 18.6, 12.0, 14.4), ('the lounge slider', 62.0, 64, 10.8, 14.0), ('the back door', 19.3, 21.0, 28.4, 30), ('the bar', 17.3, 21.2, 15.4, 29)]
                + [(f'lift {i}', (a + b) / 2 - 2.0, (a + b) / 2 + 2.0, 22.6, 27.0) for i, (a, b) in enumerate(C.BAYS[:4])] + [(f'bay door {i}', (a + b) / 2 - BAYW, (a + b) / 2 + BAYW, 16, 30) for i, (a, b) in enumerate(C.BAYS)],
        'poolroom': [('the door', 4.0, 6.4, 6.8, 8), ('the pool table', 9.4, 12.6, 2.95, 5.05), ('the cue rack', 13.6, 15.2, 7.4, 8)], 'lobby': [('the pool room door', 4.0, 6.4, 8, 9.4), ('a door', 3.0, 4.0, 16.8, 18), ('a door', 12.0, 13.0, 16.8, 18), ('the zone door', 15.8, 17, 12.0, 14.4), ('the stair', 11.0, 17.0, 8.0, 10.2)],
        'mens': [('the door', 3.0, 4.0, 18, 19.2)], 'womens': [('the door', 12.0, 13.0, 18, 19.2)], 'meeting': [('the door', 4.0, 5.0, 6.8, 8), ('the chapter sign', 10.1, 11.9, 7.8, 8)],
        'landing': [('a door', 4.0, 5.0, 8, 9.2), ('a door', 3.0, 4.0, 16.8, 18), ('a door', 12.0, 13.0, 16.8, 18), ('the zone door', 15.8, 17, 12.0, 13.5), ('the stair', 11.2, 16.8, 8.0, 10.0), ('the deck slider', 0, 1.6, 12.4, 15.6)],
        'office': [('the door', 3.0, 4.0, 18, 19.2)], 'presoffice': [('the door', 12.0, 13.0, 18, 19.2)], 'mezz': [('the landing door', 17.3, 18.4, 12.0, 13.5), ('the DJ', 18.6, 22, 16.4, 20.6)]}


def poly_of(room):
    from shapely.geometry import Polygon, box
    if room == 'mezz': return Polygon([(17.30, P.MEZZ_Y0 + .1), (P.MEZZ_X1 - .12, P.MEZZ_Y0 + .1), (P.MEZZ_X1 - .12, 29.2), (17.30, 29.2)])
    q = Polygon(P.RUN['back'] + P.RUN['front'] + P.RUN['east'][1:-1]) if room == 'hall' else Polygon(P.RUN['club']).union(box(P.ZONE_X - 1, -2.5, P.ZONE_X + 2, 29))
    q = q.buffer(-.30, join_style=2)          # (the clubhouse ends on the zone wall, not on an outer wall)
    if room == 'hall': return q
    x0, x1, y0, y1 = P.ROOMS[0 if room in P.ROOMS[0] else 1][room]; h = P.PT / 2
    return q.intersection(Polygon([(x0 + h, y0 + h), (min(x1 - h, P.ZONE_X - P.LN), y0 + h), (min(x1 - h, P.ZONE_X - P.LN), y1 - h), (x0 + h, y1 - h)]))


def check(items):
    from shapely.geometry import Polygon, box, Point
    bad = []; its = [(i, Polygon(i['poly'])) for i in items if i['kind'] not in ('on', 'in', 'hung')]
    for i, p in its:
        if not poly_of(i['room']).buffer(.006).contains(p): bad.append((i['room'], i['model'], round(i['x'], 1), round(i['y'], 1), 'outside its room', round(p.difference(poly_of(i['room'])).area, 3)))
        if i['kind'] == 'flat': continue
        for n, x0, x1, y0, y1 in KEEP.get(i['room'], []):
            if p.intersection(box(x0, y0, x1, y1)).area > .004: bad.append((i['room'], i['model'], round(i['x'], 1), round(i['y'], 1), 'blocks ' + n))
        if i['room'] == 'hall':
            tx, ty, tr, _ = C.TURNTABLE
            if p.distance(Point(tx, ty)) < tr + .5: bad.append((i['model'], i['x'], i['y'], 'on the turntable'))
            for x, y, h in C.DISPLAY[1:]:
                if p.distance(Point(x, y)) < 1.4: bad.append((i['model'], i['x'], i['y'], 'in a display truck'))
    so = [(i, p) for i, p in its if i['kind'] in ('floor', 'seat')]
    for a in range(len(so)):
        for b in range(a):
            A, B = so[a][0], so[b][0]
            if A['room'] != B['room'] or A.get('tuck') is B or B.get('tuck') is A: continue
            if so[a][1].intersection(so[b][1]).area > .01: bad.append((A['room'], A['model'], round(A['x'], 1), round(A['y'], 1), 'in', B['model'], round(so[a][1].intersection(so[b][1]).area, 2)))
    return bad


if __name__ == '__main__':
    items = PROPS + KIT
    if '--plant' in sys.argv:
        k = sys.argv[sys.argv.index('--plant') + 1]
        {'door': lambda: prop('meeting', 'ch_prop_ch_planter_01', 4.5, 7.4), 'wall': lambda: prop('lobby', 'ch_prop_ch_planter_01', 16.9, 15.5), 'clash': lambda: prop('hall', 'ba_prop_int_glam_table', 53.0, 5.9), 'aisle': lambda: prop('hall', 'ba_prop_int_glam_table', 40.0, 13.0)}[k](); items = PROPS + KIT
    b = check(items); [print(x) for x in b]
    print('LIFE_FAIL' if b else 'LIFE_PASS', json.dumps({'props': len(PROPS), 'models': len({p['model'] for p in PROPS}), 'pieces': len(KIT), 'solids': len(SOLIDS), 'lights': len(LIGHTS), 'clashes': len(b)}))
