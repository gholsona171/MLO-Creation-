"""The round end of Vinewood Park Dr's west arm (Antonio 2026-11-29 on the first try, a concrete fill over the corner: "It's not
circular, it looks messy, it looks jagged. Look in the game for a good example and copy it over"). Rockstar cut the arm square at
the Bowl's old entrance: its asphalt stops on a straight line from the end of Marlowe Dr's west curb (CURB_S) to the end of the
arm's north curb (CURB_N), with no curb across. The end is built the way Rockstar builds its own streets, out of this road's own
model (ch2_roadsb_42), and in the shape of a real dead-end street's round end (a curb that carries on and turns in one circle):
  * the curb face: Marlowe's west curb carried straight on along its own heading, then ONE circular arc (radius ~6.0 m, a 148 deg
    turn) tangent to both curbs: the circle of the two curb lines (tangent where both lines are equally far from where they meet,
    the rest of the longer side straight). No kink at either curb.
  * the curb: Rockstar's curb section measured off the two curbs it continues (a 15 cm face with a 2 cm round-over, a 28 cm top),
    im_kerbs03 on the same strip of the texture (v 0.799 face foot, 0.698 face top, 0.598 back) repeating every KERB_REPEAT m.
  * the gutter: Rockstar's GUTTER m strip (im_road_edge_001, u 0.5 -> 1.0 toward the curb) along the face.
  * the verge: behind the curb the grass rises to its top over BANK m (the site's own grass texture), as a street verge meets its
    curb (the curb's back stood 20 cm clear of the ground, a bare wall: rig, 2026-11-29).
  * the asphalt: the arm's own surface texture (im_road_019) on the arm's own texture mapping (fitted off its vertices by the cut,
    so the grain runs on across the seam), from the cut to the gutter, on the arm's height carried on: the drawn height and slope at
    the cut, the slope easing to level over EASE m (the arm climbs 14 % west; carried straight on it would stand 0.7 m up).
The lot keeps VERGE m of grass off the curb's back (site_outline.py less keep_off()); the grade within LOW_BAND m of the end sits
LIFT under the road (grade.py reads hold()). Geometry only: numpy + shapely, no site_plan (site_plan imports this).
Run: py -3 road_end.py  ->  ROAD_END_PASS {...}"""
import json, math, sys
import numpy as np
from pathlib import Path
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
T = Path(__file__).resolve().parent; M = T.parent
ROAD, ROAD_POS = 'ch2_roadsb_42', (961.4821, 464.813, 108.0782)        # the road model and its placement (cover.tsv)
CURB_S, CURB_S_DIR = (901.596, 522.434), (-0.472, 0.496)    # Marlowe Dr's west curb: its face foot's last vertex + last heading
CURB_N, CURB_N_DIR = (904.706, 535.354), (5.750, -1.475)    # the arm's north curb: its face foot's west end + heading east
FACE_H, ROUND_W, TOP_W = 0.15, 0.02, 0.28                   # the curb section (measured off both curbs, 2026-11-29)
KERB_V = (0.799, 0.698, 0.598)                              # im_kerbs03 v at the face foot, the face top, the back
KERB_REPEAT = 5.9                                           # m per texture repeat along the curb (both curbs: u 0 -> 1 in 5.8-6.0 m)
GUTTER, GUTTER_U = 0.5, (0.5, 0.999)                        # the gutter strip's width and its u from the road side to the curb
EASE = 4.0                                                  # the arm's slope eases to level this far past the cut (8 m left the far curb 0.8 m up, over the lot)
STEP = 0.25                                                 # spacing along the curb
VERGE = 1.5                                                 # grass between the curb's back and the lot
LIFT = 0.05                                                 # the grade under the asphalt sits this far under it
BANK = 0.6                                                  # the grass slope behind the curb: from its top down to the ground over this
LOW_BAND = 1.5                                              # ground nodes this near the end lie under the road (> a 1 m cell's diagonal)


def _unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)


def circle():
    """the arc's centre, radius, and the straight lead (start, end) before it: the circle tangent to both curb lines."""
    S, N, h1, h2 = np.array(CURB_S), np.array(CURB_N), _unit(CURB_S_DIR), _unit(CURB_N_DIR)
    a, b = np.linalg.solve(np.c_[h1, h2], N - S)                # S + a h1 = N - b h2: where the two curb lines meet
    assert a > 0 and b > 0, 'the curb lines meet behind a curb end'
    turn = math.acos(float(np.clip(h1 @ h2, -1, 1))); t = min(a, b); R = t / math.tan(turn / 2)
    if a >= b: T1, lead = S + (a - t) * h1, (S, S + (a - t) * h1)
    else: raise NotImplementedError('the lead would be on the north curb')   # (not the case here: a 25.1 > b 21.0)
    C = T1 + R * np.array([h1[1], -h1[0]])                       # right of the heading: the road side
    return C, R, lead, math.degrees(turn)


def face():
    """the curb face's foot from CURB_S to CURB_N: (n, 2) points every ~STEP m, and the distance along it."""
    C, R, (P0, P1), _ = circle(); N = np.array(CURB_N)
    n = max(2, int(math.ceil(np.linalg.norm(P1 - P0) / STEP)))
    pts = [P0 + (P1 - P0) * k / n for k in range(n)]
    a0, a1 = math.atan2(*(P1 - C)[::-1]), math.atan2(*(N - C)[::-1])
    if a1 > a0: a1 -= 2 * math.pi                               # clockwise (a right turn)
    m = max(2, int(math.ceil(R * (a0 - a1) / STEP)))
    pts += [C + R * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(a0, a1, m + 1)]
    P = np.array(pts); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return P, s


def normals(P):
    """unit normals at each face point pointing OUT of the road (left of the direction of travel S -> N)."""
    d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    return np.c_[-d[:, 1], d[:, 0]]


def offset(o):
    """the face line moved o m out of the road (negative: into the road)."""
    P, _ = face(); return P + o * normals(P)


def paved():
    """everything the end covers on plan: the face line closed back across the cut, out to the curb's back."""
    P = np.r_[offset(TOP_W), offset(0)[::-1]]
    return unary_union([Polygon(np.r_[face()[0], [CURB_S]]).buffer(0), Polygon(P).buffer(0)])


def keep_off():
    """what the lot keeps clear of: the end and VERGE m of grass round the curb's back."""
    return Polygon(np.r_[offset(TOP_W + VERGE), [CURB_N], [CURB_S]]).buffer(0)


# ---- the road model (read lazily: site_plan only needs the plan above)
_R = {}
def road_geoms():
    """[(texture, P (n, 3) world, UV (n, 2) as stored, I (m, 3))] of the road model's high detail."""
    if 'g' not in _R:
        import xml.etree.ElementTree as ET
        r = ET.parse(M / 'site' / 'orphan_xml' / f'{ROAD}.ydr.xml').getroot(); pos = np.array(ROAD_POS)
        tex = [[p.findtext('Name') for p in s.find('Parameters') if p.get('type') == 'Texture'][0] for s in r.find('ShaderGroup').find('Shaders')]
        out = []
        for model in r.find('DrawableModelsHigh'):
            for g in model.find('Geometries'):
                D = np.array([[float(v) for v in l.split()] for l in g.find('VertexBuffer').find('Data').text.strip().splitlines()])
                lay = [c.tag for c in g.find('VertexBuffer').find('Layout')]; uv = 3 + 3 + 4 if lay[:4] == ['Position', 'Normal', 'Colour0', 'TexCoord0'] else None
                assert uv is not None, f'{ROAD}: unexpected vertex layout {lay}'
                out.append((tex[int(g.find('ShaderIndex').get('value'))].lower(), D[:, :3] + pos, D[:, uv:uv + 2],
                            np.array(g.find('IndexBuffer').find('Data').text.split(), int).reshape(-1, 3)))
        _R['g'] = out
    return _R['g']


def road_up():
    """the road model's up-facing triangles near the end: (n, 3, 3)."""
    if 'up' not in _R:
        t = np.concatenate([P[I] for _, P, _, I in road_geoms()])
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); up = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-9) > .3
        t = t[up]; near = (t[:, :, 0].max(1) > 890) & (t[:, :, 0].min(1) < 925) & (t[:, :, 1].max(1) > 505) & (t[:, :, 1].min(1) < 550)
        _R['up'] = t[near]
    return _R['up']


def road_poly():
    """the drawn road's plan near the end (one polygon)."""
    if 'poly' not in _R: _R['poly'] = unary_union([Polygon(t[:, :2]).buffer(1e-4) for t in road_up()]).buffer(0)
    return _R['poly']


def drawn(x, y):
    """the highest drawn road surface at (x, y), or None."""
    t = road_up(); A, V0, V1 = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    den = V0[:, 0] * V1[:, 1] - V1[:, 0] * V0[:, 1]; ok = np.abs(den) > 1e-9; den = np.where(ok, den, 1)
    dx, dy = x - A[:, 0], y - A[:, 1]; u = (dx * V1[:, 1] - V1[:, 0] * dy) / den; w = (V0[:, 0] * dy - dx * V0[:, 1]) / den
    m = ok & (u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6)
    return float((A[m, 2] + u[m] * V0[m, 2] + w[m] * V1[m, 2]).max()) if m.any() else None


def _cut():
    """the cut line S -> N, its unit direction and the unit normal pointing west (out of the drawn road)."""
    S, N = np.array(CURB_S), np.array(CURB_N); d = _unit(N - S); w = np.array([-d[1], d[0]])
    if w[0] > 0: w = -w
    return S, N, d, w


def surface(x, y):
    """the end's asphalt height at (x, y): the drawn road's height and slope at the cut carried on, easing level over EASE."""
    S, N, d, w = _cut(); p = np.array([x, y]); t = float(np.clip((p - S) @ d, 0, np.linalg.norm(N - S))); q = S + t * d
    z0 = drawn(*(q - 0.3 * w)); z2 = drawn(*(q - 2.3 * w))
    assert z0 is not None and z2 is not None, f'no drawn road inside the cut at {q}'
    g = (z0 - z2) / 2.0                                         # the rise per m going out of the road, just inside the cut
    e = min(max(0.0, float((p - q) @ w)), EASE)                 # how far past the cut
    return z0 + 0.3 * g + g * (e - e * e / (2 * EASE))


def asphalt_uv():
    """the arm's own asphalt mapping by the cut (the im_road_019 triangles within 4 m inside it). Rockstar mirrors it about the
    arm's centre line: u runs across the road and grows away from the centre line on both halves, v runs along. One plane
    (u, v) = (x, y, 1) @ coef per half, told apart by the sign of du/dy; the mirror line is where the two u's are equal, and on
    either side the larger u is that side's own. -> ([coef_south, coef_north], worst residual, triangles used)."""
    if 'uv' not in _R:
        S, N, d, w = _cut(); half = {1: ([], []), -1: ([], [])}
        for tex, P, UV, I in road_geoms():
            if tex != 'im_road_019': continue
            for t in I:
                c = P[t].mean(0)[:2]; e = float((c - S) @ w)
                if not (-4 < e < 0.5 and -1 < (c - S) @ d < np.linalg.norm(N - S) + 1): continue
                J = np.linalg.solve(P[t][1:, :2] - P[t][0, :2], UV[t][1:] - UV[t][0])
                side = 1 if J[1, 0] < 0 else -1                       # du/dy < 0: the south half
                half[side][0].extend(P[t][:, :2]); half[side][1].extend(UV[t])
        coefs, res, n = [], 0.0, 0
        for side in (1, -1):
            X = np.c_[np.array(half[side][0]), np.ones(len(half[side][0]))]; U = np.array(half[side][1])
            assert len(U) >= 9, 'too few asphalt vertices by the cut'
            c, *_ = np.linalg.lstsq(X, U, rcond=None); coefs.append(c); res = max(res, float(np.abs(X @ c - U).max())); n += len(U) // 3
        _R['uv'] = (coefs, res, n)
    return _R['uv']


def mirror_line():
    """the asphalt mapping's mirror line (u south = u north) as two points at x 880 and 920."""
    (cs, cn), _, _ = asphalt_uv(); a = cs[:, 0] - cn[:, 0]          # a[0] x + a[1] y + a[2] = 0
    x0, x1 = 880.0, 920.0
    return np.array([(x0, -(a[0] * x0 + a[2]) / a[1]), (x1, -(a[0] * x1 + a[2]) / a[1])])


def uv_asphalt(x, y):
    """the arm's asphalt (u, v) at (x, y): the larger-u half's own plane (continuous across the mirror line)."""
    (cs, cn), _, _ = asphalt_uv(); X = np.array([x, y, 1.0]); a, b = X @ cs, X @ cn
    return a if a[0] >= b[0] else b


def hold(X, Y):
    """the grade under the end: (mask, z) on the lattice nodes X, Y. Every node within LOW_BAND m of what the end covers (its
    asphalt, gutter and curb, and the drawn road beside its cut) lies LIFT under the road there, so no ground cell that reaches
    under the end can rise through it (the lattice is 1 m: holding only the nodes under the asphalt, and the next ones behind the
    curb at its top, left cells straddling the curb and the cut that rose through the asphalt in jagged patches: rig, 2026-11-29).
    Behind that band the grade settles freely (grade.py END_FREE): the curb's back shows over the grass as a street curb's does."""
    cover = paved(); near = cover.buffer(LOW_BAND); road = road_poly(); mask = np.zeros(X.shape, bool); Z = np.zeros(X.shape)
    x0, y0, x1, y1 = near.bounds
    for j, i in zip(*np.nonzero((X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1))):
        p = Point(X[j, i], Y[j, i])
        if not near.contains(p): continue
        z = surface(p.x, p.y)
        if road.contains(p):
            d = drawn(p.x, p.y); z = min(z, d) if d is not None else z
        Z[j, i] = z - LIFT; mask[j, i] = True
    return mask, Z


def main():
    C, R, lead, turn = circle(); P, s = face(); coef, res, n = asphalt_uv()
    zs = [surface(*p) for p in P]
    S, N, d, w = _cut(); seam = []                              # the asphalt against the drawn road just inside the cut
    for t in np.linspace(0.5, np.linalg.norm(N - S) - 0.5, 20):
        q = S + t * d; z = drawn(*(q - 0.05 * w))
        if z is not None: seam.append(surface(*q) - z)
    rep = {'centre': [round(float(v), 2) for v in C], 'radius': round(R, 2), 'turn_deg': round(turn, 1),
           'lead_m': round(float(np.linalg.norm(lead[1] - lead[0])), 2), 'curb_len': round(float(s[-1]), 2),
           'face_z': [round(min(zs), 2), round(max(zs), 2)], 'seam_dz': [round(min(seam), 3), round(max(seam), 3)],
           'uv_fit_resid': round(res, 3), 'uv_fit_pts': n}
    assert max(abs(v) for v in seam) < 0.03, f'the asphalt steps at the cut: {seam}'
    assert res < 0.05, f'the asphalt mapping is not one plane by the cut (residual {res:.3f})'
    print('ROAD_END_PASS', json.dumps(rep))


if __name__ == '__main__': main()
