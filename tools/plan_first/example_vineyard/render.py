"""Concept aerials. blender -b --python render.py -- A [dusk]  -> out/A_day.png / A_dusk.png"""
import bpy, math, random, sys
from mathutils import Vector
from pathlib import Path
T = Path(__file__).resolve().parent
sys.path.insert(0, str(T))
import data
args = sys.argv[sys.argv.index('--') + 1:]
K, DUSK, FRONT = args[0], 'dusk' in args, 'front' in args
c = next(x for x in data.ALL if x['key'] == K)
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
W, D = c['lot']
LOW = c.get('low')


def gz(x, y): return LOW[4] if LOW and y > LOW[2] else 0.0


def mat(name, col, rough=.6, metal=0, emit=0, noise=0, scale=2.0, bump=0, brick=None, emcol=None, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*(emcol or col), 1); b.inputs['Emission Strength'].default_value = emit
    if noise or bump or brick:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        if brick:
            n = nt.nodes.new('ShaderNodeTexBrick'); bw, bh, mort, c2 = brick
            n.inputs['Color1'].default_value = (*col, 1); n.inputs['Color2'].default_value = (*c2, 1)
            n.inputs['Mortar'].default_value = (*[v * .45 for v in col], 1); n.inputs['Scale'].default_value = 1.0
            n.inputs['Brick Width'].default_value = bw; n.inputs['Row Height'].default_value = bh; n.inputs['Mortar Size'].default_value = mort
            nt.links.new(tc.outputs['UV'], n.inputs['Vector'])
            nt.links.new(n.outputs['Color'], b.inputs['Base Color'])
        else:
            n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 8
            nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
            if noise:
                r = nt.nodes.new('ShaderNodeValToRGB')
                r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .7
                r.color_ramp.elements[0].color = (*[v * (1 - noise) for v in col], 1); r.color_ramp.elements[1].color = (*[min(1, v * (1 + noise)) for v in col], 1)
                nt.links.new(n.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
            if bump:
                bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
                nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


M = dict(
    white=mat('white', (.82, .80, .76), .8, noise=.05, scale=1.2), slate=mat('slate', (.11, .115, .125), .7, brick=(.5, .32, .02, (.17, .175, .185))),
    black=mat('black', (.02, .02, .022), .45), timber=mat('timber', (.28, .13, .06), .55, brick=(4, .14, .008, (.36, .18, .08))),
    stone=mat('stone', (.34, .33, .31), .75, brick=(1.2, .8, .02, (.44, .42, .39))), concrete=mat('concrete', (.42, .39, .35), .85, noise=.15, scale=.8),
    skirt=mat('skirt', (.46, .40, .33), .9, noise=.18, scale=1.5, bump=.2), tarmac=mat('tarmac', (.10, .10, .10), .85, noise=.2, scale=3),
    grass=mat('grass', (.07, .15, .03), .95, noise=.5, scale=1.4, bump=.4), dirt=mat('dirt', (.30, .24, .13), .95, noise=.4, scale=.15, bump=.3),
    leaf=mat('leaf', (.05, .12, .03), .8, noise=.55, scale=5, bump=.8), trunk=mat('trunk', (.12, .07, .04), .9),
    brass=mat('brass', (.75, .50, .14), .3, 1.0), glass=mat('glass', (.03, .04, .05), .04, emit=.8 if DUSK else .02, emcol=(1, .62, .28)),
    water=mat('water', (.02, .30, .38), .03, emit=.45 if DUSK else .12, emcol=(.05, .55, .75), bump=.12, scale=3), cushion=mat('cushion', (.75, .72, .66), .9),
    red=mat('red', (.35, .02, .02), .25), car2=mat('car2', (.02, .03, .05), .2), car3=mat('car3', (.65, .65, .66), .2), blue=mat('blue', (.04, .12, .30), .7),
    yellow=mat('yellow', (.85, .55, .04), .6), fire=mat('fire', (1, .4, .05), .5, emit=18 if DUSK else 4, emcol=(1, .35, .05)),
    lamp=mat('lamp', (1, .8, .5), .5, emit=30 if DUSK else 1), tile=mat('tile', (.55, .52, .47), .6, brick=(.9, .9, .02, (.62, .58, .52))),
    flower=mat('flower', (.40, .08, .30), .8, noise=.6, scale=9))


def mesh(name, verts, faces, m, uvscale=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.materials.append(M[m]); me.update()
    uv = me.uv_layers.new()
    for p in me.polygons:
        n = p.normal
        ax = Vector((0, 0, 1)).cross(n)
        ax = ax.normalized() if ax.length > .05 else Vector((1, 0, 0))
        up = n.cross(ax)
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (v.dot(ax), v.dot(up))
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o


def box(x0, x1, y0, y1, z0, z1, m, name='b', bev=0):
    v = [(x, y, z) for z in (z0, z1) for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    o = mesh(name, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)
    if bev:
        bm = o.modifiers.new('b', 'BEVEL'); bm.width = bev; bm.segments = 3
    return o


def cyl(x, y, z0, z1, r, m, r2=None, n=24):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0, location=(x, y, (z0 + z1) / 2))
    o = bpy.context.object; o.data.materials.append(M[m]); return o


def blob(x, y, z, r, m, sz=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=r, location=(x, y, z))
    o = bpy.context.object; o.scale = (1, 1, sz); o.data.materials.append(M[m])
    tx = bpy.data.textures.new('n', 'CLOUDS'); tx.noise_scale = max(.25, r * .3)
    d = o.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = r * .65; d.texture_coords = 'GLOBAL'
    return o


def gable(b):
    _, x0, x1, y0, y1, z0, e, rf = b
    r = e + rf[1]
    if rf[0] == 'gx':
        ym = (y0 + y1) / 2
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, e), (x1, y0, e), (x1, y1, e), (x0, y1, e), (x0, ym, r), (x1, ym, r)]
        mesh('w', v, [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7)], 'white')
        o, k = .35, rf[1] / (ym - y0)
        for s in (-1, 1):
            a = y0 - .45 if s < 0 else y1 + .45
            za = e - .45 * k
            p = [(x0 - o, a, za), (x1 + o, a, za), (x1 + o, ym, r), (x0 - o, ym, r)]
            slab(p, s)
    else:
        xm = (x0 + x1) / 2
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, e), (x1, y0, e), (x1, y1, e), (x0, y1, e), (xm, y0, r), (xm, y1, r)]
        mesh('w', v, [(0, 1, 5, 8, 4), (2, 3, 7, 9, 6), (1, 2, 6, 5), (3, 0, 4, 7)], 'white')
        o, k = .35, rf[1] / (xm - x0)
        for s in (-1, 1):
            a = x0 - .45 if s < 0 else x1 + .45
            za = e - .45 * k
            p = [(a, y0 - o, za), (a, y1 + o, za), (xm, y1 + o, r), (xm, y0 - o, r)]
            slab(p, -s)


def slab(p, s):
    v = p + [(x, y, z + .22) for x, y, z in p]
    f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh('roof', v, f, 'slate'); o.data.update()


def wframe(face, at, s0, s1, z0, z1, mull=1.3):
    """a window on a wall plane: face N/S -> y = at, E/W -> x = at"""
    sg = 1 if face in 'NE' else -1
    def put(a0, a1, b0, b1, d0, d1, m):
        lo, hi = sorted((at + sg * d0, at + sg * d1))
        if face in 'NS': box(a0, a1, lo, hi, b0, b1, m)
        else: box(lo, hi, a0, a1, b0, b1, m)
    put(s0, s1, z0, z1, -.05, .03, 'glass')
    for a in (s0, s1 - .1): put(a, a + .1, z0, z1, 0, .1, 'black')
    for z in (z0, z1 - .1): put(s0, s1, z, z + .1, 0, .1, 'black')
    n = max(1, round((s1 - s0) / mull))
    for i in range(1, n):
        x = s0 + (s1 - s0) * i / n; put(x - .03, x + .03, z0, z1, 0, .08, 'black')


def gglass(b, side):
    """full glazing in a gable end, following the roof"""
    _, x0, x1, y0, y1, z0, e, rf = b
    gy = rf[0] == 'gy'
    a0, a1 = (x0, x1) if gy else (y0, y1)
    at = {'N': y1, 'S': y0, 'E': x1, 'W': x0}[side]; sg = 1 if side in 'NE' else -1
    m = (a0 + a1) / 2; ins = 1.3; k = rf[1] / (m - a0)
    def P(a, z, d): return (a, at + sg * d, z) if gy else (at + sg * d, a, z)
    topz = e + rf[1] - 1.5
    zs = e + k * ins - 1.5
    pts = [(a0 + ins, z0 + .1), (a1 - ins, z0 + .1), (a1 - ins, zs), (m, topz), (a0 + ins, zs)]
    mesh('gg', [P(a, z, .05) for a, z in pts], [(0, 1, 2, 3, 4)], 'glass')
    n = max(4, round((a1 - a0 - 2 * ins) / 1.5)); n += n % 2
    for i in range(n + 1):
        a = a0 + ins + (a1 - a0 - 2 * ins) * i / n
        zt = topz - k * abs(a - m)
        p0, p1 = P(a - .06, z0, 0), P(a + .06, zt, .16)
        box(min(p0[0], p1[0]), max(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[1], p1[1]), z0, zt, 'black')
    p0, p1 = P(a0 + ins, 0, 0), P(a1 - ins, 0, .16)
    for z in (z0 + 3.2, ):
        box(min(p0[0], p1[0]), max(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[1], p1[1]), z, z + .3, 'timber')


# ---------------------------------------------------------------- ground and walls
ys = LOW[2] if LOW else D
box(0, W, 0, ys, -7, 0, 'grass')
if LOW:
    box(0, W, ys, D, -11, LOW[4], 'grass')
    for x0, x1 in ((0, 5), (46, W)): box(x0, x1, ys - .4, ys + .05, LOW[4], .9, 'white')
# the hill: a big grid falling away
N = 120; R = 260
v, f = [], []
for j in range(N + 1):
    for i in range(N + 1):
        x, y = W / 2 + (i / N - .5) * 2 * R, D / 2 + (j / N - .5) * 2 * R
        dx = max(0, -x, x - W); dy = max(0, -y, y - D); d = math.hypot(dx, dy)
        slope = -.10 * (y - D * .3) if LOW else -.03 * (y - D / 2)
        z = -1.6 + slope * (1 if y > 0 else .3) * .6 + 1.6 * math.sin(x * .04 + 1) * math.sin(y * .05) * min(1, d / 25) - .04 * max(0, y - D)
        if y < -40: z += (-y - 40) * .25 + 4 * math.sin(x * .03)
        z = min(z, -.3) if d < 8 else z
        if y < 0: z = -.15 + (1.2 * math.sin(x * .05) * math.sin(y * .06) + max(0, -y - 60) * .05) * min(1, max(0, abs(x - sum(c['gate']) / 2) - 8) / 25)
        elif y < 12: z = -.15 + (z + .15) * y / 12
        if d < 1: z = min(z, -1.2 + (LOW[4] if LOW and y > ys - 8 else 0))
        v.append((x, y, z))
f = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)]
h = mesh('hill', v, f, 'dirt')
for p in h.data.polygons: p.use_smooth = True
for _ in range(150):
    x, y = random.uniform(-120, W + 120), random.uniform(-130, D + 60)
    if -5 < x < W + 5 and -12 < y < D + 6: continue
    if c['gate'][0] - 8 < x < c['gate'][1] + 8 and y < 0: continue
    best = min(v, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
    blob(x, y, best[2] + 1, random.uniform(.8, 2.8), 'leaf', random.uniform(.6, 1.3))
box(c['gate'][0] - 1, c['gate'][1] + 1, -140, 0, -1, .02, 'tarmac')
H = 3.0
def wall(x0, x1, y0, y1, screens=False):
    horiz = x1 - x0 > y1 - y0
    z = gz((x0 + x1) / 2, (y0 + y1) / 2)
    box(x0 - .12, x1 + .12, y0 - .12, y1 + .12, z - 7, z + .25, 'skirt')
    L0, L1 = (x0, x1) if horiz else (y0, y1)
    n = max(1, round((L1 - L0) / 5));
    for i in range(n):
        a, b = L0 + (L1 - L0) * i / n, L0 + (L1 - L0) * (i + 1) / n
        def seg(p, q, z0, z1, m, th=0):
            if horiz: box(p, q, y0 + th, y1 - th, z0, z1, m)
            else: box(x0 + th, x1 - th, p, q, z0, z1, m)
        if screens and i % 3 == 1:
            seg(a, a + .5, z + .25, z + H, 'white'); seg(b - .5, b, z + .25, z + H, 'white')
            seg(a + .5, b - .5, z + .25, z + .6, 'white'); seg(a + .5, b - .5, z + H - .15, z + H, 'brass', .1)
            s = a + .6
            while s < b - .55: seg(s, s + .07, z + .6, z + H - .15, 'brass', .14); s += .22
        else:
            seg(a, b, z + .25, z + H, 'white')
            seg(a, b, z + H, z + H + .12, 'black', -.06)
g0, g1 = c['gate']
wall(0, g0, 0, .5, True); wall(g1, W, 0, .5, True)
wall(0, W, D - .5, D, True)
for x in (0, W - .5):
    wall(x, x + .5, .5, ys, True)
    if LOW: wall(x, x + .5, ys, D - .5, True)
for x in (g0 - .7, g1 - .1): box(x, x + .8, -.2, .7, -2, 4.0, 'stone');
for x in (g0 - .3, g1 + .3): box(x - .25, x + .25, .0, .5, 4.0, 4.4, 'lamp')
s = g0 + .2
while s < g1 - .2: box(s, s + .06, .2, .28, .1, 2.9, 'brass'); s += .25
box(g0, g1, .18, .30, .1, .25, 'black'); box(g0, g1, .18, .30, 2.75, 2.9, 'black')
for r in c['court']: box(*r, .0 if not LOW else 0, .05, 'tarmac')
for r in c['paving']:
    z = gz((r[0] + r[1]) / 2, (r[2] + r[3]) / 2 + .1); box(*r, z, z + .07, 'stone')
# ---------------------------------------------------------------- buildings
for b in c['blocks']:
    nm, x0, x1, y0, y1, z0, e, rf = b
    if rf[0] == 'flat':
        mt = 'white' if nm != 'link' or K == 'B' else 'white'
        box(x0, x1, y0, y1, z0, e - .02 if nm != 'lower' else e, mt)
        if nm == 'lower':
            box(x0 - .2, x1 + .2, 38, y1 + .4, -.25, .03, 'stone')
            for a in (x0, x1): box(a - .04, a + .04, 38, y1 + .3, .03, 1.1, 'glass')
            box(x0, x1, y1 + .25, y1 + .31, .03, 1.1, 'glass'); box(x0, x1, y1 + .23, y1 + .33, 1.1, 1.16, 'black')
            wframe('N', y1, x0 + 1, x0 + 11, -3.5, -.5); wframe('N', y1, x0 + 13, x0 + 26, -3.5, -.5); wframe('N', y1, x0 + 28, x1 - 1, -3.5, -.5)
        else:
            box(x0 - .6, x1 + .6, y0 - .6, y1 + .6, e - .02, e + .22, 'black')
            box(x0 - .4, x1 + .4, y0 - .4, y1 + .4, e + .1, e + .25, 'concrete')
            hh = e - z0
            if nm == 'link' and K == 'C':
                wframe('N', y1, x0 + .2, x1 - .2, .1, e - .3); wframe('S', y0, x0 + .2, x1 - .2, .1, e - .3)
            elif nm == 'garage':
                wframe('E', x1, 6, 9.5, .05, 3.0, .8); wframe('E', x1, 10.5, 14, .05, 3.0, .8)
            else:
                for fc, at, s0, s1 in (('N', y1, x0, x1), ('S', y0, x0, x1), ('W', x0, y0, y1), ('E', x1, y0, y1)):
                    if s1 - s0 > 3: wframe(fc, at, s0 + .8, s1 - .8, z0 + .5, z0 + hh - .6)
        continue
    gable(b)
    two = e > 6
    ends = ('N', 'S') if rf[0] == 'gy' else ('E', 'W')
    big = {'west': 'N', 'house1': 'N', 'house2': 'N', 'barn': 'W' if K == 'B' else 'W', 'entry': 'S', 'gable': 'N', 'shop': None, 'garage': None, 'main': None}.get(nm)
    for fc, at, s0, s1 in (('N', y1, x0, x1), ('S', y0, x0, x1), ('W', x0, y0, y1), ('E', x1, y0, y1)):
        if fc == big: gglass(b, fc); continue
        if K == 'B' and nm == 'barn' and fc == 'E': gglass(b, fc); continue
        if K == 'C' and nm == 'barn' and fc == 'N': wframe(fc, at, s0 + 2, s1 - 2, 1.6, 3.6); continue
        if nm == 'garage' and fc == 'S':
            for i in range(3): wframe(fc, at, s0 + .8 + i * 3.7, s0 + 3.9 + i * 3.7, .05, 3.0, .8)
            continue
        if nm == 'shop' and fc == 'N':
            for i in range(5): wframe(fc, at, s0 + 1.2 + i * 4.5, s0 + 4.9 + i * 4.5, .05, 3.6, .9)
            continue
        if nm == 'barn' and K == 'C' and fc == 'S': wframe(fc, at, s0 + 1, s1 - 1, .05, 3.0, 1.4); continue
        if fc in ends:
            L = s1 - s0
            wframe(fc, at, s0 + L * .25, s1 - L * .25, .9 if two else 1, 2.9)
            if two: wframe(fc, at, s0 + L * .3, s1 - L * .3, 4.4, 6.4)
            continue
        garden = (fc == 'N' and nm in ('main', 'barn')) or (nm == 'house1' and fc == 'E') or (nm == 'house2' and fc == 'E') or (nm == 'west' and fc == 'E')
        L = s1 - s0; n = max(1, round(L / 5.2))
        for i in range(n):
            a, bb = s0 + L * i / n + .7, s0 + L * (i + 1) / n - .7
            wframe(fc, at, a, bb, .05 if garden else .9, 2.9)
            if two: wframe(fc, at, a + .5, bb - .5, 4.3, 6.1)
    if nm in ('entry',): box(x0 + 1, x1 - 1, y0 - 2.2, y0, 3.1, 3.35, 'timber'); [cyl(x, y0 - 2, 0, 3.1, .12, 'black') for x in (x0 + 1.3, x1 - 1.3)]
    if nm in ('garage', 'shop'): pass
for x0, x1, y0, y1, z in c['terrace']:
    box(x0, x1, y0, y1, z - .25, z, 'timber'); box(x0 - .1, x1 + .1, y1 - .1, y1 + .12, z - .35, z + .06, 'black')
    n = round((x1 - x0) / 4.5)
    for i in range(n + 1): box(x0 + .1 + (x1 - x0 - .4) * i / n, x0 + .3 + (x1 - x0 - .4) * i / n, y1 - .3, y1 - .1, 0, z - .25, 'black')
for x0, x1, y0, y1, z in c['chimney']: box(x0, x1, y0, y1, -.5, z, 'stone'); box(x0 - .1, x1 + .1, y0 - .1, y1 + .1, z, z + .2, 'black')
if K in 'B':   # timber lining strips at the great room gable
    pass
# ---------------------------------------------------------------- pool, pad, life
for x0, x1, y0, y1 in c['pool']:
    z = gz(x0, y1 - .1)
    box(x0 - 1, x1 + 1, y0 - 1, y1 + 1, z - .5, z + .10, 'tile'); box(x0, x1, y0, y1, z, z + .13, 'water')
    for a in range(4): box(x0 + .05, x0 + .5, y0 + .3 + a, y0 + .9 + a, z + .13, z + .14, 'tile') if False else None
x0, x1, y0, y1 = c['spa']; z = gz(x0, y1 - .1)
box(x0 - .4, x1 + .4, y0 - .4, y1 + .4, z, z + .55, 'stone'); box(x0, x1, y0, y1, z + .3, z + .57, 'water')


def lounger(x, y, z, flip=1):
    box(x, x + .7, y, y + 1.9, z + .22, z + .34, 'cushion', bev=.04); box(x, x + .7, y + (1.5 if flip > 0 else 0), y + (1.9 if flip > 0 else .4), z + .34, z + .6, 'cushion', bev=.04)
    box(x + .05, x + .65, y + .1, y + 1.8, z + .06, z + .22, 'timber')


def umbrella(x, y, z):
    cyl(x, y, z, z + 2.5, .04, 'black'); cyl(x, y, z + 2.2, z + 2.75, 1.5, 'cushion', .05, 8)
for x0, x1, y0, y1 in c['pool']:
    z = gz(x0, y1 - .1) + .07
    if x1 - x0 > y1 - y0:
        yy = y1 + 1.3 if not (K == 'B') else y0 - 3.4
        x = x0 + .6
        while x < x1 - 1: lounger(x, yy, z); x += 1.9
    else:
        y = y0 + .6
        while y < y1 - 2: lounger(x1 + 1.2, y, z); y += 3.1
for x, y in c['umb']: umbrella(x, y, gz(x, y))


def seats(x, y, z):
    cyl(x, y, z, z + .45, .9, 'stone'); cyl(x, y, z + .45, z + .62, .55, 'fire', .1)
    for a in range(0, 360, 45):
        if a == 270: continue
        px, py = x + 2.4 * math.cos(math.radians(a)), y + 2.4 * math.sin(math.radians(a))
        o = box(-.45, .45, -.45, .45, 0, .42, 'cushion', bev=.06); o.location = (px, py, z + .05); o.rotation_euler[2] = math.radians(a)
        q = box(.25, .45, -.45, .45, .42, .8, 'black', bev=.05); q.location = (px, py, z + .05); q.rotation_euler[2] = math.radians(a)
for x, y in c['firepit']: cyl(x, y, gz(x, y), gz(x, y) + .06, 3.6, 'stone', n=48); seats(x, y, gz(x, y) + .06)
x0, x1, y0, y1 = c['pad']; z = c['padz']
box(x0, x1, y0, y1, z - (.6 if K == 'B' else z), z, 'concrete'); mx, my = (x0 + x1) / 2, (y0 + y1) / 2
box(x0 + .4, x1 - .4, y0 + .4, y1 - .4, z, z + .02, 'blue')
cyl(mx, my, z + .02, z + .03, 5.6, 'yellow', n=64); cyl(mx, my, z + .03, z + .035, 5.1, 'blue', n=64)
for a, b_, d, e_ in ((-2.2, -1.4, -2.6, 2.6), (1.4, 2.2, -2.6, 2.6), (-1.4, 1.4, -.4, .4)): box(mx + a, mx + b_, my + d, my + e_, z + .035, z + .05, 'cushion')
for px in (x0 + .3, x1 - .3):
    for py in (y0 + .3, y1 - .3): cyl(px, py, z, z + .25, .12, 'lamp')


def car(x, y, rot, m):
    e = bpy.data.objects.new('car', None); S.collection.objects.link(e)
    ps = [box(-2.3, 2.3, -.95, .95, .35, .85, m, bev=.16), box(-1.4, 1.1, -.82, .82, .8, 1.4, 'car2', bev=.25)]
    for a in (-1.45, 1.45):
        for b_ in (-.9, .9):
            w = cyl(a, b_, -.12, .12, .36, 'black'); w.rotation_euler[0] = math.pi / 2; w.location = (a, b_, .36); ps.append(w)
    for p in ps: p.parent = e
    e.location = (x, y, .05); e.rotation_euler[2] = math.radians(rot)
for i, (x, y, r) in enumerate(c['cars']): car(x, y, r, ('red', 'car3', 'car2')[i % 3])
for i, (x, y) in enumerate(c['trees']):
    z = gz(x, y)
    if i % 3 == 0:
        cyl(x, y, z, z + 3.6, .28, 'trunk', .16)
        for k in range(6): blob(x + random.uniform(-1.4, 1.4), y + random.uniform(-1.4, 1.4), z + random.uniform(3.8, 6.2), random.uniform(1.1, 1.7), 'leaf')
    else:
        cyl(x, y, z, z + 1, .15, 'trunk'); blob(x, y, z + 3.2, 1.0, 'leaf', 2.8)
# planting: hedges and flower beds along the walls and the houses
def bed(x0, x1, y0, y1, flowers=True):
    z = gz((x0 + x1) / 2, (y0 + y1) / 2); s = 0
    n = int(max(x1 - x0, y1 - y0) / .9)
    for i in range(n):
        t = (i + .5) / n
        x, y = (x0 + (x1 - x0) * t, (y0 + y1) / 2) if x1 - x0 > y1 - y0 else ((x0 + x1) / 2, y0 + (y1 - y0) * t)
        blob(x, y, z + .4, .5, 'flower' if flowers and i % 4 == 2 else 'leaf', .9)
def free(x, y): return not any(b[1] - .6 < x < b[2] + .6 and b[3] - .6 < y < b[4] + .6 for b in c['blocks']) and not (c['pad'][0] - 1 < x < c['pad'][1] + 1 and c['pad'][2] - 1 < y < c['pad'][3] + 1) and not any(r[0] - .6 < x < r[1] + .6 and r[2] - .6 < y < r[3] + .6 for r in c['court'])
for xa in (1.4, W - 1.4):
    y = 1.5
    while y < D - 1.5:
        if free(xa, y) and int(y) % 9 < 6: blob(xa, y, gz(xa, y) + .45, .6, 'flower' if int(y) % 5 == 0 else 'leaf', 1)
        y += 1.0
x = 1.5
while x < W - 1.5:
    if free(x, D - 1.4) and int(x) % 9 < 7: blob(x, D - 1.4, gz(x, D - 1) + .45, .6, 'flower' if int(x) % 5 == 0 else 'leaf', 1)
    x += 1.0
# dining table + outdoor kitchen on the terrace
dt = {'A': (30, 35), 'B': (25, 43.4), 'C': (62, 39.2)}[K]; z = gz(*dt) + .07
box(dt[0] - 1.8, dt[0] + 1.8, dt[1] - .5, dt[1] + .5, z + .68, z + .76, 'timber'); box(dt[0] - 1.4, dt[0] + 1.4, dt[1] - .3, dt[1] + .3, z, z + .68, 'black')
for i in range(5):
    for s_ in (-1, 1): box(dt[0] - 1.75 + i * .75, dt[0] - 1.3 + i * .75, dt[1] + s_ * .95 - .22, dt[1] + s_ * .95 + .22, z + .1, z + .48, 'cushion', bev=.04)
box(dt[0] + 5, dt[0] + 9, dt[1] - .35, dt[1] + .35, z, z + .95, 'stone'); box(dt[0] + 4.9, dt[0] + 9.1, dt[1] - .45, dt[1] + .45, z + .95, z + 1.02, 'black')
# outdoor sofa set by the pool
px, py = c['pool'][0][0] - 4.5, (c['pool'][0][2] + c['pool'][0][3]) / 2
if K == 'C': px, py = 46.5, 62
if K == 'B': px, py = 5.2, 51
z = gz(px, py) + .07
box(px - 2, px + 2, py - 1.8, py - 1, z + .1, z + .5, 'cushion', bev=.08); box(px - 2, px - 1.2, py - 1, py + 1.6, z + .1, z + .5, 'cushion', bev=.08)
box(px - .6, px + .9, py - .3, py + .6, z + .1, z + .4, 'timber', bev=.03)
# stepping stones across the lawn
sx, sy = c['firepit'][0]; tx, ty = c['pad'][0] + 7, c['pad'][2]
for i in range(9):
    t = (i + 1) / 10; x, y = sx + (c['pool'][0][0] - sx) * t * .8, sy + 3.8 * (1 if sy < 50 else -1) * 0 + (-.0)
    if K == 'A': box(x + 1.5, x + 2.4, sy - .5, sy + .5, 0, .06, 'tile')
if 'hoop' in c:
    x0, x1, y0, y1 = c['hoop']
    box(x0, x1, y0, y1, 0, .05, 'blue'); cyl((x0 + x1) / 2, y0 + 1.5, .05, .055, 3.2, 'cushion', n=48); cyl((x0 + x1) / 2, y0 + 1.5, .055, .06, 3.08, 'blue', n=48)
    mx2 = (x0 + x1) / 2; cyl(mx2, y0 + .3, 0, 3.4, .1, 'black'); box(mx2 - .9, mx2 + .9, y0 + .7, y0 + .75, 2.9, 4, 'cushion')
# path lights
for i in range(26):
    x, y = random.uniform(3, W - 3), random.uniform(3, D - 3)
    if free(x, y) and not any(p[0] - 1 < x < p[1] + 1 and p[2] - 1 < y < p[3] + 1 for p in c['pool']): cyl(x, y, gz(x, y), gz(x, y) + .6, .08, 'lamp')
# ---------------------------------------------------------------- light, camera, render
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True
sky = w.node_tree.nodes.new('ShaderNodeTexSky'); bg = w.node_tree.nodes['Background']
sky.sky_type = 'NISHITA'; sky.sun_disc = False
sky.sun_elevation = math.radians(2 if DUSK else 28); sky.sun_rotation = math.radians(210)
w.node_tree.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .22 if DUSK else .22
if not DUSK:
    s = bpy.data.lights.new('sun', 'SUN'); s.energy = 3.4; s.angle = .01; s.color = (1, .9, .75); so = bpy.data.objects.new('sun', s); S.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), math.radians(8), math.radians(60 if FRONT else 155))
pos, tgt, fov = c['front'] if FRONT else c['cam']
cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); S.collection.objects.link(co); S.camera = co
co.location = pos; co.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); cam.angle = math.radians(fov + 8)
S.render.engine = 'CYCLES'; S.cycles.samples = 96; S.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = t; pr.get_devices()
            if any(d.type == t for d in pr.devices):
                for d in pr.devices: d.use = d.type == t
                S.cycles.device = 'GPU'; break
        except TypeError: pass
except KeyError: pass
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .9 if DUSK else .15
S.render.resolution_x, S.render.resolution_y = 1600, 900
S.render.filepath = str(T / 'out' / f"{K}_{'front_' if FRONT else ''}{'dusk' if DUSK else 'day'}.png")
bpy.ops.render.render(write_still=True)
print('RENDER_PASS', S.render.filepath, S.cycles.device)
