"""Renders a life concept (data.py) inside the BUILT club (../site/bb/club.blend, real walls / stairs / glass / bar / fittings) with modelled
stand-in furniture. Cycles. Nothing here goes into the game.
Run: blender -b ../site/bb/club.blend --python render.py -- <A|B|C> [views...]   -> out/<key>_<view>.png"""
import bpy, sys, json, math, random
from pathlib import Path
from mathutils import Vector, Matrix
T = Path(__file__).resolve().parent; R = T.parent; sys.path.insert(0, str(R / 'tools')); sys.path.insert(0, str(T))
import concept_v3 as C, club_plan as P
from standins import *
import data as D
A = sys.argv[sys.argv.index('--') + 1:]; CON = next(c for c in D.CONCEPTS if c['key'] == A[0]); S = CON['style']; K = CON['key']; FF = P.FF
random.seed(3); sc = bpy.context.scene
B = json.load(open(R / 'site' / 'bb' / 'build.json'))
for o in list(sc.objects):
    st = getattr(o, 'sollum_type', '')
    if o.type == 'LIGHT': bpy.data.objects.remove(o); continue
    if 'BOUND' in str(st).upper() or o.name.startswith('col') or (o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('col')): o.hide_render = True
WALL = mat('c_wall', S['wall'], .75 if K == 'B' else .45); WOOD = mat('c_wood', S['wood'], .45); SEAT = mat('c_seat', S['seat'], .5); FLOOR = mat('c_floor', S['floor'], .12 if K != 'B' else .28)
ACC = mat('c_acc', S['accent'], .3, emit=7 if K != 'A' else 5); GOLD = mat('c_gold', (.83, .6, .22), .22, 1.0); CLUB = mat('c_club', S['club'], .6); STEEL = mat('c_steel', (.35, .36, .38), .3, .9); DARK = mat('c_dark', (.02, .02, .022), .35)
WARM = mat('c_lamp', S['light'], .3, emit=9); PAPER = mat('c_paper', (.8, .78, .72), .8); RED = mat('c_red', (.55, .03, .02), .3, .2); GREEN = mat('c_green', (.03, .20, .09), .8); LEAFM = mat('c_leaf', (.05, .16, .04), .7); RUB = mat('c_rub', (.015, .015, .015), .9)
WHT = mat('c_white', (.8, .8, .8), .25); GLS = mat('c_glass', (.75, .82, .85), .05, alpha=.22); BLU = mat('c_blue', (.05, .3, .6), .2, emit=2.0); CARD = mat('c_card', (.45, .30, .16), .9); BRK = WALL
FELT = mat('c_felt', {'A': (.10, .02, .03), 'B': (.02, .18, .08), 'C': (.08, .02, .20)}[K], .9)
WG = mat('c_wglass', (.45, .55, .62), .03, alpha=.22)
SWAP = [('white render', WHITE), ('soffit', mat('soffit', (.5, .5, .5), .7)), ('charcoal', DARK), ('window glass', WG), ('railglass', GLS), ('glass', GLS), ('led', WARM), ('lamp', WARM), ('oak', WOOD), ('nerofloor', FLOOR), ('nero', DARK), ('concrete', CONC), ('plaster', CLUB),
        ('shopwall', WALL), ('hall ceiling', mat('hallceil', (.03, .03, .032), .7)), ('ceiling', mat('ceil', (.55, .55, .54), .8) if K == 'B' else DARK), ('bronze', GOLD if K == 'A' else STEEL), ('brass', GOLD if K == 'A' else STEEL), ('steel', STEEL), ('yellow', mat('yellow', (.9, .7, .05), .5) if K == 'B' else ACC), ('tile', WHT)]
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render: continue
    for sl in o.material_slots:
        m = sl.material
        if not m: continue
        n = m.name.lower(); s = next((v for k, v in SWAP if k in n), None)
        if s: sl.material = s
LEAF = {}
for o in sc.objects:
    root = o
    while root.parent: root = root.parent
    if root.name in ('bb_door', 'bb_frontdoor', 'bb_backdoor', 'bb_slider', 'bb_bay', 'bb_glassbay') and o.type == 'MESH' and not o.hide_render: LEAF.setdefault(root.name, []).append(o); o.hide_render = True
for q in B['props'] + B['doors_ext']:
    M_ = Matrix.Translation(Vector(q['pos'])) @ Matrix.Rotation(math.radians(q['heading']), 4, 'Z')
    for o in LEAF.get(q['model'], []):
        c = bpy.data.objects.new(o.name + '_r', o.data); sc.collection.objects.link(c); c.matrix_world = M_ @ o.matrix_world


# ---------------- furniture: each kind built in its own frame (front -y), then set in place
class F:
    def __init__(s): s.o = []
    def b(s, x0, x1, y0, y1, z0, z1, m, r=0.0):
        o = box('f', x0, x1, y0, y1, z0, z1, m); s.o.append(o)
        if r: bv = o.modifiers.new('b', 'BEVEL'); bv.width = r; bv.segments = 3
    def c(s, x, y, z0, z1, r, m, rot=None, n=24): s.o.append(cyl('f', x, y, z0, z1, r, m, rot, n))
    def light(s, x, y, z, e, rgb, r=.15):
        l = bpy.data.lights.new('l', 'POINT'); l.energy = e; l.color = rgb; l.shadow_soft_size = r; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = (x, y, z); s.o.append(o)
    def text(s, t, x, y, z, size, m, depth=.02):
        c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = depth; c.materials.append(m)
        try: c.font = bpy.data.fonts.load('C:/Windows/Fonts/ariblk.ttf')
        except Exception: pass
        o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (x, y, z); s.o.append(o)
    def put(s, x, y, z, hd):
        M_ = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(hd), 4, 'Z'); bpy.context.view_layer.update()
        for o in s.o: o.matrix_world = M_ @ o.matrix_world


def wheel(f, x, y, z, r=.42, w=.28, rot=(math.pi / 2, 0, 0)):
    f.c(x, y, z - w / 2, z + w / 2, r, RUB, rot); f.c(x, y, z - w / 2 - .01, z + w / 2 + .01, r * .62, GOLD if K == 'A' else CHROME, rot, 6); f.c(x, y, z - w / 2 - .02, z + w / 2 + .02, r * .2, DARK, rot)


def build(k, w, d, h):
    f = F(); x, y = w / 2, d / 2
    if k == 'sofa':
        f.b(-x, x, -y, y, .12, .42, SEAT, .05); f.b(-x, x, y - .25, y, .35, h, SEAT, .07)
        for q in (-1, 1): f.b(*sorted((q * x, q * (x - .22))), -y, y, .12, .62, SEAT, .06)
        n = max(2, round(w / .9))
        for i in range(n): a = -x + .24 + (w - .48) * i / n; f.b(a + .01, a + (w - .48) / n - .01, -y + .02, y - .26, .40, .50, SEAT, .04)
        f.b(x - .62, x - .28, y - .36, y - .26, .5, .78, ACC if False else GOLD if K == 'A' else RED, .05)
    elif k == 'booth':
        f.b(-x, x, y - .5, y, .1, .45, SEAT, .04); f.b(-x, x, y - .14, y, .4, h, SEAT, .05)
        for q in (-1, 1): f.b(*sorted((q * x, q * (x - .5))), -y, y - .5, .1, .45, SEAT, .04); f.b(*sorted((q * x, q * (x - .14))), -y, y, .4, h, SEAT, .05)
        f.c(0, -.25, .0, .42, .1, STEEL); f.c(0, -.25, .42, .46, .45, DARK); f.b(-x, x, y, y + .02, .04, .07, ACC)
        for i in range(4): f.c(-.2 + .13 * i, -.2 - .1 * (i % 2), .46, .62 + .08 * (i % 2), .03, GOLD if i % 2 else GLS)
    elif k == 'chair':
        f.b(-x, x, -y, y, .38, .48, SEAT, .05); f.b(-x, x, y - .12, y, .45, h, SEAT, .05); f.c(0, 0, 0, .38, .05, STEEL); f.c(0, 0, 0, .03, .26, STEEL)
    elif k == 'stool': f.c(0, 0, h - .1, h, x, SEAT); f.c(0, 0, 0, h - .1, .03, STEEL); f.c(0, 0, 0, .03, x, STEEL)
    elif k in ('ctable', 'table', 'countdesk', 'desk'):
        top = GOLD if False else WOOD
        f.b(-x, x, -y, y, h - .06, h, top, .015)
        for qx in (-1, 1):
            f.b(*sorted((qx * (x - .06), qx * (x - .16))), -y + .08, y - .08, 0, h - .06, DARK)
        if k == 'ctable':
            f.c(-.2, .05, h, h + .28, .045, GLS); f.c(.0, -.1, h, h + .1, .04, GOLD); f.b(.15, .45, -.1, .12, h, h + .03, PAPER)
        if k == 'table':
            for i in range(int(w / 1.2)):
                a = -x + .6 + i * 1.2; f.b(a - .15, a + .15, -y + .12, -y + .34, h, h + .012, PAPER); f.c(a + .28, y - .3, h, h + .12, .035, GLS)
            f.b(-.5, .5, -.18, .18, h, h + .03, ACC)
        if k == 'desk':
            f.b(-.35, .35, -.02, .02, h + .12, h + .5, DARK); f.b(-.08, .08, -.04, .08, h, h + .14, STEEL); f.b(-.95, -.6, -.25, .2, h, h + .03, PAPER); f.c(.8, .1, h, h + .3, .02, GOLD); f.c(.8, .1, h + .28, h + .42, .11, WARM); f.light(.8, .1, h + .5, 6, S['light'])
            for i in range(4): f.b(.35 + .14 * (i % 2), .47 + .14 * (i % 2), -.3 + .18 * (i // 2), -.15 + .18 * (i // 2), h, h + .06 + .03 * i, GREEN)
        if k == 'countdesk':
            for i in range(10): f.b(-1.0 + .2 * i, -.86 + .2 * i, -.2, .1, h, h + .05 + .05 * (i * 7 % 4), GREEN)
    elif k in ('bar', 'counter', 'reception'):
        f.b(-x, x, -y, y, .05, h - .05, WOOD if k != 'counter' else STEEL); f.b(-x - .05, x + .05, -y - .1, y + .05, h - .05, h, DARK); f.b(-x, x, -y - .03, -y - .005, h - .14, h - .1, ACC)
        if K != 'B':
            for i in range(int(w / .12)): f.b(-x + .12 * i, -x + .12 * i + .06, -y - .02, -y, .08, h - .2, WOOD)
        else:
            for i in range(int(w / .5)): f.b(-x + .5 * i + .02, -x + .5 * i + .48, -y - .012, -y, .1, h - .2, RED if i % 3 == 0 else STEEL)
        for i in range(5): f.c(-x + .5 + i * (w - 1) / 4, .05, h, h + .24, .035, GLS if i % 2 else GOLD)
        f.b(x - .6, x - .25, -.1, .2, h, h + .3, DARK); f.light(0, -y - .4, h - .2, 10, S['accent'])
    elif k in ('bottles', 'shelf', 'trophies', 'merch', 'toolwall'):
        f.b(-x, x, y - .03, y, 0, h, WOOD if k != 'toolwall' else STEEL); n = max(3, int(h / .42))
        if k == 'bottles': f.b(-x, x, -y, y, 0, .9, WOOD)
        for i in range(n + 1):
            z = (.9 if k == 'bottles' else .12) + (h - (.9 if k == 'bottles' else .12) - .04) * i / n
            if k == 'toolwall' and z > .95: continue
            f.b(-x, x, -y + .04, y - .03, z, z + .03, DARK)
            if i and k != 'toolwall': f.b(-x + .05, x - .05, -y + .06, -y + .08, z - .015, z - .001, ACC)
            if i < n and k != 'toolwall':
                u = -x + .12
                while u < x - .12:
                    if k == 'bottles': f.c(u, random.uniform(-.06, .06), z + .03, z + .03 + random.uniform(.2, .3), .035, random.choice((GLS, GOLD, mat('b1', (.10, .22, .08), .1), mat('b2', (.25, .07, .02), .1), WHT)), n=10); u += .13
                    elif k == 'shelf': ww = random.uniform(.2, .42); f.b(u, min(u + ww, x - .06), -y + .08, y - .06, z + .03, z + random.uniform(.15, .32), random.choice((CARD, RED, STEEL, DARK, BLU if False else CARD))); u += ww + .05
                    elif k == 'trophies': f.c(u, 0, z + .03, z + .1, .06, DARK, n=12); f.c(u, 0, z + .1, z + random.uniform(.22, .32), .05, GOLD, n=12); u += .28
                    else: f.b(u, u + .3, -y + .08, y - .06, z + .03, z + .11, random.choice((DARK, RED, WHT, STEEL))); f.b(u, u + .3, -y + .09, y - .06, z + .11, z + .18, random.choice((DARK, WHT, RED))); u += .36
        if k == 'toolwall':
            f.b(-x, x, -y, y - .05, 0, .9, RED, .02)
            for r_ in range(4):
                for c_ in range(3): f.b(-x + .05 + c_ * (w - .1) / 3 + .01, -x + .05 + (c_ + 1) * (w - .1) / 3 - .01, -y - .015, -y, .12 + r_ * .19, .28 + r_ * .19, DARK)
            for i in range(14): a = -x + .12 + i * (w - .24) / 13; hh = random.uniform(.15, .4); f.b(a - .015, a + .015, y - .06, y - .03, 1.75 - hh, 1.75, CHROME); f.b(a - .04, a + .04, y - .06, y - .03, 1.75, 1.82, random.choice((RED, DARK)))
            f.b(-x, x, -y + .02, y - .04, .9, .94, STEEL); f.b(-.5, -.2, -.1, .1, .94, 1.15, RED); f.c(.3, 0, .94, 1.2, .07, mat('can', (.1, .3, .6), .3)); f.b(-x, x, y - .12, y - .06, 2.1, 2.14, WARM); f.light(0, -.2, 2.0, 14, S['light'])
        else: f.light(0, -y - .5, h * .7, 14, S['accent'] if k != 'shelf' else S['light'])
        if k == 'merch': f.text('BLOCK BOYZ', 0, -y - .02, h + .2, .3, ACC)
    elif k == 'pool':
        f.b(-x, x, -y, y, .62, .86, WOOD, .04); f.b(-x + .14, x - .14, -y + .14, y - .14, .84, .872, FELT)
        for qx in (-1, 1):
            for qy in (-1, 1): f.b(*sorted((qx * (x - .1), qx * (x - .28))), *sorted((qy * (y - .1), qy * (y - .28))), 0, .62, WOOD)
        for i in range(9): f.c(random.uniform(-x + .4, x - .4), random.uniform(-y + .4, y - .4), .872, .925, .028, random.choice((RED, GOLD, WHT, BLU, DARK)), n=12)
        f.b(-.9, .9, -.06, .06, 1.95, 2.03, DARK); f.b(-.85, .85, -.04, .04, 1.92, 1.95, WARM); f.light(0, 0, 1.85, 60, S['light'])
    elif k == 'poker':
        f.b(-x, x, -y, y, h - .1, h, WOOD, .3); f.b(-x + .14, x - .14, -y + .14, y - .14, h, h + .01, GREEN if K != 'B' else FELT, .004); f.c(0, 0, 0, h - .1, .22, DARK)
        for i in range(12): f.c(random.uniform(-x + .3, x - .3), random.uniform(-y + .25, y - .25), h + .01, h + .03 + .02 * (i % 4), .03, random.choice((RED, WHT, DARK, GOLD)), n=12)
        f.c(0, 0, 2.6, 2.8, .4, GOLD if K == 'A' else DARK); f.c(0, 0, 2.58, 2.6, .36, WARM); f.light(0, 0, 2.4, 60, S['light'])
    elif k in ('plinth', 'podium'):
        f.c(0, 0, 0, h, x, DARK if K != 'B' else STEEL, n=48); f.c(0, 0, .02, .05, x + .02, ACC, n=48)
        if k == 'plinth': f.c(0, 0, h, h + .02, x * .9, GOLD, n=48); wheel(f, 0, 0, h + .46)
        else: f.c(0, 0, h, h + 1.9, .03, STEEL); f.c(0, 0, h - .03, h + .005, x + .015, ACC, n=48)
        f.light(0, 0, h + 1.4, 10, S['light'])
    elif k == 'rug': f.b(-x, x, -y, y, .012, .025, mat('c_rug', {'A': (.09, .03, .03), 'B': (.07, .06, .05), 'C': (.05, .02, .09)}[K], .95)); f.b(-x + .2, x - .2, -y + .2, y - .2, .025, .028, mat('c_rug2', {'A': (.14, .05, .035), 'B': (.12, .10, .08), 'C': (.08, .03, .14)}[K], .95))
    elif k == 'plant':
        f.c(0, 0, 0, .5, .28, DARK)
        for i in range(22):
            a = random.uniform(0, 6.28); r_ = random.uniform(.1, .5); hh = random.uniform(.9, h); o = box('leaf', -.05, .05, 0, .5, 0, .01, LEAFM); o.rotation_euler = (random.uniform(.3, 1.2), 0, a); o.location = (math.cos(a) * r_ * .2, math.sin(a) * r_ * .2, hh * .7); f.o.append(o)
        f.c(0, 0, .5, h * .75, .03, WOOD)
    elif k == 'safe': f.b(-x, x, -y, y, 0, h, STEEL, .03); f.c(0, -y - .02, h * .5 - .02, h * .5 + .02, .13, GOLD, (math.pi / 2, 0, 0))
    elif k == 'cash':
        for i in range(6): f.b(-.25 + .17 * (i % 3), -.11 + .17 * (i % 3), -.15 + .2 * (i // 3), .02 + .2 * (i // 3), .76, .82 + .04 * (i % 3), GREEN)
    elif k == 'aquarium': f.b(-x, x, -y, y, 0, .8, WOOD); f.b(-x, x, -y, y, h - .12, h, WOOD); f.b(-x + .03, x - .03, -y + .03, y - .03, .8, h - .12, BLU); f.light(0, -y - .4, 1.3, 25, (.2, .55, 1))
    elif k == 'cabinet': f.b(-x, x, -y, y, 0, h, DARK, .02); f.b(-x, x, -y, y, h, h + .03, WOOD); f.b(-x, x, -y - .01, -y, h - .1, h - .07, GOLD); wheel(f, 0, 0, h + .47, .4)
    elif k == 'bench':
        f.b(-x, x, -y, y, h - .06, h, WOOD); f.b(-x, x, -y + .05, y - .05, .12, .18, STEEL)
        for qx in (-1, 1): f.b(*sorted((qx * x, qx * (x - .08))), -y, y, 0, h - .06, STEEL)
        f.b(-.8, -.4, -.2, .15, h, h + .22, RED, .02); f.b(.1, .5, -.1, .2, h, h + .12, STEEL); f.c(.75, 0, h, h + .25, .08, DARK)
        for i in range(6): f.b(-.3 + .08 * i, -.27 + .08 * i, -.3, -.05, h, h + .02, CHROME)
    elif k in ('engine', 'hoist'):
        z = .55 if k == 'engine' else .9
        if k == 'engine':
            for qx in (-1, 1): f.b(*sorted((qx * .4, qx * .34)), -.5, .5, .05, .12, RED)
            f.b(-.06, .06, .3, .42, .1, .9, RED)
        else:
            for qx in (-1, 1): f.b(*sorted((qx * .4, qx * .32)), -.7, .6, .05, .13, RED)
            f.b(-.08, .08, .5, .62, .1, 1.7, RED); f.b(-.06, .06, -.3, .6, 1.7, 1.82, RED); f.c(0, -.25, 1.3, 1.7, .015, CHROME)
        yy = 0 if k == 'engine' else -.25
        f.b(-.3, .3, yy - .3, yy + .25, z, z + .32, STEEL, .03)
        for qx in (-1, 1):
            for i in range(4): f.c(qx * .22, yy - .22 + .14 * i, z + .3, z + .46, .045, RED if i % 2 else CHROME, (0, qx * .5, 0), 12)
        f.c(0, yy - .02, z + .42, z + .58, .18, CHROME)
    elif k == 'island':
        f.c(0, 0, .05, h - .05, x * .62, WOOD, n=64); f.c(0, 0, h - .05, h, x * .74, DARK, n=64); f.c(0, 0, h - .14, h - .1, x * .64, ACC, n=64); f.c(0, 0, h, h + .9, .5, GLS, n=32); f.c(0, 0, h + .9, h + .94, .55, GOLD, n=32)
        for i in range(18): a = i * math.tau / 18; f.c(.36 * math.cos(a), .36 * math.sin(a), h + .02, h + .3, .035, GOLD if i % 2 else GLS, n=10)
        for i in range(9): a = i * math.tau / 9; q = x * .9; f.c(q * math.cos(a), q * math.sin(a), .7, .8, .2, SEAT); f.c(q * math.cos(a), q * math.sin(a), 0, .7, .03, STEEL); f.c(q * math.cos(a), q * math.sin(a), 0, .03, .2, STEEL)
        f.c(0, 0, 3.4, 3.46, 1.2, GOLD, n=64); f.c(0, 0, 3.36, 3.4, 1.15, WARM, n=64); f.light(0, 0, 3.1, 160, S['light'], .6)
    elif k == 'chassis':
        for q in (-.45, .45): f.b(-x, x, q - .06, q + .06, .62, .78, RED)
        for i in range(6): f.b(-x + .3 + i * 1.1, -x + .4 + i * 1.1, -.45, .45, .64, .74, STEEL)
        for wx in (-2.2, 2.2):
            f.c(wx, 0, -.9, .9, .07, STEEL, (math.pi / 2, 0, 0))
            for wy in (-.95, .95): wheel(f, wx, wy, .5, .5, .34)
        for o in f.o[-14:]: pass
        f.b(-2.7, -1.7, -.3, .3, .78, 1.2, STEEL, .03); f.c(-2.2, 0, 1.2, 1.4, .2, CHROME)
        for i in range(8): f.c(-2.6 + .13 * i, -.25 if i % 2 else .25, 1.15, 1.35, .04, RED, n=10)
        f.b(-1.0, .6, -.75, .75, .8, .86, DARK); [f.b(-.5, 0, q - .25, q + .25, .86, 1.3, SEAT, .05) for q in (-.4, .4)]
        f.light(0, 0, 3.4, 120, S['light'])
    elif k == 'cart':
        f.b(-x, x, -y, y, .15, h - .1, RED, .02)
        for i in range(5): f.b(-x + .04, x - .04, -y - .01, -y, .2 + i * .14, .3 + i * .14, DARK)
        for i in range(6): f.b(-x + .1 + i * .12, -x + .16 + i * .12, -.1, .1, h - .1, h - .02, CHROME)
    elif k == 'tyrerack':
        for qx in (-1, 0, 1): f.b(qx * (x - .04) - .03, qx * (x - .04) + .03, -y, y, 0, h, RED)
        for lv in range(3):
            z = .1 + lv * h / 3; f.b(-x, x, -y, -y + .05, z, z + .05, STEEL); f.b(-x, x, y - .05, y, z, z + .05, STEEL)
            n = int(w / .34)
            for i in range(n): f.c(-x + .2 + i * (w - .4) / max(1, n - 1), 0, z + .47 - .13, z + .47 + .13, .42, RUB, (0, math.pi / 2, 0))
    elif k == 'tyres':
        for i in range(int(h / .3)): f.c(random.uniform(-.04, .04), random.uniform(-.04, .04), i * .3, i * .3 + .28, .44, RUB); f.c(0, 0, i * .3 + .05, i * .3 + .285, .24, DARK)
    elif k == 'pallet':
        for q in (-1, 0, 1): f.b(q * (x - .06) - .05, q * (x - .06) + .05, -y, y, 0, h - .05, WOOD)
        n = int(d / .16)
        for i in range(n): f.b(-x, x, -y + i * d / n + .01, -y + (i + 1) * d / n - .01, h - .05, h, WOOD)
        f.b(-.3, .12, -.2, .22, h, h + .03, CARD); f.c(-.09, .01, h + .03, h + .045, .17, mat('pizza', (.75, .4, .08), .7))
        for i in range(5): f.c(.2 + .09 * (i % 3), -.2 + .15 * i, h, h + .12, .033, random.choice((RED, CHROME, GREEN)), n=12)
    elif k == 'barrel': f.c(0, 0, 0, h, x, WOOD); [f.c(0, 0, z, z + .05, x + .01, STEEL) for z in (.1, .42, .75)]; f.c(.1, .0, h, h + .12, .033, RED, n=12)
    elif k == 'arcade':
        f.b(-x, x, -y + .25, y, 0, h, DARK, .02); f.b(-x, x, -y, -y + .3, 0, .9, DARK, .02); f.b(-x + .06, x - .06, -y + .23, -y + .25, 1.0, 1.5, random.choice((BLU, mat('sc2', (.9, .3, .05), .3, emit=3), mat('sc3', (.1, .8, .3), .3, emit=3)))); f.b(-x, x, -y + .15, -y + .26, 1.55, h, ACC); f.light(0, -y - .1, 1.3, 5, S['accent'])
        for i in range(4): f.c(-.2 + .13 * i, -y + .12, .9, .94, .025, random.choice((RED, GOLD, WHT)), n=10)
    elif k == 'jukebox': f.b(-x, x, -y, y, 0, h * .75, WOOD, .08); f.c(0, 0, h * .55 - y, h * .55 + y, x, mat('jb', (1, .45, .08), .3, emit=2.5), (math.pi / 2, 0, 0)); f.b(-x + .12, x - .12, -y - .02, -y, .25, .8, mat('jb2', (.7, .06, .5), .3, emit=2)); f.light(0, -y - .3, 1.1, 15, (1, .45, .1))
    elif k == 'vend': f.b(-x, x, -y, y, 0, h, RED, .03); f.b(-x + .08, x - .28, -y - .01, -y, .5, h - .2, mat('vd', (.8, .9, 1), .3, emit=1.6)); f.light(0, -y - .4, 1.2, 12, (.8, .9, 1))
    elif k == 'board':
        f.b(-x, x, -y, y, .85, .85 + 1.2, WHT)
        for i in range(8): f.b(-x + .1 + (i % 4) * .52, -x + .52 + (i % 4) * .52, -y - .01, -y, 1.0 + (i // 4) * .5, 1.4 + (i // 4) * .5, random.choice((PAPER, BLU if False else PAPER, CARD)))
    elif k == 'lockers':
        for i in range(int(w / .4)): a = -x + i * .4; f.b(a + .01, a + .39, -y, y, .05, h, RED if i % 2 else STEEL, .01); f.b(a + .1, a + .3, -y - .006, -y, h - .3, h - .2, DARK)
    elif k == 'stage': f.b(-x, x, -y, y, 0, h, DARK); f.b(-x, x, -y - .02, -y, .1, .16, ACC); f.b(-x, x, -y - .02, -y, .42, .48, ACC)
    elif k == 'screen':
        f.b(-x, x, -y, y, .9, .9 + h, DARK); n = 24
        for i in range(n):
            hh = .25 + (math.sin(i * .9) * .5 + .5) * 1.6 + random.random() * .5; f.b(-x + .15 + i * (w - .3) / n, -x + .05 + (i + 1) * (w - .3) / n, -y - .02, -y, 1.1, 1.1 + hh, mat(f'eq{i % 3}', ((.55, .04, 1), (.1, .25, 1), (1, .05, .45))[i % 3], .3, emit=4))
        f.text('BLOCK BOYZ', 0, -y - .04, 3.9, .75, mat('scr', (1, 1, 1), .3, emit=5)); f.light(0, -1.5, 2.6, 180, S['accent'], .8)
    elif k == 'dj':
        f.b(-x, x, -y + .2, y, .6, .6 + h, DARK); f.b(-x, x, -y + .18, -y + .2, .7, .5 + h, ACC)
        for q in (-.75, .75): f.c(q, 0, .6 + h, .63 + h, .22, STEEL); f.c(q, 0, .63 + h, .64 + h, .17, RUB)
        f.b(-.3, .3, -.2, .25, .6 + h, .66 + h, STEEL)
    elif k == 'ledfloor':
        nx, ny = 12, 8
        for i in range(nx):
            for j in range(ny): f.b(-x + i * w / nx + .02, -x + (i + 1) * w / nx - .02, -y + j * d / ny + .02, -y + (j + 1) * d / ny - .02, .012, .035, mat(f'lf{(i * 5 + j * 3) % 5}', ((.5, .04, 1), (.06, .15, 1), (.02, .02, .04), (1, .04, .4), (.12, .02, .3))[(i * 5 + j * 3) % 5], .2, emit=1.6))
        f.light(0, 0, .7, 60, S['accent'], 1.5)
    elif k == 'speaker':
        f.b(-x, x, -y, y, 0, h, DARK, .02); n = max(1, round(h / .6))
        for i in range(n): f.c(0, -y - .01, (i + .5) * h / n - .02, (i + .5) * h / n + .02, min(x, h / n / 2) * .8, RUB, (math.pi / 2, 0, 0)); f.c(0, -y - .03, (i + .5) * h / n - .02, (i + .5) * h / n + .02, min(x, h / n / 2) * .35, STEEL, (math.pi / 2, 0, 0))
    elif k == 'neon': f.b(-x, x, -y, y, 1.75, 1.75 + h, DARK); f.text('BLOCK BOYZ', 0, -y - .03, 1.75 + h / 2, w * .125, ACC, .015); f.light(0, -.6, 2.1, 25, S['accent'])
    elif k == 'tv': f.b(-x, x, -y, y, 1.5, 1.5 + h, DARK); f.b(-x + .04, x - .04, -y - .005, -y, 1.54, 1.46 + h, mat('tvs', (.25, .4, .6), .2, emit=1.4)); f.light(0, -.5, 2.0, 8, (.5, .7, 1))
    elif k == 'hightable': f.c(0, 0, 0, .04, .28, STEEL); f.c(0, 0, .04, h - .04, .04, STEEL); f.c(0, 0, h - .04, h, x, DARK); f.c(0, 0, h - .06, h - .045, x + .01, ACC); f.c(.1, .08, h, h + .2, .03, GLS); f.c(-.1, -.02, h, h + .24, .035, GOLD)
    elif k == 'photowall': f.b(-x, x, y - .08, y, 0, h + .4, DARK); f.text('BLOCK BOYZ', 0, y - .12, 1.7, w * .13, ACC, .04); f.b(-x + .1, x - .1, y - .11, y - .08, .25, .3, ACC); f.b(-x + .1, x - .1, y - .11, y - .08, h + .1, h + .15, ACC); f.light(0, -.7, 1.6, 40, S['accent'])
    elif k == 'micbooth': f.b(-x, x, y - .06, y, 0, h, SEAT); f.b(-x, -x + .06, -y, y, 0, h, SEAT); f.b(x - .06, x, -y, y, 0, h, SEAT); f.b(-x + .06, x - .06, -y, -y + .02, 0, h, GLS); f.c(0, 0, 0, 1.5, .02, STEEL); f.c(0, 0, 1.5, 1.65, .05, DARK); f.light(0, 0, 1.9, 8, S['accent'])
    elif k == 'stall': f.b(-x, -x + .04, -y, y, .15, h, DARK); f.b(x - .04, x, -y, y, .15, h, DARK); f.b(-.2, .2, y - .6, y - .1, 0, .42, WHT, .08); f.b(-.22, .22, y - .2, y - .02, .4, .8, WHT, .03)
    elif k == 'urinal': f.b(-x, x, -y, y, .4, h, WHT, .08)
    elif k == 'sinks':
        f.b(-x, x, -y, y, .78, h, DARK)
        for i in range(3): f.c(-x + .45 + i * (w - .9) / 2, -.05, h, h + .06, .2, WHT)
        f.b(-x, x, y - .02, y, 1.1, 2.0, mat('mir', (.8, .85, .9), .02, 1.0)); f.b(-x, x, y - .04, y - .02, 2.0, 2.04, WARM); f.light(0, -.3, 1.9, 20, S['light'])
    elif k == 'vanity': f.b(-x, x, -y, y, .7, .78, WOOD); f.b(-x, x, y - .02, y, .95, h, mat('mir', (.8, .85, .9), .02, 1.0)); f.light(0, -.3, 1.5, 12, S['light'])
    else: raise SystemExit('no model for ' + k)
    return f


ZF = {r: (FF if r in P.ROOMS[1] or r == 'mezz' else 0.0) + .01 for r in list(P.ROOMS[0]) + list(P.ROOMS[1]) + ['hall', 'mezz']}
for room, k, x, y, w, d, h, hd in CON['items']: build(k, w, d, h).put(x, y, ZF[room], hd)
# ---------------- what every concept keeps: stools, the DJ on the mezzanine, the lifts, trucks
for i in range(13): f = build('stool', .42, .42, .78); f.put(20.6, 17.1 + .8 * i, .01, 270)
if K != 'A': pass
f = build('dj', 3.0, 1.0, 1.1); f.put(20.4, 18.5, FF - .59, 270)
for b0, b1 in C.BAYS[:-1]:
    for xb in ((b0 + b1) / 2 - 1.75, (b0 + b1) / 2 + 1.6): box('lift', xb, xb + .15, 24.6, 24.95, 0, 3.8, RED if K == 'B' else STEEL)
def truck(x, y, hd, z, k_, squat=True):
    """a lifted crew cab dually stand-in with glass, lights, arches (front = -x)."""
    col = mat(f'paint{k_}', PAINT[k_ % len(PAINT)], .12, .5); f = F(); L = 1.05
    f.b(-3.3, 3.5, -1.0, 1.0, L - .12, L + .1, DARK); f.b(-3.4, -1.45, -1.15, 1.15, L, L + .78, col, .12); f.b(-1.5, 1.0, -1.15, 1.15, L, L + .85, col, .06)
    vs = [(-1.5, -1.08, L + .8), (1.0, -1.08, L + .8), (1.0, 1.08, L + .8), (-1.5, 1.08, L + .8), (-.75, -.92, L + 1.5), (.9, -.92, L + 1.5), (.9, .92, L + 1.5), (-.75, .92, L + 1.5)]
    f.o.append(obj('gh', vs, [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat('tg', (.02, .025, .03), .04, .3))); f.b(-.78, .93, -.95, .95, L + 1.48, L + 1.55, col, .03)
    for a in (-.02, .92): f.b(a - .05, a + .05, -1.03, 1.03, L + .8, L + 1.5, col)
    for q in (-1, 1): f.b(1.05, 3.6, *sorted((q * 1.2, q * 1.08)), L, L + .82, col, .04); f.b(-3.43, -3.36, *sorted((q * 1.05, q * .62)), L + .38, L + .66, WHT); f.b(3.58, 3.63, *sorted((q * 1.15, q * .98)), L + .35, L + .75, RED)
    f.b(1.05, 3.6, -1.1, 1.1, L, L + .25, DARK); f.b(3.52, 3.6, -1.15, 1.15, L, L + .82, col, .02); f.b(-3.44, -3.38, -.58, .58, L + .2, L + .7, CHROME); f.b(-3.6, -3.35, -1.18, 1.18, L - .15, L + .12, CHROME, .04); f.b(3.55, 3.75, -1.15, 1.15, L - .12, L + .1, CHROME, .03)
    for q in (-1, 1):
        f.b(-1.6, 1.0, *sorted((q * 1.3, q * 1.12)), L - .12, L - .04, CHROME)
        for wx, wy in ((-2.45, 1.0), (2.3, 1.0), (2.3, 1.32)): wheel(f, wx, 0, 0, .56, .3); [setattr(o, 'location', (wx, q * wy + (o.location.z) * .0, .56)) for o in f.o[-3:]]
        f.b(1.6, 3.0, *sorted((q * 1.5, q * 1.15)), L + .12, L + .22, col, .04)
    for o in f.o: pass
    n0 = f.o; R_ = Matrix.Rotation(-math.radians(3 if squat else 0), 4, 'Y'); bpy.context.view_layer.update()
    for o in n0:
        if 'Cyl' not in o.data.name and o.name.startswith(('f', 'gh')) and not o.name.startswith('cyl') and o.type == 'MESH' and o.dimensions.z > 0 and len(o.data.vertices) < 24: o.matrix_world = Matrix.Translation((2.3, 0, L)) @ R_ @ Matrix.Translation((-2.3, 0, -L)) @ o.matrix_world
    f.put(x, y, z, hd)
for i, (b0, b1) in enumerate(C.BAYS[:-1]): truck((b0 + b1) / 2, 23.5, 90, 1.7 if i % 2 == 0 else 0, i + 3, squat=False)
for i, (x, y, hd) in enumerate(C.DISPLAY): truck(x, y, hd, .16 if i == 0 else .01, i)


# ---------------- each concept's big moves in the hall
def ring(x, y, z, r, m, w=.06):
    bpy.ops.mesh.primitive_torus_add(location=(x, y, z), major_radius=r, minor_radius=w, major_segments=96, minor_segments=10); bpy.context.object.data.materials.append(m)
def pt(x, y, z, e, rgb, r=.3):
    l = bpy.data.lights.new('l', 'POINT'); l.energy = e; l.color = rgb; l.shadow_soft_size = r; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = (x, y, z)
tx, ty, tr, _ = C.TURNTABLE; xw = P.ZONE_X + .30
def slats(x0, x1, y0, y1, z0, z1, along, pitch=.16, t=.07, m=WOOD):
    n = int(((x1 - x0) if along == 'x' else (y1 - y0)) / pitch)
    for i in range(n):
        if along == 'x': box('s', x0 + i * pitch, x0 + i * pitch + t, y0, y1, z0, z1, m)
        else: box('s', x0, x1, y0 + i * pitch, y0 + i * pitch + t, z0, z1, m)
if K == 'A':
    for r, z in ((3.4, 6.6), (2.5, 6.1), (1.6, 5.6)): ring(tx, ty, z, r, WARM); pt(tx, ty, z - .2, 260, S['light'], .8)
    slats(xw + .02, xw + .08, 4.2, 11.8, .05, 3.3, 'y'); slats(xw + .02, xw + .07, 4.2, 28.0, 4.4, 8.0, 'y')
    slats(52.4, 60.2, 3.6, 10.8, 4.6, 4.72, 'x', .22);
    for x0 in (52.4, 60.2): box('e', x0, x0 + .05, 3.6, 10.8, 4.55, 4.75, GOLD)
    for x, y in ((54, 5.5), (58.4, 5.5), (54, 9), (58.4, 9)): pt(x, y, 4.3, 60, S['light'])
    slats(53.2, 59.8, 18.6, 25.0, 4.6, 4.72, 'x', .22); pt(56.5, 24, 4.2, 90, S['light'])
    for y in (10.9, 15.3): box('gl', 22.5, 51, y, y + .06, .011, .014, ACC)
    for i in range(16): a = i * math.tau / 16; cyl('rp', tx + math.cos(a) * 5.5, ty + math.sin(a) * 5.5, 0, 1.0, .03, GOLD) if abs(math.sin(a)) < .95 else None
    ring(tx, ty, .85, 5.5, RED, .025)
if K == 'B':
    f = F(); f.text('BLOCK BOYZ', 0, 0, 0, 1.5, ACC, .05); f.put(xw + .12, 23.2, 6.4, 90); pt(xw + 1.4, 23.2, 6.2, 220, S['accent'], .6)
    for x in (27.6, 33.2, 38.8, 44.4):
        box('ban', x - .7, x + .7, 15.6, 15.63, 4.6, 7.2, random.choice((DARK, RED))); f = F(); f.text('BLOCK\nBOYZ', 0, 0, 0, .34, WHT, .005); f.put(x, 15.58, 5.9, 0)
    for x in (54, 57, 60):
        for y in (6, 21): cyl('lamp', x, y, 4.0, 4.3, .3, DARK); cyl('lampg', x, y, 3.97, 4.0, .26, WARM); cyl('rod', x, y, 4.3, 8.5, .015, DARK); pt(x, y, 3.8, 70, S['light'])
    for b0, b1 in C.BAYS[:-1]:
        for q in (-1.2, 1.2): box('tube', (b0 + b1) / 2 + q - .05, (b0 + b1) / 2 + q + .05, 18.5, 22.0, 5.6, 5.66, WARM)
        pt((b0 + b1) / 2, 20, 5.4, 160, (1, .95, .88), .8)
    for y in (6.0, 20.0):                                            # brick courses on the zone wall
        pass
    for k_ in range(26): box('course', xw + .004, xw + .012, 3.5, 28.0, .25 + k_ * .3, .262 + k_ * .3, mat('mortar', (.35, .30, .27), .9))
if K == 'C':
    for x0, y0, x1, y1 in ((30, 4, 62, 4), (30, 15, 62, 15), (30, 4, 30, 15), (46, 4, 46, 15), (62, 4, 62, 15)):
        for dz in (0, .35):
            a, b = Vector((x0, y0, 6.4 + dz)), Vector((x1, y1, 6.4 + dz)); m = (a + b) / 2; L = (b - a).length
            bpy.ops.mesh.primitive_cylinder_add(radius=.03, depth=L, location=m); o = bpy.context.object; o.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(STEEL)
        n = int(math.hypot(x1 - x0, y1 - y0) / 4) + 1
        for i in range(n):
            x, y = x0 + (x1 - x0) * i / max(1, n - 1), y0 + (y1 - y0) * i / max(1, n - 1); col = ((.55, .04, 1), (.1, .25, 1), (1, .05, .45))[i % 3]
            cyl('head', x, y, 6.0, 6.35, .14, DARK); l = bpy.data.lights.new('sp', 'SPOT'); l.energy = 1500; l.color = col; l.spot_size = .45; l.spot_blend = .4; o = bpy.data.objects.new('sp', l); sc.collection.objects.link(o); o.location = (x, y, 5.95); o.rotation_euler = (random.uniform(-.5, .5), random.uniform(-.5, .5), 0)
    for z in (3.35, 4.3): box('strip', xw + .01, xw + .04, 4.2, 28.0, z, z + .05, ACC)
    for y in (10.9, 15.3): box('gl', 22.5, 51, y, y + .06, .011, .014, ACC)
    pt(22.5, 10, 4.6, 120, S['accent'], .6)
# the lit signs the club has today (the monogram over the mezzanine, the cash script over the back bar)
logo('mono', 'bb_monogram.png', (xw + .10, 16.0, 6.65), 2.4, 0, 1.2)
logo('cash', 'cash_script.png', (17.36 + .06, 22.1, 2.95), 1.8, 0, 1.4)
# ---------------- light
NIGHT = True
def pendants(e):
    for L_ in B['fixtures'] if isinstance(B['fixtures'], list) else []: pass
    for x in range(24, 64, 6):
        for y in range(2, 30, 6):
            if P.inside(P.RUN['back'] + P.RUN['front'] + P.RUN['east'][1:-1], (x, y)): pt(x, y, 6.2, e, S['light'], .6)
pendants({'A': 110, 'B': 190, 'C': 30}[K])
for x, y in ((19.5, 18), (19.5, 21.6), (19.5, 25.2), (19.5, 8)): pt(x, y, 2.7, 60, S['light'])
for nm, r in list(P.ROOMS[0].items()) + list(P.ROOMS[1].items()):
    zc = (FF if nm in P.ROOMS[0] else P.RF) - .6
    for x in (max(r[0], 0) + (r[1] - max(r[0], 0)) * t for t in (.3, .75)):
        for y in (max(r[2], -1) + (min(r[3], 28) - max(r[2], -1)) * t for t in (.3, .7)): pt(x, y, zc, 45 if K != 'C' else 28, S['light'] if K != 'C' else (.75, .55, 1), .2)
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
box('gnd', -70, 130, -90, 80, -.5, -.45, ASPH)
sc.render.engine = 'CYCLES'; cp = bpy.context.preferences.addons['cycles'].preferences
for typ in ('OPTIX', 'CUDA', 'HIP'):
    try:
        cp.compute_device_type = typ; cp.get_devices(); dv = [d for d in cp.devices if d.type == typ]
        if dv:
            for d_ in cp.devices: d_.use = d_.type == typ
            sc.cycles.device = 'GPU'; print('GPU', typ, flush=True); break
    except Exception: pass
sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 16; sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.view_settings.view_transform = 'AgX'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .05
VIEWS = {'hall': ((21.4, 11.6, FF + 1.9), (44, 11.5, .2), 18, 'n'), 'east': ((50.2, 8.4, 2.0), (58.2, 16.0, 1.1), 15, 'd' if K != 'C' else 'n'), 'bays': ((47.5, 12.8, 1.75), (24, 22, 2.2), 17, 'd' if K == 'B' else 'n'), 'pool': ((15.6, -.2, 1.7), (6, 6.6, 1.1), 15, 'n'), 'pres': ((9.4, 19.2, FF + 1.7), (14.4, 25, FF + 1.0), 15, 'n'), 'meet': ((15.6, .2, FF + 1.75), (5, 5.8, FF + .9), 15, 'd')}
out = T / 'out'; out.mkdir(exist_ok=True)
for name in A[1:] or list(VIEWS):
    pos, tgt, lens, tod = VIEWS[name]; bg.inputs['Color'].default_value = (.012, .02, .05, 1) if tod == 'n' else (.55, .70, .95, 1); bg.inputs['Strength'].default_value = 1.0 if tod == 'n' else 1.6
    sc.view_settings.exposure = {'A': .6, 'B': .0, 'C': .7}[K]
    cam.data.lens = lens; cam.location = pos; cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(out / f'{K}_{name}.png'); bpy.ops.render.render(write_still=True)
print('LIFE_RENDER_PASS', K, flush=True)
