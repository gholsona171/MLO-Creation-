"""STOP 2 drawings of the picked concept C: the BUILT club (../site/bb/club.blend), every prop of ../tools/life.py as the real GTA model
(out/props.blend) at the exact position the build will use, our own pieces from the same list, the club's own pictures (../tex/life). Trucks
are stand-ins. Cycles. Run: blender -b ../site/bb/club.blend --python stage2.py -- [views...] -> out/S2_<view>.png"""
import sys, bpy
from pathlib import Path
T = Path(__file__).resolve().parent; WANT = sys.argv[sys.argv.index('--') + 1:]; sys.argv = sys.argv[:sys.argv.index('--') + 1] + ['C']
SRC = (T / 'render.py').read_text(encoding='utf-8'); HEAD_ = SRC[:SRC.index('def build(k, w, d, h):')]; TRK_ = SRC[SRC.index('def truck(x, y, hd'):SRC.index("# ---------------- each concept's big moves")]
HEAD_ = HEAD_.replace("if K == 'B' else DARK), ('bronze'", "if K == 'B' else mat('ceilm', (.07, .07, .075), .85)), ('bronze'")      # the clubhouse's ceilings dark and matte, as they will be built
exec(compile(HEAD_.replace('__file__', repr(str(T / 'render.py'))), 'render_head', 'exec')); exec(compile(TRK_, 'render_trucks', 'exec'))
import life as LF
with bpy.data.libraries.load(str(T / 'out' / 'props.blend'), link=False) as (src, dst): dst.collections = [n for n in src.collections]
LIB = {k.name.split('.')[0]: k for k in dst.collections if k}


def place(m, pos, h):
    e = bpy.data.objects.new(m, None); e.instance_type = 'COLLECTION'; e.instance_collection = LIB[m]; sc.collection.objects.link(e); e.location = pos; e.rotation_euler = (0, 0, math.radians(h))


for p in LF.PROPS: place(p['model'], p['pos'], p['heading'])
for p in B['props']:
    if not p['model'].startswith('bb_') and p['model'] in LIB: place(p['model'], p['pos'], p['heading'])
    elif not p['model'].startswith('bb_'): print('NO_MODEL', p['model'])
glow = lambda n, c, e: mat(n, c, .3, emit=e)
MT = dict(charcoal=mat('k_char', (.035, .035, .04), .35), nero=mat('k_nero', (.012, .012, .014), .10), steel=STEEL, oak=WOOD, lamp=WARM, carpet=mat('k_carpet', (.06, .008, .12), .95), foam=mat('k_foam', (.03, .03, .035), .95), stall=mat('k_stall', (.07, .065, .08), .4),
          glowV=glow('gV', (.38, .03, 1.0), 1.7), glowB=glow('gB', (.02, .12, 1.0), 1.1), glowP=glow('gP', (1.0, .02, .30), 1.0), glowD=mat('gD', (.02, .02, .03), .12))
for s in LF.SOLIDS: obj('kit', s['verts'], s['faces'], MT[s['mat']])
for s in LF.PANES: obj('pane', s['pts'], [(0, 1, 2, 3)], WG)
for s in LF.PICS:
    m = bpy.data.materials.get('pic_' + s['tex'])
    if not m:
        m = bpy.data.materials.new('pic_' + s['tex']); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(R / 'tex' / 'life' / (s['tex'] + '.png')))
        nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
        if s['emis']: nt.links.new(t.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 1.6
    o = obj('pic', s['pts'], [(0, 1, 2, 3)], m); uv = o.data.uv_layers.new()
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = q


def pt(x, y, z, e, rgb, r=.1):
    l = bpy.data.lights.new('l', 'POINT'); l.energy = e; l.color = rgb; l.shadow_soft_size = r; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = (x, y, z)


WL = (1, .86, .70)
for r_, x, y, z, e, fo, rgb in LF.LIGHTS: pt(x, y, z, e * (60 if fo > 7 else 22), rgb)
xw = P.ZONE_X + .30
logo('mono', 'bb_monogram.png', (xw + .10, 16.0, 6.65), 2.4, 0, 1.2); logo('cash', 'cash_script.png', (17.42, 22.1, 2.95), 1.8, 0, 1.4); logo('chap', 'block_bitches.png', (11.0, 7.88, FF + 1.75), 1.6, 270, 1.2)
for x in range(24, 64, 6):
    for y in range(2, 30, 6):
        if P.inside(P.RUN['back'] + P.RUN['front'] + P.RUN['east'][1:-1], (x, y)): pt(x, y, 6.2, 95, WL, .5)
for x, y in ((19.5, 18), (19.5, 21.6), (19.5, 25.2), (19.5, 8)): pt(x, y, 2.7, 45, WL)
for x, y in ((19.6, 8), (19.6, 14), (19.6, 20), (19.6, 26)): pt(x, y, FF + 3.2, 60, WL)
for nm, r in list(P.ROOMS[0].items()) + list(P.ROOMS[1].items()):
    zc = (FF if nm in P.ROOMS[0] else P.RF) - .6
    for x in (max(r[0], 0) + (r[1] - max(r[0], 0)) * t for t in (.3, .75)):
        for y in (max(r[2], -1) + (min(r[3], 28) - max(r[2], -1)) * t for t in (.3, .7)): pt(x, y, zc, 110, WL, .15)
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.012, .02, .05, 1); box('gnd', -70, 130, -90, 80, -.5, -.45, ASPH)
sc.render.engine = 'CYCLES'; cp = bpy.context.preferences.addons['cycles'].preferences
for typ in ('OPTIX', 'CUDA', 'HIP'):
    try:
        cp.compute_device_type = typ; cp.get_devices(); dv = [d for d in cp.devices if d.type == typ]
        if dv:
            for d_ in cp.devices: d_.use = d_.type == typ
            sc.cycles.device = 'GPU'; break
    except Exception: pass
sc.cycles.samples = 110; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 16; sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = .75
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .05
V = {'hall': ((21.9, 11.8, FF + 1.75), (46, 11.5, .4), 18), 'party': ((50.0, 9.6, 1.75), (58.0, 18.2, 1.9), 17), 'floor': ((62.0, 13.0, 1.8), (53.0, 17.5, 1.6), 15), 'booths': ((55.5, 13.2, 1.8), (55.6, 5.0, .8), 18), 'aisle': ((49.5, 13.0, 1.75), (22, 15, 2.4), 17), 'bar': ((23.6, 15.4, 1.7), (17.5, 22.5, 1.5), 17),
     'photo': ((22.6, 9.6, 1.65), (17.3, 8.7, 1.2), 19), 'mezz': ((21.9, 23.6, FF + 1.75), (18.0, 27.2, FF + .5), 16), 'pool': ((15.8, .2, 1.75), (6.5, 6.8, .9), 15), 'lobby': ((14.6, 10.4, 1.75), (6.0, 16.2, 1.0), 15), 'landing': ((11.0, 12.2, FF + 1.7), (7.0, 18.0, FF + .7), 15), 'meet': ((15.6, .4, FF + 1.75), (7.0, 5.2, FF + .8), 15),
     'pres': ((9.2, 19.4, FF + 1.75), (14.6, 25.2, FF + .8), 14), 'pres2': ((15.6, 25.6, FF + 1.75), (10.5, 19.0, FF + .9), 14), 'studio': ((2.6, 19.4, FF + 1.75), (7.2, 24.0, FF + .9), 14), 'mens': ((4.2, 20.4, 1.7), (8.4, 23.2, 1.0), 14), 'womens': ((15.6, 19.6, 1.7), (9.0, 23.2, 1.0), 14)}
for n in WANT or V:
    p, t, le = V[n]; cam.data.lens = le; cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = str(T / 'out' / f'S2_{n}.png'); bpy.ops.render.render(write_still=True)
print('STAGE2_PASS', flush=True)
