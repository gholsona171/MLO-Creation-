"""The Compound built into the vineyard: one graded ground (survey/graded.npz) with the paving, lawns, paths and tarmac painted into it,
the approved buildings from concepts/render.py each at its own level, stone walls that follow the land.
blender -b --python site_render.py -- north|gate|east|low [dusk]"""
import bpy, math, random, sys, json, csv
import numpy as np
from mathutils import Vector, Matrix
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; T = ROOT / 'concepts'
sys.path[:0] = [str(T), str(ROOT / 'tools')]
args = sys.argv[sys.argv.index('--') + 1:]
VN = next(a for a in args if a in ('north', 'gate', 'east', 'low')); DUSK = 'dusk' in args
SD = json.load(open(ROOT / 'survey/design.json'))
import data
SRC = open(T / 'render.py', encoding='utf8').read()
K, FRONT = 'C', False; c = next(x for x in data.ALL if x['key'] == 'C'); LOW = None; W, D = c['lot']
random.seed(7); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
def seg(a, b): return SRC[SRC.index(a):SRC.index(b)]
exec(seg('def gz(x, y)', '# ---------------------------------------------------------------- ground and walls'))
M['vstone'] = mat('vstone', (.36, .31, .25), .9, brick=(.55, .24, .02, (.46, .40, .32)))
M['rock'] = mat('rock', (.30, .28, .25), .9, noise=.45, scale=.5, bump=.9)
M['dry'] = mat('dry', (.16, .17, .05), .9, noise=.5, scale=4, bump=.6)
BLD = seg('for b in c[\'blocks\']:\n    nm, x0', '# ---------------------------------------------------------------- pool, pad, life')
BLD = BLD.replace("if K in 'B':", "if False:")
FN = seg('def lounger(', "for x0, x1, y0, y1 in c['pool']:\n    z = gz(x0, y1 - .1) + .07"); exec(FN)
exec(seg('def seats(', "for x, y in c['firepit']")); exec(seg('def car(', "for i, (x, y, r) in enumerate(c['cars'])"))
OX, OY, OZ = -1893.0, 2055.0, 0.0                                     # render origin (game metres)
Gd = np.load(ROOT / 'survey/graded.npz'); G, N, gxs, gys = Gd['G'], Gd['N'], Gd['xs'], Gd['ys']


def gh(x, y):                                                         # graded ground height at game x, y
    i = min(max(int((x - gxs[0]) / .5), 0), len(gxs) - 1); j = min(max(int((y - gys[0]) / .5), 0), len(gys) - 1); return float(G[j, i])


def group(fn, centre, heading, level, lc, mir=1):
    """run fn (which builds in concept-local metres), then move its objects into the world"""
    before = set(S.collection.objects); fn(); new = [o for o in S.collection.objects if o not in before and o.parent is None]
    e = bpy.data.objects.new('grp', None); S.collection.objects.link(e)
    for o in new: o.parent = e
    h = math.radians(heading); off = Matrix.Rotation(h, 4, 'Z') @ Vector((-lc[0] * mir, -lc[1], 0))
    e.scale = (mir, 1, 1); e.rotation_euler[2] = h; e.location = (centre[0] - OX + off[0], centre[1] - OY + off[1], level)


ENV = globals()
def build(pk):
    p = SD['pieces'][pk]; full = dict(data.C)
    def fn():
        c2 = dict(full); c2['blocks'] = [b for b in full['blocks'] if b[0] in p['blocks']]
        c2['terrace'] = full['terrace'] if pk == 'barn' else []; c2['chimney'] = [full['chimney'][p['chim']]] if p['chim'] is not None else []
        env = dict(ENV); env['c'] = c2; exec(BLD, env)
        for b in c2['blocks']: box(b[1] - .06, b[2] + .06, b[3] - .06, b[4] + .06, -9, .12, 'vstone')      # stone foot down into the ground
    group(fn, p['c'], p['h'], p['z'], p['lc'], p['mir'])
for k in SD['pieces']: build(k)
# ---------------------------------------------------------------- the one ground
ny, nx = G.shape
verts = [(float(gxs[i]) - OX, float(gys[j]) - OY, float(G[j, i])) for j in range(ny) for i in range(nx)]
import_pool = SD['holes']
from functools import reduce
def inpoly(P, x, y):
    r = np.zeros(x.shape, bool)
    for i in range(len(P)):
        (xa, ya), (xb, yb) = P[i], P[i - 1]
        if ya == yb: continue
        r ^= ((ya > y) != (yb > y)) & (x < (xb - xa) * (y - ya) / (yb - ya) + xa)
    return r
mx, my = np.meshgrid(gxs + .25, gys + .25); hole = reduce(np.logical_or, [inpoly(P, mx, my) for P in import_pool])
faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1) if not hole[j, i]]
me = bpy.data.meshes.new('ground'); me.from_pydata(verts, [], faces); me.update(); uv = me.uv_layers.new()
w_, h_ = gxs[-1] - gxs[0], gys[-1] - gys[0]
co = np.array(verts); li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
uvs = np.c_[(co[li, 0] + OX - gxs[0]) / w_, (co[li, 1] + OY - gys[0]) / h_].astype(np.float32); uv.data.foreach_set('uv', uvs.ravel())
me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
gm = bpy.data.materials.new('ground'); gm.use_nodes = True; nt = gm.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .92
im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(ROOT / 'survey/ground_paint.png')); nt.links.new(im.outputs[0], b.inputs['Base Color'])
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 9; tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
me.materials.append(gm); S.collection.objects.link(bpy.data.objects.new('ground', me))
P0 = lambda x, y: (x - OX, y - OY)


def wallrun(pts, height, m, th=.45, screens=False, cap='vstone', follow=True, down=3.0):
    """a wall on the ground: cut in 2.5 m bays, each bay's top steps with the land, its foot buried"""
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya); n = max(1, round(L / 2.6)); ux, uy = (xb - xa) / L, (yb - ya) / L
        for k in range(n):
            d0, d1 = L * k / n, L * (k + 1) / n; g0 = gh(xa + ux * d0, ya + uy * d0); g1 = gh(xa + ux * d1, ya + uy * d1)
            base = max(g0, g1); top = round((base + height) * 4) / 4; low = min(g0, g1) - down
            def piece(z0, z1, mm, t, a=d0, b_=d1):
                xs_, ys_ = xa + ux * (a + b_) / 2, ya + uy * (a + b_) / 2
                o = box(-(b_ - a) / 2, (b_ - a) / 2, -t / 2, t / 2, z0, z1, mm); o.location = (*P0(xs_, ys_), 0); o.rotation_euler[2] = math.atan2(uy, ux)
            if screens and k % 3 == 1:
                piece(low, base + .75, m, th); piece(base + .75, top, m, th + .1, d0, d0 + .35); piece(base + .75, top, m, th + .1, d1 - .35, d1); piece(top - .12, top, 'brass', .12, d0 + .35, d1 - .35)
                t_ = d0 + .5
                while t_ < d1 - .4: piece(base + .75, top - .12, 'brass', .05, t_, t_ + .07); t_ += .2
            else:
                piece(low, top, m, th); piece(top, top + .1, cap, th + .12)


GT = SD['gate']; WL = [tuple(p) for p in SD['wall']]; gi = WL.index(tuple(GT[0]))
wallrun(WL[:gi + 1], 2.8, 'vstone'); wallrun(WL[gi + 1:], 2.6, 'vstone', screens=True)
for pts in SD['retain']:
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya); n = max(1, round(L / 2)); ux, uy = (xb - xa) / L, (yb - ya) / L
        for k in range(n):
            xm, ym = xa + ux * L * (k + .5) / n, ya + uy * L * (k + .5) / n
            hh = [gh(xm - uy * s, ym + ux * s) for s in (-1.4, -.7, 0, .7, 1.4)]; o = box(-L / n / 2, L / n / 2, -.28, .28, min(hh) - 2, max(hh) + .42, 'vstone'); o.location = (*P0(xm, ym), 0); o.rotation_euler[2] = math.atan2(uy, ux)
for x, y in GT:
    z0 = gh(x, y); o = box(-.6, .6, -.6, .6, z0 - 2, z0 + 3.8, 'vstone'); o.location = (*P0(x, y), 0); o = box(-.35, .35, -.35, .35, z0 + 3.8, z0 + 4.25, 'lamp'); o.location = (*P0(x, y), 0)
(xa, ya), (xb, yb) = GT; L = math.hypot(xb - xa, yb - ya); zg = gh((xa + xb) / 2, (ya + yb) / 2); t = .7
while t < L - .7:
    o = box(-.03, .03, -.04, .04, zg + .1, zg + 2.7, 'brass'); o.location = (*P0(xa + (xb - xa) * t / L, ya + (yb - ya) * t / L), 0); t += .24
# ---------------------------------------------------------------- pool, spa, pad, court, life
def place(p, fn): group(fn, p['c'], p['h'], p['z'], (0, 0))
PL, SP, PD, HP, FP = SD['pool'], SD['spa'], SD['pad'], SD['hoop'], SD['fire']
def pool():
    a, b_ = PL['w'] / 2, PL['d'] / 2
    box(-a - 1.1, a + 1.1, -b_ - 1.1, b_ + .2, -6, .13, 'tile'); box(-a, a, -b_, b_ + .22, -.2, .16, 'water'); box(-a, a, b_ + .2, b_ + .5, -6, .10, 'vstone')
place(PL, pool)
def spa(): a = SP['w'] / 2; box(-a - .4, a + .4, -a - .4, a + .4, -2, .6, 'vstone'); box(-a, a, -a, a, .3, .62, 'water')
place(SP, spa)
def pad():
    a = PD['w'] / 2; box(-a - .3, a + .3, -a - .3, a + .3, -2.5, .02, 'vstone'); box(-a, a, -a, a, -.2, .05, 'concrete'); cyl(0, 0, .05, .06, 5.8, 'yellow', n=64); cyl(0, 0, .06, .065, 5.3, 'concrete', n=64)
    for q in ((-2.2, -1.4, -2.6, 2.6), (1.4, 2.2, -2.6, 2.6), (-1.4, 1.4, -.4, .4)): box(*q, .065, .08, 'cushion')
    for x in (-a + .3, a - .3):
        for y in (-a + .3, a - .3): cyl(x, y, 0, .3, .12, 'lamp')
place(PD, pad)
def hoop():
    a, b_ = HP['w'] / 2, HP['d'] / 2; box(-a, a, -b_, b_, -.3, .03, 'blue'); cyl(0, -b_ + 1.5, .03, .035, 3.2, 'cushion', n=48); cyl(0, -b_ + 1.5, .035, .04, 3.08, 'blue', n=48); cyl(0, -b_ + .3, 0, 3.4, .1, 'black'); box(-.9, .9, -b_ + .7, -b_ + .75, 2.9, 4, 'cushion')
place(HP, hoop)
place(dict(c=FP['c'], h=0, z=FP['z']), lambda: (cyl(0, 0, -.5, .04, FP['r'], 'stone', n=48), seats(0, 0, .04)))
place(PL, lambda: [lounger(PL['w'] / 2 + 1.0, -8 + i * 2.9, .1) for i in range(5)] + [umbrella(PL['w'] / 2 + 2.1, -6.5 + i * 5.8, .1) for i in range(3)])
def dine():
    box(-1.8, 1.8, -.5, .5, .68, .76, 'timber'); box(-1.4, 1.4, -.3, .3, 0, .68, 'black')
    for i in range(5):
        for s_ in (-1, 1): box(-1.75 + i * .75, -1.3 + i * .75, s_ * .95 - .22, s_ * .95 + .22, .1, .48, 'cushion', bev=.04)
def sofa(): box(-2, 2, -1.8, -1, .1, .5, 'cushion', bev=.08); box(-2, -1.2, -1, 1.6, .1, .5, 'cushion', bev=.08); box(-.6, .9, -.3, .6, .1, .4, 'timber', bev=.03)
for (x, y, h), f in (((-1853.5, 2065.5, 70), dine), ((-1862.5, 2077.5, 150), sofa), ((-1902.0, 2066.5, 45), dine), ((-1885.5, 2081, -100), sofa)): place(dict(c=(x, y), h=h, z=gh(x, y) + .05), f)
for (x, y, r), m in (((-1914, 2035, 10), 'red'), ((-1914, 2029.5, 5), 'car3'), ((-1899, 2032, 70), 'car2'), ((-1902, 2006, 95), 'car3'), ((-1896, 2006, 95), 'car2')): place(dict(c=(x, y), h=0, z=gh(x, y)), lambda: car(0, 0, r, m))
# ---------------------------------------------------------------- planting: the vineyard runs up to the garden
def put(fn, x, y, dz=0): group(fn, (x, y), 0, gh(x, y) + dz, (0, 0))
for P, sp in SD['vinerows']:
    for (xa, ya), (xb, yb) in P:
        L = math.hypot(xb - xa, yb - ya); n = int(L / 1.0)
        for k in range(n):
            x, y = xa + (xb - xa) * (k + .5) / n, ya + (yb - ya) * (k + .5) / n
            blob(x - OX, y - OY, gh(x, y) + .75, .48, 'leaf', 1.25)
rows = np.load(ROOT / 'survey/vines.npy'); vv, ff = [], []
for x, y, z_ in rows:
    n0 = len(vv); q = .55
    vv += [(x - OX + a1 * q, y - OY + a2 * q, z_ + zz) for zz in (-.5, 1.3) for a1, a2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ff += [tuple(n0 + t_ for t_ in fc) for fc in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
mesh('vines', vv, ff, 'leaf')
for x, y, ht, kind in SD['trees']:
    z_ = gh(x, y) - .2
    if kind == 'cypress': blob(x - OX, y - OY, z_ + ht * .48, ht * .105, 'leaf', 4.2); continue
    cyl(x - OX, y - OY, z_, z_ + ht * .55, .28, 'trunk', .15)
    for _ in range(5): blob(x - OX + random.uniform(-.16, .16) * ht, y - OY + random.uniform(-.16, .16) * ht, z_ + ht * random.uniform(.5, .85), ht * random.uniform(.11, .17), 'leaf')
for x, y, r in SD['boulders']: blob(x - OX, y - OY, gh(x, y) + r * .15, r, 'rock', .7)
for x, y, r, m in SD['shrubs']: blob(x - OX, y - OY, gh(x, y) + r * .35, r, m, .8)
for x, y in SD['lamps']: cyl(x - OX, y - OY, gh(x, y), gh(x, y) + .6, .07, 'lamp')
# ---------------------------------------------------------------- light, camera
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; sky = w.node_tree.nodes.new('ShaderNodeTexSky'); bg = w.node_tree.nodes['Background']
sky.sky_type = 'NISHITA'; sky.sun_disc = False; sky.sun_elevation = math.radians(2 if DUSK else 26); sky.sun_rotation = math.radians(210)
w.node_tree.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .22
if not DUSK:
    s = bpy.data.lights.new('sun', 'SUN'); s.energy = 3.4; s.angle = .01; s.color = (1, .88, .72); so = bpy.data.objects.new('sun', s); S.collection.objects.link(so); so.rotation_euler = (math.radians(50), math.radians(8), math.radians(140 if VN in ('north', 'east') else 60))
V = {'north': ((-1862, 2146, 184), (-1890, 2060, 139), 50), 'gate': ((-1862, 1972, 172), (-1894, 2050, 139), 48), 'east': ((-1795, 2092, 168), (-1884, 2058, 139), 42), 'low': ((-1842, 2112, 145), (-1880, 2070, 142), 52)}
pos, tgt, fov = V[VN]; pos, tgt = Vector((pos[0] - OX, pos[1] - OY, pos[2])), Vector((tgt[0] - OX, tgt[1] - OY, tgt[2]))
cam = bpy.data.cameras.new('cam'); cob = bpy.data.objects.new('cam', cam); S.collection.objects.link(cob); S.camera = cob
cob.location = pos; cob.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler(); cam.angle = math.radians(fov); cam.clip_end = 1500
S.render.engine = 'CYCLES'; S.cycles.samples = 96; S.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'OPTIX'
    S.cycles.device = 'GPU'
except Exception as ex: print('CPU', ex)
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .9 if DUSK else .15
S.render.resolution_x, S.render.resolution_y = 1600, 900; S.render.filepath = str(T / 'out' / f"site_{VN}_{'dusk' if DUSK else 'day'}.png")
bpy.ops.render.render(write_still=True); print('RENDER_PASS', VN)
