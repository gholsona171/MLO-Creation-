"""The club's power line (Antonio 2026-11-28: "the power lines ... not connected to anything ... we lack anything that looks real";
picked: "run a new pole line from the line along the road into the lot and up to the club, ending on the building"; and "there's one
floating pole"). Rockstar's street line runs up Marlowe Dr's west side (ch2_rdprops_w_wire_pt2210/2212/2213, 3 conductors): its pole
at (937.8, 563.1) stood on the site (the lot's east arm), 3.5 m over the new grade. Here:
  * MOVED: that pole goes (site_plan.POLES_GONE, so site_clear.py removes it and wires.py drops every span on it) and a pole of the
    same model stands at MOVED['to'] on the grass bank between the arm and the road, on the grade; its two street spans (to the kept
    poles at (943.8, 534.7) and (953.2, 604.3)) are rebuilt: the kept ends exactly where Rockstar's were, the moved ends at the same
    insulators on the moved pole (Rockstar's offsets in the old pole's frame, turned with the line);
  * the club line: from the moved pole along the lot's north bank (poles NEW on the grass between the paved lot and the site's edge,
    ARM's two conductors, at most SPAN_MAX apart) round to a pole on the bank off the clubhouse end, then one service drop to a wall
    insulator (WALL, prop_telegwall_01a) on the clubhouse end's wall (local WALL_LOCAL, outward WALL_NRM, z WALL_Z: over the upper
    ribbon window band and 4 m over the wrap-round deck, under the roof). (Since the club moved toward the loop, 2026-11-28, the
    paving runs 55 m behind its back wall: the end wall, 31 m from the bank, is the one a single drop reaches.)
Every span is drawn like Rockstar's (the cable shader, texture dictionary ch2_rdprops_wire, 11 points, each twice for the ribbon:
normal = the wire's direction, colour B = 255 t, texcoord (+-0.03, sag)): one drawable per span (bb_pline_NN, origin at its middle,
drawn to LOD_DIST like Rockstar's 183 m), sag SAG_K * length^2.
Checks (POWERLINE_FAIL on any): every new pole on the site, at least LOT_CLEAR off the paving and off every lane; every span at least
SAG_MIN over the grade (and the road) along its length, at least LAMP_CLEAR in plan from every lot lamp, ARCH_CLEAR from the arch, never
over the club except the drop's last DROP_IN m into the wall (over the deck and the roof's overhang at that end).
Run: py -3 powerline.py   Output ../site/powerline/xml/bb_pline_NN.ydr.xml (compiled by cw_import into ../site/powerline/*.ydr) +
powerline_info.json {archetypes, entities} (site_meta.py places them) + ../review/powerline.png.  POWERLINE_PASS {...}"""
import json, math, subprocess, sys, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, Point, LineString
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T))
import site_plan as SP, grade as GR, concept_v3 as C, club_plan as CP, lot_plan as LP, orphan_ground as O
M = T.parent; OUT = M / 'site' / 'powerline'; XO = OUT / 'xml'
POLE, WALL = 'prop_telegraph_01b', 'prop_telegwall_01a'
TEMPLATE = 'ch2_rdprops_w_wire_pt2210'          # Rockstar's street wires here: shader + its spans' ends
TXD, LOD_DIST, POLE_LOD = 'ch2_rdprops_wire', 183, 250
ARM = [(-1.0, 0.0, 14.12), (1.0, 0.0, 14.12)]    # the club line's two conductors on prop_telegraph_01b (outer insulators, local)
WALL_ATTACH = (0.0, -0.14, 0.46)                 # prop_telegwall_01a's insulator (its -y faces away from the wall)
MOVED = {'from': (937.79, 563.15), 'to': (953.6, 570.0), 'kept': [(943.84, 534.72), (953.18, 604.29)]}
OLD_YAW = 5.3                                    # the old pole's yaw (ch2_04_critical_2: its stored rotation, conjugated)
WALL_LOCAL, WALL_NRM = (0.0, 14.0), (-1.0, 0.0)  # the drop's wall insulator: the clubhouse end's wall at its westmost point (concept_v3.outline)
WALL_Z = 8.0                                     #   and its outward normal (local); its height over the floor (ribbons to 6.6, roof underside 8.6 + 1.2 at the ends)
SPAN_MAX, SAG_K, SAG_RANGE = 40.0, 0.0011, (0.25, 2.6)
LOT_CLEAR, LAMP_CLEAR, ARCH_CLEAR, DROP_IN = 2.5, 4.0, 3.0, 5.0     # (DROP_IN: the deck's 4.5 m + the wall's thickness)
SAG_MIN = {'lot': 5.5, 'bank': 4.0}             # the lowest wire over the paving (trucks) / over the grass banks
BANK_D = (4.0, 3.5, 5.0, 6.5, 8.0)               # how far out from the paving a bank pole stands (first that fits)
DROP_MAX, DROP_ANGLE = 42.0, 40.0                # the service drop: at most this long, within this many degrees of the wall's outward normal
RG = [(224, 142), (176, 97), (149, 71)]


def rot(yaw, v): c, s = math.cos(yaw), math.sin(yaw); return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]])
def yaw_along(d): return math.atan2(-d[0], d[1])              # an arm across the line: local y along d (world = R(yaw) local)
def gz(x, y): return float(GR.grade_z(x, y)) if SP.on_site(x, y) else float(GR.raw_z(x, y))


def street_template():
    """Rockstar's spans between the moved pole and its two kept neighbours (TEMPLATE only): [(kept end, moved end)]."""
    pos = np.array([float(v) for v in next(l for l in open(M / 'vanilla' / 'models.tsv') if l.startswith(TEMPLATE)).split('\t')[2:5]])
    r = ET.parse(O.XML / f'{TEMPLATE}.ydr.xml').getroot(); out = []
    for model in r.find('DrawableModelsHigh'):
        for g in model.find('Geometries'):
            V = np.array([[float(v) for v in l.split()[:3]] for l in g.find('VertexBuffer').find('Data').text.strip().splitlines()]) + pos
            for k in range(0, len(V), 22):                       # 11 points x 2 per span (the cable layout)
                a, b = V[k], V[k + 20]
                for kept in MOVED['kept']:
                    for p, q in ((a, b), (b, a)):
                        if math.dist(p[:2], kept) < 3.0 and math.dist(q[:2], MOVED['from']) < 3.0: out.append((p, q))
    return out


def club_wall():
    """the wall insulator: world position, yaw (its -y along the wall's outward normal: R(yaw) (0, -1) = n)."""
    x, y, z = SP.W(WALL_LOCAL); n = wall_normal()
    return np.array([x, y, SP.FLOOR_TOP + WALL_Z]), math.atan2(n[0], -n[1])


def wall_normal():
    """the drop wall's outward normal (world, unit)."""
    return rot(math.radians(SP.HEADING), (*WALL_NRM, 0.0))[:2]


def bank_poles(start, end):
    """poles on the lot's north bank from start towards end, at most SPAN_MAX apart (each the first BANK_D that fits)."""
    lot, site = Polygon(SP.LOT), Polygon(SP.SITE).buffer(-1.5)
    ring = LineString(lot.buffer(BANK_D[0]).exterior.coords)
    s0, s1, L = ring.project(Point(start)), ring.project(Point(end)), ring.length
    up = (s1 - s0) % L; dn = (s0 - s1) % L                       # the arc over the north (the higher mean y) of the two ways round
    arc = lambda s, n, sg: [ring.interpolate((s + sg * i * n_ / 60) % L) for i in range(61) for n_ in [n]]
    sg = 1 if np.mean([p.y for p in arc(s0, up, 1)]) > np.mean([p.y for p in arc(s0, dn, -1)]) else -1
    span = up if sg > 0 else dn

    def spot(s):
        """the bank pole for arc position s (first BANK_D out from the paving that is on the site), or None."""
        p = ring.interpolate((s0 + sg * s) % L); q = lot.exterior.interpolate(lot.exterior.project(p))
        v = np.array([p.x - q.x, p.y - q.y]); v /= np.linalg.norm(v)
        for d in BANK_D:
            c = Point(q.x + v[0] * d, q.y + v[1] * d)
            if site.contains(c) and lot.distance(c) >= LOT_CLEAR + 1.0: return c
        return None
    nrm = wall_normal()

    def can_drop(c):
        v = np.array([c.x - end[0], c.y - end[1]]); d = np.linalg.norm(v)
        return d <= DROP_MAX and math.degrees(math.acos(max(-1, min(1, v @ nrm / d)))) <= DROP_ANGLE
    out, s, prev = [], 0.0, Point(start)                          # walk: each pole the farthest fitting spot within SPAN_MAX, until
    while not can_drop(prev):                                     #   one stands off the wall within DROP_MAX (a fitting spot that can
        fit = []                                                  #   drop is taken first, the shortest drop: the window off the wall
        for k in np.arange(SPAN_MAX + 6.0, 4.0, -1.0):            #   is narrower than a span, so the farthest step can jump it)
            c = spot(s + k)
            if c is not None and c.distance(prev) <= SPAN_MAX and span_clear(prev, c): fit.append((k, c))
        if not fit: raise SystemExit(f'POWERLINE_FAIL no bank spot within {SPAN_MAX} m of {prev.x:.1f},{prev.y:.1f}')
        drops = [(math.dist((c.x, c.y), end), k, c) for k, c in fit if can_drop(c)]
        _, k, c = min(drops, key=lambda t: t[0]) if drops else (0, *fit[0])
        s += k; prev = c; out.append((c.x, c.y))
        assert s < span + SPAN_MAX, 'POWERLINE_FAIL the bank walk ran past the end'
    return out


def need(v): return SAG_MIN['lot' if SP.on_lot(v[0], v[1]) else 'bank']


def span_clear(p, q):
    """a span between bank poles at p and q keeps need() + 0.3 over the ground all along, for both conductors (ARM's offsets across)."""
    d = np.array([q.x - p.x, q.y - p.y]); d /= np.linalg.norm(d); side = np.array([d[1], -d[0], 0.0])
    for arm in ARM:
        a = np.array([p.x, p.y, gz(p.x, p.y) + arm[2]]) + side * arm[0]; b = np.array([q.x, q.y, gz(q.x, q.y) + arm[2]]) + side * arm[0]
        if any(v[2] - gz(v[0], v[1]) < need(v) + .3 for v in span_pts(a, b, 40)[0]): return False
    return True


def plan():
    """entities [(model, x, y, z, yaw deg)] and spans [(A, B, rg)] in world."""
    E, S = [], []
    tmpl = street_template()
    # the moved street pole: Rockstar's old yaw turned with the line's new direction
    fr, to = np.array(MOVED['from']), np.array(MOVED['to'])
    old = next(p for p in SP.poles() if math.dist(p[:2], fr) < .3)                     # (x, y, z, archetype, gone)
    yaw_t = old_yaw = math.radians(OLD_YAW); zf = old[2]; zt = gz(*to)               # the line's bearing past both spots is the same
    E.append((POLE, *to, zt, math.degrees(yaw_t)))
    for i, (kept, moved) in enumerate(tmpl):
        loc = rot(-old_yaw, moved - np.array([*fr, zf]))                                  # the insulator in the old pole's frame
        S.append((kept, np.array([*to, zt]) + rot(yaw_t, loc), RG[i % 3]))
    # the club line
    wall, wall_yaw = club_wall(); E.append((WALL, *wall, math.degrees(wall_yaw)))
    pts = [tuple(to)] + bank_poles(tuple(to), tuple(wall[:2]))
    last = np.array(pts[-1])
    yaws = []
    for i, p in enumerate(pts):
        d = (np.array(pts[i + 1]) - np.array(pts[i - 1])) if 0 < i < len(pts) - 1 else ((np.array(pts[1]) - p) if i == 0 else (wall[:2] - last))
        yaws.append(yaw_t if i == 0 else yaw_along(d))
    base = [np.array([*p, gz(*p)]) for p in pts]
    for p, yw in zip(pts[1:], yaws[1:]): E.append((POLE, *p, gz(*p), math.degrees(yw)))
    for i in range(len(pts) - 1):
        for c, arm in enumerate(ARM):
            a = base[i] + rot(yaws[i], arm); b = base[i + 1] + rot(yaws[i + 1], arm)
            S.append((a, b, RG[c]))
    S.append((base[-1] + rot(yaws[-1], ARM[0]), wall + rot(wall_yaw, WALL_ATTACH), RG[2]))
    return E, S


def span_pts(a, b, n=10):
    L = float(np.linalg.norm(b[:2] - a[:2])); sag = min(max(SAG_K * L * L, SAG_RANGE[0]), SAG_RANGE[1])
    t = np.linspace(0, 1, n + 1); P = a[None] + (b - a)[None] * t[:, None]; s = 4 * sag * t * (1 - t); P[:, 2] -= s
    D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]
    return P, D, s, t


def check(E, S):
    bad = []; lot = Polygon(SP.LOT); bld = Polygon(SP.derived()['building'])
    lanes = [Polygon(r) for r in LP.lanes().values()]; lamps = [(x, y) for _, x, y, _ in LP.lights()]
    arch = [np.array(SP.W(p)) for p in C.arch(120)]; wall = club_wall()[0]
    for m, x, y, z, _ in E:
        if m != POLE: continue
        if not SP.on_site(x, y) and math.dist((x, y), MOVED['to']) > .01: bad.append(f'pole {x:.1f},{y:.1f} off the site')   # (the moved
        #   street pole stands by the road, on Rockstar's ground)
        if lot.distance(Point(x, y)) < LOT_CLEAR: bad.append(f'pole {x:.1f},{y:.1f} {lot.distance(Point(x, y)):.1f} m from the paving')
        if any(l.contains(Point(x, y)) for l in lanes): bad.append(f'pole {x:.1f},{y:.1f} in a lane')
    for a, b, _ in S:
        P, _, _, _ = span_pts(a, b, 40)
        drop = np.linalg.norm(b - wall) < .5
        for p in P:
            g = gz(p[0], p[1])
            if p[2] - g < need(p) and not (drop and np.linalg.norm(p - b) < 8.0): bad.append(f'span {a[:2].round(1)}->{b[:2].round(1)} {p[2] - g:.1f} m over the ground at {p[0]:.1f},{p[1]:.1f}'); break
        for p in P:
            if bld.contains(Point(p[0], p[1])) and not (drop and np.linalg.norm(p[:2] - b[:2]) < DROP_IN): bad.append(f'span {a[:2].round(1)}->{b[:2].round(1)} over the club'); break
        ls = LineString([a[:2], b[:2]])
        for lx, ly in lamps:
            if ls.distance(Point(lx, ly)) < LAMP_CLEAR: bad.append(f'span {a[:2].round(1)}->{b[:2].round(1)} {ls.distance(Point(lx, ly)):.1f} m from the lamp at {lx},{ly}')
        da = min(np.linalg.norm(p - q) for p in P for q in arch)
        if da < ARCH_CLEAR: bad.append(f'span {a[:2].round(1)}->{b[:2].round(1)} {da:.1f} m from the arch')
    return bad


def drawable(name, a, b, rg, shader):
    P, D, s, t = span_pts(a, b); o = (a + b) / 2; P = P - o
    rows = []
    for p, d, sg, tt in zip(P, D, s, t):
        for u in (-0.03, 0.03):
            rows.append(f'       {p[0]:.5f} {p[1]:.5f} {p[2]:.5f}   {d[0]:.6f} {d[1]:.6f} {d[2]:.6f}   {rg[0]} {rg[1]} {round(255 * tt)} 255   {u} {sg:.5f}')
    idx = []
    for k in range(0, 20, 2): idx += [k, k + 1, k + 2, k + 2, k + 1, k + 3]
    lo, hi = P.min(0) - .1, P.max(0) + .1; c = (lo + hi) / 2; r = float(np.linalg.norm(hi - lo) / 2)
    return o, lo, hi, f"""<?xml version="1.0" encoding="UTF-8"?>
<Drawable>
 <Name>{name}</Name>
 <BoundingSphereCenter x="{c[0]:.5f}" y="{c[1]:.5f}" z="{c[2]:.5f}" />
 <BoundingSphereRadius value="{r:.5f}" />
 <BoundingBoxMin x="{lo[0]:.5f}" y="{lo[1]:.5f}" z="{lo[2]:.5f}" />
 <BoundingBoxMax x="{hi[0]:.5f}" y="{hi[1]:.5f}" z="{hi[2]:.5f}" />
 <LodDistHigh value="9998" />
 <LodDistMed value="9998" />
 <LodDistLow value="9998" />
 <LodDistVlow value="9998" />
 <FlagsHigh value="2" />
 <FlagsMed value="0" />
 <FlagsLow value="0" />
 <FlagsVlow value="0" />
{shader}
 <DrawableModelsHigh>
  <Item>
   <RenderMask value="255" />
   <Flags value="0" />
   <HasSkin value="0" />
   <BoneIndex value="0" />
   <Unknown1 value="0" />
   <Geometries>
    <Item>
     <ShaderIndex value="0" />
     <BoundingBoxMin x="{lo[0]:.5f}" y="{lo[1]:.5f}" z="{lo[2]:.5f}" />
     <BoundingBoxMax x="{hi[0]:.5f}" y="{hi[1]:.5f}" z="{hi[2]:.5f}" />
     <VertexBuffer>
      <Flags value="0" />
      <Layout type="GTAV1">
       <Position />
       <Normal />
       <Colour0 />
       <TexCoord0 />
      </Layout>
      <Data>
{chr(10).join(rows)}
      </Data>
     </VertexBuffer>
     <IndexBuffer>
      <Data>
       {' '.join(map(str, idx))}
      </Data>
     </IndexBuffer>
    </Item>
   </Geometries>
  </Item>
 </DrawableModelsHigh>
 <Lights />
</Drawable>
"""


def main():
    E, S = plan(); bad = check(E, S)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(16, 10)); ax.plot(*Polygon(SP.SITE).exterior.xy, color='goldenrod'); ax.plot(*Polygon(SP.LOT).exterior.xy, color='k', lw=.8)
    ax.fill(*Polygon(SP.derived()['building']).exterior.xy, color='tab:blue', alpha=.3)
    for _, x, y, _ in LP.lights(): ax.plot(x, y, '.', color='orange')
    for a, b, _ in S: ax.plot([a[0], b[0]], [a[1], b[1]], color='m', lw=.7)
    for m, x, y, z, _ in E: ax.plot(x, y, 'o' if m == POLE else 's', color='k', ms=5)
    for p in SP.poles(): ax.plot(p[0], p[1], 'x', color='r' if p[4] else 'g', ms=8)
    ax.set_aspect('equal'); ax.set_title('the club power line: new / moved poles (black), spans (magenta), kept (green x) / removed (red x) poles')
    fig.savefig(M / 'review' / 'powerline.png', dpi=90, bbox_inches='tight')
    if bad: print('\n'.join('POWERLINE_FAIL ' + b for b in bad)); sys.exit(1)
    src = (O.XML / f'{TEMPLATE}.ydr.xml').read_text(); shader = src[src.index(' <ShaderGroup>'):src.index(' </ShaderGroup>') + len(' </ShaderGroup>')]
    import shutil; shutil.rmtree(OUT, ignore_errors=True); XO.mkdir(parents=True)
    arch, ent = [], [[m, round(x, 3), round(y, 3), round(z, 3), round(h, 2), POLE_LOD] for m, x, y, z, h in E]
    for i, (a, b, rg) in enumerate(S):
        n = f'bb_pline_{i:02d}'; o, lo, hi, x = drawable(n, a, b, rg, shader)
        (XO / f'{n}.ydr.xml').write_text(x, encoding='utf-8')
        arch.append({'name': n, 'bb': [lo.round(3).tolist(), hi.round(3).tolist()], 'txd': TXD, 'lod': LOD_DIST}); ent.append([n, *o.round(3).tolist(), 0.0, LOD_DIST])
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(T / 'cw_import.ps1'), '-Xml', str(XO), '-Out', str(OUT)], capture_output=True, text=True)
    assert r.stdout.count('bytes') == len(S), r.stdout[-500:] + r.stderr[-500:]
    json.dump({'archetypes': arch, 'entities': ent}, open(OUT / 'powerline_info.json', 'w'), indent=1)
    print('POWERLINE_PASS', json.dumps({'poles': sum(1 for e in E if e[0] == POLE), 'spans': len(S),
          'lowest_over_ground': round(min(min(p[2] - gz(p[0], p[1]) for p in span_pts(a, b, 40)[0]) for a, b, _ in S[:-1]), 2)}))


if __name__ == '__main__': main()
