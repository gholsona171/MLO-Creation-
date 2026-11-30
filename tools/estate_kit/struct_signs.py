"""The three JG Customs signs (Antonio 2026-11-30, picks B + C, and the gatehouse): vc_sign_gate on the gatehouse roof, facing the road; vc_sign_roof stands on posts on the workshop's roof over the garage doors, vc_sign_entry
on the canopy over the front doors. Raised cut-out letters (logo_trace.py): the logo on the front, black back, dark rim; the front glows at
night (emissivenight), with a faint warm / magenta light in front. Called by struct_build.py."""
import json, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import struct_kit as SK
import plan_works as PW, plan_house as PH, plan_gate as PG
TK = SK.TK; T = Path(__file__).resolve().parent.parent; UP = Vector((0, 0, 1))
LOGO = json.load(open(T / 'site' / 'logo' / 'logo.json'))
GLOW = 1.4                                                                  # emissive multiplier: lit, never blown out


def world(P, u, v, z):
    (cx, cy), h = P.PC['c'], math.radians(P.PC['h'])
    return Vector((cx + u * math.cos(h) - v * math.sin(h), cy + u * math.sin(h) + v * math.cos(h), P.F0 + z))


def materials():
    im = bpy.data.images.load(str(T / 'site' / 'logo' / 'logo_front.png')); px = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4); bpy.data.images.remove(im); px[..., 3] = 1
    m = TK.create_shader('emissivenight.sps'); m.name = 'VC JG Customs'; nd = m.node_tree.nodes['DiffuseSampler']
    nd.image = TK.dds('vc_jg_customs', px, TK.OUT / 'tex', False, 'BC3_UNORM'); nd.texture_properties.embedded = True
    q = m.node_tree.nodes.get('emissiveMultiplier')
    if q: q.set_float(GLOW)
    m['preserve_authored_uv'] = True; TK.MAT['jgfront'] = m; TK.MAT['jgrim'] = TK.flat('VC sign rim', (.10, .06, .09), .03, .9); TK.MAT['jgback'] = TK.flat('VC sign back', (.02, .02, .022), .05, .2)


def part(key, V, F, mat, uv=None):
    me = bpy.data.meshes.new('p_' + key); me.from_pydata(V, [], F); me.materials.append(TK.MAT[mat]); lay = me.uv_layers.new(name='UVMap 0')
    for p in me.polygons:
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index; q = me.vertices[vi].co; lay.data[li].uv = uv[vi] if uv else (q.x / 4, q.z / 4)
    o = bpy.data.objects.new('p_' + key, me); TK.coll().objects.link(o); TK.PARTS[key].append(o)


def letters(key, base, n, r, width, depth):
    """the logo, its lowest point at base (world, middle of its back); n = the way it faces, r = the reader's right"""
    b = base - SK.O; at = lambda p, d: b + r * (p[0] * width) + UP * (p[1] * width) + n * d
    for g in LOGO['shapes']:
        loops = [g['outer']] + g['holes']; flat = [p for L in loops for p in L]
        tri = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in L] for L in loops])
        for mat, d, look in (('jgfront', depth, n), ('jgback', 0.0, -n)):
            V = [at(p, d) for p in flat]; F = []
            for t in tri:
                c = (V[t[1]] - V[t[0]]).cross(V[t[2]] - V[t[0]])
                if c.length > 1e-9: F.append(tuple(t) if c.dot(look) > 0 else tuple(reversed(t)))
            part(key, V, F, mat, [(p[2], p[3]) for p in flat])
        for k, L in enumerate(loops):                                       # the rim: the loop's own direction says which side is out
            ccw = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(L, L[1:] + L[:1])) > 0; m = len(L); V = [at(p, d) for d in (0.0, depth) for p in L]; F = []
            for i in range(m):
                j = (i + 1) % m; F.append((i, j, m + j, m + i) if ccw == (k == 0) else (j, i, m + i, m + j))
            part(key, V, F, 'jgrim')


def bar(key, p, q, w):
    """a square steel bar between two world points"""
    d = (q - p).normalized(); s = d.cross(UP) if abs(d.z) < .95 else d.cross(Vector((1, 0, 0))); s.normalize(); t = d.cross(s)
    SK.solid(key, [c - SK.O + (s * a + t * b) * w / 2 for c in (p, q) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [f for _, f in SK.QUAD], 'bronze', None)


def spans(x):
    """the letters' solid heights over x (shares of the width), lowest first"""
    zs = sorted(p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]) for g in LOGO['shapes'] for L in [g['outer']] + g['holes'] for p, q in zip(L, L[1:] + L[:1]) if (p[0] - x) * (q[0] - x) < 0)
    return list(zip(zs[::2], zs[1::2]))


def sign(key, P, u, v, z, nv, width, depth, posts, foot, brace=None):
    """bottom middle of the back at (u, v, z) of P's frame, facing +-v (nv); posts (shares of the width) from height `foot` up behind the letters, 8 mm off their
    back; brace = (how far back, height there): a stay from each post"""
    n = world(P, 0, nv, 0) - world(P, 0, 0, 0); r = Vector((-n.y, n.x, 0)); base = world(P, u, v, z); letters(key, base, n, r, width, depth)
    for x in posts:
        lo, hi = spans(x)[0]; p = base + r * (x * width) - n * .058; t = P.F0 + z + (lo + min(hi - lo, .12) * .9) * width
        bar(key, Vector((p.x, p.y, P.F0 + foot)), Vector((p.x, p.y, t)), .10)
        if brace: q = p - n * brace[0]; bar(key, Vector((q.x, q.y, P.F0 + brace[1])), Vector((p.x, p.y, P.F0 + z + lo * width + .15)), .06)
        o = p + n * .03; bar(key, Vector((o.x, o.y, t - .12)), Vector((o.x, o.y, t - .12)) + n * .05, .06)      # the bolt through to the letters
    for x, rgb in ((-.25, (1.0, .45, .20)), (.25, (1.0, .25, .75))):
        c = base + r * (x * width) + n * .7; SK.light(key, c.x, c.y, P.F0 + z + .2, .22, 3.2, rgb)
    SK.colbox((base.x, base.y), math.atan2(r.y, r.x), (-width * .47, -depth, P.F0 + z + .05), (width * .47, 0, P.F0 + z + width * LOGO['height'] * .55), 'METAL_SOLID_MEDIUM')   # (across = -n)


def signs():
    materials(); top = lambda v: PW.P0.top('shop')(v) - PW.F0
    sign('vc_sign_roof', PW, -.5, 5.0, 6.40, 1, 6.0, .28, (-.36, -.12, .12, .36), top(5.0) - .30, (1.3, top(3.7) - .08))
    sign('vc_sign_entry', PH, .5, -11.2, 3.14, -1, 3.5, .18, (-.30, .30), 2.90)
    sign('vc_sign_gate', PG, 0, -2.35, 3.66, -1, 3.8, .20, (-.30, .30), 3.30)
