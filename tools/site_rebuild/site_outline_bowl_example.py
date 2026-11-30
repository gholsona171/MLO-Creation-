"""How site_plan's LOT and SITE outlines were measured at the Vinewood Bowl (Antonio 2026-11-27: "I want my MLO placed in place of the
bowl ... you're gonna have to delete a lot of that because it won't look proper if that stuff is left behind"). Run once; its output
is pasted into site_plan.py as data, which then checks itself against the collision every build.
  LOT   the paved part: the Bowl's hollow (inside HOLLOW), less the grass BANK along the site's outline: the flat lot (grade.py's
        plane) meets the old ground round the site (the Bowl's rim up to 9 m above it, Marlowe Dr level with it) on a grass slope
        of BANK_SLOPE, so a cell stays paved only when it is at least |old ground at the nearest outline point - plane| / BANK_SLOPE
        + BANK_MIN m in from the outline; plus the driveway (DRIVE). The bank is cut into the hill OUTSIDE the hollow: the site is
        grown BANK_ROOM m round the hollow (3 m off the roads, east of the Executives mansion: x > MANSION_X, and CLIFF_PAD m short
        of any cliff in the old ground, slope > CLIFF: the outline never runs along a rock face), so the lot keeps its
        size ("make nothing smaller") and only the road side loses paving to its bank,
        plus CLUB_PAVE m round the club's roof (site.json + concept_v3: the club always stands on the paving). The strip along
        Marlowe Dr south of the driveway (SPUR) stays on the site, cleared and graded natural: paved it would be a dead end.
        The hollow: the ground (ground_scan.py 'low', the empty cells under the Bowl's own structures filled from the nearest
        ground) under Z_LOT, the part that holds SEED (the Bowl's front parking), kept ROAD_CLEAR (+ MARGIN) off every road's collision
        edge (Marlowe Dr loops round its east and south), opened / closed by SMOOTH m and with its holes filled (the Bowl's raised
        building pads are islands over Z_LOT inside it: they go, the lot is graded over them). Paved (ground.py blacktop).
  SITE  LOT plus the amphitheater: the seating rows are the only surface there (box primitives, nothing under them: ground_scan's
        empty cells inside BOWL), so when they go the ground under them is new. Those cells, grown by SEAT_PAD, join the site, clipped
        to the same ROAD_CLEAR. Graded (grade.py) and drawn as natural ground (ground.py), not paved.
  distance to a road edge = Euclidean distance from each 0.25 m sample to the nearest road sample (ground_scan.py's mask) minus half
  a sample, so the 3 m is kept from the outer edge of the road's collision.
  DRIVE the one way in and out (Marlowe Dr's west edge, east of the lot, the loop's south-east corner: lot_plan): the lot's blacktop
        WIDTH m wide (an in lane over an out lane) from the lot across the 3 m verge onto the road, ROAD_LAP m over the road's drawn
        gutter (asphalt_edge, traced per 0.25 m row: the edge is not straight), with a curb return of FLARE_R m each side (a
        quarter circle tangent to the road edge and the throat). It joins both outlines.
  MOUTH Marlowe Dr's edge open to the road from the drive's south flare to the round road end (mouth(); Antonio 2026-11-29: "your
        driveway ramp ... not done right", then "make this whole thing into a driveway"): trim.py takes Rockstar's curb out of it
        and the lot's blacktop runs flat onto the road's gutter.
  FRONT site_plan.FRONT: the lot runs right out to the road's collision edge (Antonio 2026-11-29: "There should be no grass. Let's just
        make it all the way open"), up to the drawn curb's back edge: Marlowe Dr's frontage from the spur to the road end, and
        Vinewood Park Dr's north verge from the curve to the line Antonio drew (trim.py cuts the Bowl planter away west of it).
  ORPHANS the ground outside the site that only removed models drew (orphan_ground.py; the Bowl's entrance drew the verge along
        Marlowe Dr): added to SITE after the lot is measured, so it is graded + drawn as our natural ground out to the sidewalk.
        Order: orphan_ground.py (on the previous outline) -> site_outline.py -> the build.
  ROAD END the lot's blacktop runs up to the round road end's curve (road_end.lot_reach: the ground between them, within
        road_end.REACH m of both, joins the lot; Antonio 2026-11-29: "Make it blacktop to curve. The grass is not necessary").
Run: py -3 site_outline.py      Output ../site_outline.json {lot, site, drive} (world x, y, counter-clockwise) + ../review/site_outline.png"""
import json, math
import numpy as np
from pathlib import Path
from scipy import ndimage
import shapely
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent)); import road_end as RE
M = Path(__file__).resolve().parents[1]
ROAD_CLEAR, MARGIN, SIMPLIFY, Z_LOT, SMOOTH, SEAT_PAD, CLUB_PAVE = 3.0, 0.35, 0.6, 130.0, 4.0, 4.0, 16.0
CLIFF, CLIFF_PAD = 1.5, 2.0
ORPHAN_JOIN, ORPHAN_FILL = 0.15, 2.0                                # orphan_ground pieces: grown to meet the outline; most a join may fill
BANK_SLOPE, BANK_MIN, BANK_ROOM, MANSION_X = 1.0, 1.0, 10.0, 563.0   # the bank: 1 up in 1 (Rockstar's own hillside cuts), >= 1 m of grass
SPUR = (840.0, 400.0, 910.0, 484.0)                         # x0, y0, x1, y1: not paved (south of the driveway's curb)
DRIVE = dict(name='in_out', yc=498.0, width=13.0, flare=4.0, road_lap=0.15, inner_x=884.0)   # yc: its centre line (world y);
#   inner_x: how far west the apron runs (into the lot, past its 3 m verge)
CURB_TEX = ('im_kerbs03', 'im_road_edge_002', 'im_roadmarkings')  # not the road's surface (asphalt_edge): the curb, the
#   gutter strip at its foot (0.6 m, nearly flat, textured like a curb; trim.py takes both out of the mouth), the paint
TUCK = 0.06                                                 # the frontage laps this far over the curb's back / the planter's cut edge (1 cm proud: grade.py)
MOUTH_BACK = 2.0                                            # the mouth: from this far behind the gutter's foot (over the whole curb)
WALLS, WALL_OUT = [[(872.41, 414.03), (875.15, 411.93), (876.86, 410.56), (877.08, 410.83), (875.37, 412.21), (872.9, 414.09)]], 0.15   # old walls the outline ran
#   down the middle of (the lay-by's end wall): whole, with this much round them, so no half of one is left (rig, 2026-11-30)
SEED = (760.0, 635.0)                                       # the Bowl's front parking, north-east of the stage (the stage's pad is over Z_LOT)
BOWL = (560.0, 905.0, 400.0, 720.0)                         # x0, x1, y0, y1: where the Bowl's own empty cells count as its seating
HOLLOW = [(560.0, 470.0), (840.0, 470.0), (840.0, 420.0), (905.0, 420.0), (905.0, 538.0), (940.0, 545.0), (940.0, 700.0),
          (905.0, 720.0), (560.0, 720.0)]                   # the Bowl's hollow: the valley falling away south of y 470 (to Marlowe
#   Dr's south loop) stays out; the strip along the road south-east of the hollow (x 840-905, y 420-470) stays in; north of where
#   Marlowe Dr turns east (y 536) the Bowl's open ground east of the hollow (to x 940, bushes only) comes in: room for the bank


def cells_poly(mask, xs, ys, st):
    """a cell mask -> one shapely (multi)polygon of its cells."""
    jj, ii = np.nonzero(mask)
    return unary_union([box(xs[i] - st / 2, ys[j] - st / 2, xs[i] + st / 2, ys[j] + st / 2) for j, i in zip(jj, ii)])


def outlines():
    G = np.load(M / 'site' / 'ground_raw.npz'); low = G['low']; x0, y0, st = (float(v) for v in G['box'][:3]); R = G['road']; rs = float(G['road_step'])
    xs = x0 + (np.arange(low.shape[1]) + .5) * st; ys = y0 + (np.arange(low.shape[0]) + .5) * st
    X, Y = np.meshgrid(xs, ys)
    hole = np.isnan(low)
    idx = ndimage.distance_transform_edt(hole, return_distances=False, return_indices=True); lf = low[tuple(idx)]
    D = ndimage.distance_transform_edt(~R) * rs - rs / 2                                   # road distance on the 0.25 m grid
    k = int(round(st / rs)); Dc = D[k // 2::k, k // 2::k][:low.shape[0], :low.shape[1]]   # ... sampled at the 1 m cell centres
    clear = Dc > ROAD_CLEAR + MARGIN
    lab, _ = ndimage.label((lf < Z_LOT) & clear)
    j, i = int((SEED[1] - y0) / st), int((SEED[0] - x0) / st); assert lab[j, i], 'the seed is not in the hollow'
    lot = ndimage.binary_fill_holes(lab == lab[j, i])
    seats = hole & (X > BOWL[0]) & (X < BOWL[1]) & (Y > BOWL[2]) & (Y < BOWL[3])
    seats = ndimage.binary_closing(seats, iterations=2)
    safe = cells_poly(clear, xs, ys, st)                                                   # (the road clearance as a polygon)
    def clean(P):
        if P.geom_type != 'Polygon': P = max(P.geoms, key=lambda g: g.area)
        return Polygon(P.exterior).simplify(SIMPLIFY, preserve_topology=True).buffer(-SIMPLIFY, join_style='mitre').simplify(0.05)
    L = clean(cells_poly(lot, xs, ys, st).intersection(Polygon(HOLLOW)).buffer(-SMOOTH).buffer(2 * SMOOTH).buffer(-SMOOTH).intersection(safe))
    Sx = clean(unary_union([L, cells_poly(seats, xs, ys, st).buffer(SEAT_PAD)]).buffer(-SMOOTH).buffer(2 * SMOOTH).buffer(-SMOOTH).intersection(safe))
    Sx = Sx.simplify(1.0).buffer(-1.0, join_style='mitre')            # (the 1 m cell steps out; never further out than measured)
    A = apron(R, rs, x0, y0)
    gy, gx = np.gradient(lf, st); cliff = cells_poly(ndimage.binary_dilation(np.hypot(gx, gy) > CLIFF, iterations=int(CLIFF_PAD)), xs, ys, st)
    room = L.buffer(BANK_ROOM).intersection(safe.buffer(-0.6)).intersection(box(MANSION_X, Sx.bounds[1] - 50, Sx.bounds[2] + 50, Sx.bounds[3] + 50))
    room = room.difference(cliff.difference(Sx))                         # (the hollow's own cliffs - the Bowl's raised pads - go anyway)
    Sx = unary_union([Sx, room, L.buffer(0.05, join_style='mitre'), A.buffer(0.05, join_style='mitre')])   # the site round the hollow + driveway
    Sx = Polygon(Sx.exterior if Sx.geom_type == 'Polygon' else max(Sx.geoms, key=lambda g: g.area).exterior)
    core = L.intersection(cells_poly(paveable(Sx, lf, xs, ys, R, rs, x0, y0), xs, ys, st)).difference(box(*SPUR))
    F = front(R, rs, x0, y0); K = paved_mouth(); Sx = unary_union([Sx, F, K]); Sx = Polygon(Sx.exterior if Sx.geom_type == 'Polygon' else max(Sx.geoms, key=lambda g: g.area).exterior)
    Sx = with_orphans(Sx, road_cells(R, rs, x0, y0, Sx.bounds))           # (after the bank: the verge strips stay grass, the lot keeps its size)
    Sx = unary_union([Sx] + [Polygon(w).buffer(WALL_OUT, join_style='mitre').difference(road_cells(R, rs, x0, y0, Sx.bounds)) for w in WALLS])
    Sx = Polygon(Sx.exterior if Sx.geom_type == 'Polygon' else max(Sx.geoms, key=lambda g: g.area).exterior)
    reg = box(890.0, 470.0, 918.0, 490.0)                                # the hairline gaps along the kept curb at the south end
    road = unary_union([Polygon(q[:, :2]).buffer(1e-3) for q in road_top() if reg.contains(Point(*q[:, :2].mean(0)))] + [RE.paved()])
    cov = unary_union([Sx, road]); gap = cov.buffer(0.4).buffer(-0.4).difference(cov).intersection(reg)
    Sx = unary_union([Sx] + [g.buffer(TUCK) for g in getattr(gap, 'geoms', [gap]) if g.geom_type == 'Polygon' and g.distance(Sx) < 0.01 and g.centroid.x < 909])
    Sx = Polygon(Sx.exterior if Sx.geom_type == 'Polygon' else max(Sx.geoms, key=lambda g: g.area).exterior)
    core = core.buffer(-SMOOTH).buffer(SMOOTH)                                                       # the hollow less the bank, the spur
    core = max(core.geoms, key=lambda g: g.area) if core.geom_type != 'Polygon' else core
    club = club_roof().buffer(CLUB_PAVE).intersection(L)
    L = unary_union([core, club, A]).buffer(1.0).buffer(-1.0).intersection(Sx.buffer(-0.05)).simplify(0.05)   # + the club, the driveway
    L = unary_union([L, F.intersection(Sx.buffer(-0.05)), K]).simplify(0.05)   # + the frontage out to the curb, the mouth onto the gutter
    import site_plan as SP
    nook = box(906.0, 536.0, max(q[0] for q in SP.FRONT), 548.0)          # the saw teeth between the frontage and the old verge's edge
    L = unary_union([L, L.buffer(2.0).buffer(-2.0).intersection(nook).intersection(Sx.buffer(-0.05))])
    L = RE.lot_reach(L, Sx.buffer(-0.05))                               # the round road end: blacktop up to its curve
    L = Polygon(L.exterior if L.geom_type == 'Polygon' else max(L.geoms, key=lambda g: g.area).exterior)
    return [shapely.geometry.polygon.orient(P, 1.0) for P in (L, Sx)], (lf, xs, ys, R, rs, x0, y0)


def front(R, rs, x0, y0):
    """site_plan.FRONT less the drawn road (every up-facing face of the road model: asphalt, gutter, the curb's top) and the round road
    end, so the blacktop laps TUCK over the curb's back edge (meeting it exactly left hairline sky gaps, r22; under it, r23, too: the
    curb and the grass have no back face). Less the road's 0.25 m collision cells it ran in stairs, and with the
    planter's grass gone from under them the stairs showed sky behind the curb (rig, 2026-11-29)."""
    import site_plan as SP
    P = Polygon(SP.FRONT); x0_, y0_, x1_, y1_ = P.bounds; P = unary_union([P, box(x1_ - 0.5, 531.0, x1_ + TUCK, 536.4)])
    tri = [Polygon(t[:, :2]) for t in road_top() if x0_ - 2 < t[:, 0].mean() < x1_ + 2 and y0_ - 2 < t[:, 1].mean() < y1_ + 2]
    road = unary_union([t.buffer(1e-3) for t in tri if t.area > 1e-6])
    end = RE.paved(); F = P.difference(unary_union([road.buffer(-TUCK), road.intersection(end.buffer(0.3))])).difference(end)   # (no tuck along the round end's cut)
    return max(F.geoms, key=lambda g: g.area) if F.geom_type != 'Polygon' else F


def road_top():
    """the road model's up-facing triangles (n, 3, 3), world."""
    t = np.concatenate([P[I] for _, P, _, I in RE.road_geoms()]); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    return t[n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-9) > .3]


_ASPH = {}
def asphalt_edge(y):
    """Marlowe Dr's drawn surface's west edge (world x) at world y: the road model's asphalt and gutter (the gutter widens to 1.6 m
    round a drain at y 503, so the asphalt's own edge would kink there) less its curb, the gutter strip at the curb's foot and the markings."""
    if 'u' not in _ASPH:
        tri = [Polygon(P[t][:, :2]) for tex, P, _, I in RE.road_geoms() if not tex.startswith(CURB_TEX) for t in I
               if 895 < P[t][:, 0].mean() < 918 and 478 < P[t][:, 1].mean() < 526]
        _ASPH['u'] = unary_union([t.buffer(1e-3) for t in tri if t.area > 1e-6])
    seg = _ASPH['u'].intersection(box(895.0, y - 1e-3, 918.0, y + 1e-3))
    assert not seg.is_empty, f'no drawn asphalt east of the lot at y {y}'
    return float(seg.bounds[0])


def _height(tri, x, y):
    """the highest of the triangles (n, 3, 3) at (x, y), or None."""
    A, U, V = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]; den = U[:, 0] * V[:, 1] - V[:, 0] * U[:, 1]
    ok = np.abs(den) > 1e-9; den = np.where(ok, den, 1); dx, dy = x - A[:, 0], y - A[:, 1]
    u = (dx * V[:, 1] - V[:, 0] * dy) / den; w = (U[:, 0] * dy - dx * U[:, 1]) / den
    hit = ok & (u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6)
    return float((A[:, 2] + u * U[:, 2] + w * V[:, 2])[hit].max()) if hit.any() else None


def trimmed():
    """the plan of the road faces trim.py deletes (CURB_TEX curb + gutter strip, by centre, in the mouth grown 0.6): whole faces, so it
    runs past the mouth's ends; the lot must cover all of it (bare, it showed sky: rig, 2026-11-29)."""
    Mo = mouth().buffer(0.6); out = []
    for tex, P, _, I in RE.road_geoms():
        if not tex.startswith(CURB_TEX[:2]): continue
        for t in P[I]:
            q = Polygon(t[:, :2])
            if q.area > 1e-6 and (Mo.contains(Point(*t[:, :2].mean(0))) or math.dist(t[:, :2].mean(0), RE.CUT_S) <= RE.END_TRIM_R): out.append(q.buffer(1e-3))
    return unary_union(out)


def street_rows():
    """[(x, y)]: the street edge (asphalt_edge) per 0.25 m row over everything trimmed()."""
    b = trimmed().bounds; out = []
    for y in np.arange(b[1], b[3], 0.25):
        try: out.append((asphalt_edge(y), float(y)))
        except AssertionError: pass
    return out


def paved_mouth():
    """the lot over the mouth: a strip as mouth()'s along street_rows(), plus trimmed()."""
    lap = DRIVE['road_lap']; rows = street_rows()
    K = Polygon([(x + lap, y) for x, y in rows] + [(x - MOUTH_BACK, y) for x, y in rows[::-1]]).buffer(0)
    return unary_union([K, trimmed()]).buffer(0.05).buffer(-0.05).difference(RE.paved())


PLANTER, PLANTER_POS = 'ch2_04_vbsign02', (974.8702, 523.4028, 108.2985)        # (models.tsv)
def planter_edge():
    """[(x, y, z)] along the planter's cut line (site_plan.FRONT's east side): its own drawn ground there (no wall, no hedge)."""
    import site_plan as SP, xml.etree.ElementTree as ET
    r = ET.parse(M / 'site' / 'orphan_xml' / f'{PLANTER}.ydr.xml').getroot(); tri = []
    tex = [([p.findtext('Name') for p in s.find('Parameters') if p.get('type') == 'Texture'] or [''])[0].lower() for s in r.find('ShaderGroup').find('Shaders')]
    for model in r.find('DrawableModelsHigh'):
        for g in model.find('Geometries'):
            if any(k in tex[int(g.find('ShaderIndex').get('value'))] for k in ('wall', 'conct', 'hedge')): continue
            P = np.array([[float(v) for v in l.split()[:3]] for l in g.find('VertexBuffer').find('Data').text.strip().splitlines()]) + np.array(PLANTER_POS)
            tri.append(P[np.array(g.find('IndexBuffer').find('Data').text.split(), int).reshape(-1, 3)])
    t = np.concatenate(tri); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); t = t[n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-9) > .3]
    x = max(q[0] for q in SP.FRONT); out = [(x, float(y), _height(t, x + 0.03, y)) for y in np.arange(532.0, 546.0, 0.25)]
    return [q for q in out if q[2] is not None]


def street(F, K, S):
    """[(x, y, z)] every ~0.25 m where the blacktop meets the street, z = the DRAWN road there: along the mouth K its asphalt / gutter
    (asphalt_edge, less the curb), along the rest of the frontage F the curb's back edge (the whole road). grade.py holds the ground
    to it: on the plane / the collision's heights the blacktop ran 0.20 m over to 0.12 m under the gutter (measured 2026-11-29)."""
    nz = lambda t: (lambda n: n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-9) > .3)(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))
    flat = np.concatenate([P[I] for tex, P, _, I in RE.road_geoms() if not tex.startswith(CURB_TEX)]); flat = flat[nz(flat)]; top = road_top(); out = []
    for x, y in street_rows():
        z = _height(flat, x + 0.03, y)
        if z is not None: out.append((x, y, z))
    out += planter_edge()
    Kb, end = K.buffer(0.3), RE.paved().buffer(1.2)                       # (the round end sits lower than the curb beside it: not held there)
    south = box(900.0, 474.0, 910.0, 484.5)                              # (and the grass behind the kept curb south of the frontage)
    pts = [F.exterior.interpolate(d) for d in np.arange(0, F.exterior.length, 0.25)]
    pts += [q for q in (S.exterior.interpolate(d) for d in np.arange(0, S.exterior.length, 0.25)) if south.contains(q)]
    for p in pts:
        if Kb.contains(p) or end.contains(p): continue
        z = [h for h in (_height(top, p.x + 0.03 * math.cos(a), p.y + 0.03 * math.sin(a)) for a in np.arange(0, 2 * math.pi, math.pi / 4)) if h is not None]
        if z: out.append((p.x, p.y, max(z)))
    return [tuple(round(float(v), 3) for v in q) for q in out]


def mouth():
    """Marlowe Dr's edge open to the road, from the drive's south flare to the round road end (Antonio 2026-11-29: "make this whole
    thing into a driveway"): a strip from MOUTH_BACK m behind the gutter's foot (asphalt_edge) to ROAD_LAP over it, traced per 0.25 m
    row; trim.py takes the curb out of it, the lot covers it."""
    D = DRIVE; ys = np.arange(D['yc'] - D['width'] / 2 - D['flare'], RE.CUT_S[1] - 0.2, 0.25)
    side = [(asphalt_edge(y) + D['road_lap'], y) for y in ys]
    return Polygon(side + [(x - D['road_lap'] - MOUTH_BACK, y) for x, y in side[::-1]]).buffer(0)


def road_cells(R, rs, x0, y0, b, pad=20.0):
    """the road's collision cells (ground_scan's 0.25 m mask) near the box b as one polygon."""
    j, i = np.nonzero(R); x = x0 + i * rs; y = y0 + j * rs; k = (x > b[0] - pad) & (x < b[2] + pad) & (y > b[1] - pad) & (y < b[3] + pad)
    return unary_union([box(a, c, a + rs, c + rs) for a, c in zip(x[k], y[k])])


def with_orphans(Sx, road):
    """the site + the ground only removed models drew (orphan_ground.py: ../site/orphan_ground.json), so ours is drawn there instead of
    sky (Antonio 2026-11-28: our ground out to the road). Each piece touches the outline (grown ORPHAN_JOIN to close the seam); a piece
    that does not is an error. Filling the joined outline must not swallow more than ORPHAN_FILL m2 that is neither."""
    f = M / 'site' / 'orphan_ground.json'
    if not f.exists(): return Sx
    P = [Polygon(p) for p in json.load(open(f))['pieces']]
    P = [p.union(p.buffer(ORPHAN_JOIN, join_style='mitre').intersection(Sx.buffer(ORPHAN_JOIN))).difference(road) for p in P]   # (grown only
    #   into the seam, never onto the road)
    for p in P: assert p.intersects(Sx), f'orphan piece at {[round(v) for v in p.bounds]} does not touch the site'
    U = unary_union([Sx] + P); U = max(U.geoms, key=lambda g: g.area) if U.geom_type != 'Polygon' else U
    F = Polygon(U.exterior); assert F.area - U.area <= ORPHAN_FILL, f'orphan join fills {F.area - U.area:.1f} m2'
    F = F.difference(road.difference(Sx)); F = max(F.geoms, key=lambda g: g.area) if F.geom_type != 'Polygon' else F   # (a filled notch)
    F = Polygon(F.exterior)
    print('SITE_OUTLINE orphans: %d pieces, +%.0f m2' % (len(P), F.area - Sx.area))
    return F


def paveable(Sx, lf, xs, ys, R, rs, x0, y0):
    """the 1 m cells far enough in from the site's outline for the bank: distance to the outline >= |old ground just outside the
    nearest outline point - the lot's plane there| / BANK_SLOPE + BANK_MIN."""
    import sys; sys.path.insert(0, str(M / 'tools')); import grade as GR, site_plan as SP
    X, Y = np.meshgrid(xs, ys); site = shapely.contains_xy(Sx, X, Y)
    d, idx = ndimage.distance_transform_edt(site, return_indices=True)        # (to the nearest cell outside the site, and which)
    out_z = lf[tuple(idx)]
    road_x = road_edge(R, rs, x0, y0, DRIVE['yc']); j, i = int(DRIVE['yc'] - ys[0] + .5), int(road_x + .5 - xs[0] + .5)
    pz = GR.plane(X, Y, SP.ORIGIN, SP.HEADING, SP.PAD_Z, (road_x, DRIVE['yc']), float(lf[j, i]))
    return site & (d - 0.5 >= np.abs(out_z - pz) / BANK_SLOPE + BANK_MIN)


def club_roof():
    """the club's roof outline (world): concept_v3's plan grown by its overhang, placed by ../site.json."""
    import sys; sys.path.insert(0, str(M / 'tools')); import concept_v3 as C
    S = json.load(open(M / 'site.json')); h = math.radians(S['heading']); c, s = math.cos(h), math.sin(h)
    return Polygon([(S['x'] + c * u - s * v, S['y'] + s * u + c * v) for u, v in C.grown(*C.OVERHANG, n=192)])


def road_edge(R, rs, x0, y0, y):
    """Marlowe Dr's west collision edge (world x) at world y: the first road sample east of the lot in that 0.25 m row."""
    j = int((y - y0) / rs); xs = x0 + rs * (np.nonzero(R[j])[0] + .5); xs = xs[(xs > 880) & (xs < 960)]
    assert len(xs), f'no road east of the lot at y {y}'
    return float(xs.min() - rs / 2)


def apron(R, rs, x0, y0, n=12):
    """the driveway's outline (counter-clockwise): the road side on the traced asphalt edge plus road_lap (south -> north), the north
    curb return (from the road edge round to the throat's north side, FLARE_R in), the throat west to inner_x and back, the south
    curb return. A curb return's point at offset o past the throat's side lies u = R - sqrt(R^2 - (R - o)^2) in from the road edge."""
    D = DRIVE; h, Rf = D['width'] / 2, D['flare']; e = lambda y: asphalt_edge(y) + D['road_lap']
    u = lambda o: Rf - math.sqrt(max(0.0, Rf * Rf - (Rf - o) ** 2))
    side = [(e(y), y) for y in np.arange(D['yc'] - h - Rf, D['yc'] + h + Rf + 1e-6, 0.25)]
    north = [(e(D['yc'] + h + o) - u(o), D['yc'] + h + o) for o in np.linspace(Rf, 0, n + 1)[1:]]
    south = [(e(D['yc'] - h - o) - u(o), D['yc'] - h - o) for o in np.linspace(0, Rf, n + 1)[:-1]]
    return Polygon(side + north + [(D['inner_x'], D['yc'] + h), (D['inner_x'], D['yc'] - h)] + south).buffer(0)


def main():
    (L, S), (lf, xs, ys, R, rs, x0, y0) = outlines()
    assert S.contains(L.buffer(-0.1)), 'LOT inside SITE'
    out = {'drive': dict(DRIVE, road_x=round(asphalt_edge(DRIVE['yc']), 2))}           # (+ the asphalt's edge on its centre line)
    out['street'] = street(front(R, rs, x0, y0), paved_mouth(), S)                              # (the drawn road's height along the lot's street edge)
    out['walls'] = [[tuple(round(v, 2) for v in q) for q in list(Polygon(w).buffer(WALL_OUT, join_style='mitre').exterior.coords)[:-1]] for w in WALLS]   # (old walls taken whole)
    out['mouth'] = [(round(x, 2), round(y, 2)) for x, y in list(mouth().simplify(0.02).exterior.coords)[:-1]]
    for name, P in (('lot', L), ('site', S)):
        pts = [(round(x, 2), round(y, 2)) for x, y in list(P.simplify(0.02).exterior.coords)[:-1]]
        out[name] = [q for k, q in enumerate(pts) if q != pts[k - 1]]                 # (no zero-length edge after rounding)
        print('SITE_OUTLINE %s: vertices %d, area %.0f m2, bounds %s' % (name, len(out[name]), P.area, [round(v, 1) for v in P.bounds]))
    json.dump(out, open(M / 'site_outline.json', 'w'), indent=0)
    fig, ax = plt.subplots(figsize=(11, 9))
    ax.imshow(lf, origin='lower', extent=[xs[0] - .5, xs[-1] + .5, ys[0] - .5, ys[-1] + .5], cmap='terrain', vmin=95, vmax=200)
    rx = x0 + (np.arange(R.shape[1]) + .5) * rs; ry = y0 + (np.arange(R.shape[0]) + .5) * rs
    ax.contour(rx[::4], ry[::4], R[::4, ::4].astype(float), levels=[.5], colors='k')
    ax.plot(*S.exterior.xy, 'r-', lw=2, label='SITE (graded) %.0f m2' % S.area); ax.plot(*L.exterior.xy, 'm-', lw=2, label='LOT (paved) %.0f m2' % L.area)
    ax.legend(); ax.set_title('Block Boyz at the Vinewood Bowl: site outlines'); fig.savefig(M / 'review' / 'site_outline.png', dpi=80, bbox_inches='tight')


if __name__ == '__main__': main()
