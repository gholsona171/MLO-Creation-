"""The drift track's plan (the client's markup of Nov 29 2026 + Antonio's pick B, review/round14/drift_east_B.png): two drift circles in
the east strip between the shop's bays and the impound pen, the whole middle between them one open intersection (switch circles, keep
circling, or run straight down either side). World metres. Pure Python (Blender's and py -3 both read it).
  path(r)    the stadium round both circles at radius r, counter-clockwise, closed
  tyres()    (x, y, heading) of each tyre-wall piece (prop_tyre_wall_01, PIECE long) round it, the way in / out on the west left open
  cones()    (x, y) on the two islands
  marks()    tyre-mark polylines (car paths: both circles, the crossings, the straights; drift_track.py lays two wheel marks along each)
  arrows()   the intersection's direction arrows for parking_plan.paint()
check() holds the plan inside the client's strip, clear of the fence, the lamp post and the pen. Run: py -3 drift_plan.py"""
import math, random

CX, R, ISLAND = 2422.75, 10.6, 3.4                  # circles' centre x, the track's edge radius, the islands' radius
CIRCLES = [(CX, 3077.6), (CX, 3108.4)]              # south, north
MY = (CIRCLES[0][1] + CIRCLES[1][1]) / 2
ENTRY = 3.5                                         # half the way in / out on the west side, at the intersection
WALL, PIECE, HALF_T = 1.0, 3.36, 0.55               # tyre wall: centre outside the edge, piece length, half thickness
STRIP = (2410.6, 3065.4, 2435.0, 3120.6)            # the client's purple / green lines; the fence line is x 2435.2
LAMP, PEN_Y = (2409.3, 3070.7), 3121.5
LANE_MIN = 7.0


def path(r, step=0.5):
    (x, ys), (_, yn) = CIRCLES; pts = []
    n = max(8, int(math.pi * r / step)); m = max(2, int((yn - ys) / step))
    pts += [(x + r, ys + (yn - ys) * k / m) for k in range(m)]                                          # east side, north
    pts += [(x + r * math.cos(math.pi * k / n), yn + r * math.sin(math.pi * k / n)) for k in range(n)]  # round the north end
    pts += [(x - r, yn - (yn - ys) * k / m) for k in range(m)]                                          # west side, south
    pts += [(x - r * math.cos(math.pi * k / n), ys - r * math.sin(math.pi * k / n)) for k in range(n)]  # round the south end
    return pts + [pts[0]]


def open_path(r):
    """path(r) without the way in / out, as one open run: from its south side round the south, east and north to its north side."""
    p = path(r)[:-1]; i = min(range(len(p)), key=lambda k: math.dist(p[k], (CX - r, MY)))
    run = p[i:] + p[:i]
    run = [q for q in run if not (q[0] < CX - r + 0.01 and abs(q[1] - MY) < ENTRY)]
    return [(CX - r, MY - ENTRY)] + run + [(CX - r, MY + ENTRY)]


def walk(line, s):
    """the point at distance s along line."""
    for a, b in zip(line, line[1:]):
        d = math.dist(a, b)
        if s <= d: t = s / d if d else 0.0; return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        s -= d
    return line[-1]


def length(line): return sum(math.dist(a, b) for a, b in zip(line, line[1:]))


def tyres():
    line = open_path(R + WALL); L = length(line); n = int(L // PIECE); g = L / n; out = []
    for k in range(n):
        a, b = walk(line, k * g), walk(line, (k + 1) * g)
        out.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))
    return out


def cones():
    return [(c[0] + 2.2 * math.cos(k * math.pi / 3), c[1] + 2.2 * math.sin(k * math.pi / 3)) for c in CIRCLES for k in range(6)]


def marks():
    rnd = random.Random(14); out = []
    arc = lambda c, r, a0, a1: [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in
                                (math.radians(a0 + (a1 - a0) * k / 40) for k in range(41))]
    for c in CIRCLES:
        for _ in range(9): a0 = rnd.uniform(0, 360); out.append(arc(c, rnd.uniform(5.2, 8.4), a0, a0 + rnd.uniform(150, 330)))
    for _ in range(7):                                                # switching circles: an S across the middle, either way
        s, w, t = rnd.choice((-1, 1)), rnd.uniform(5.6, 7.6), rnd.uniform(-1.0, 1.0)
        out.append([(CX + t + s * w * math.cos(math.pi * k / 40), MY - 12 + 24 * k / 40) for k in range(41)])
    for s in (-1, 1):                                                 # straight on down a side
        for _ in range(2): w = rnd.uniform(5.8, 8.0); out.append([(CX + s * w, MY - 10 + 20 * k / 20 + rnd.uniform(-.02, .02)) for k in range(21)])
    return out


def arrows():
    d = math.degrees(math.atan2(10, 11))
    return [('arrow', CX - 5.5, MY - 5, d, 2.6), ('arrow', CX + 5.5, MY - 5, 180 - d, 2.6), ('arrow', CX + 5.5, MY + 5, 180 + d, 2.6),
            ('arrow', CX - 5.5, MY + 5, -d, 2.6), ('arrow', CX - 8.4, MY, -90.0, 2.6), ('arrow', CX + 8.4, MY, 90.0, 2.6)]


def check():
    bad = []; t = tyres()
    for x, y, h in t:
        a = math.radians(h); ux, uy = math.cos(a), math.sin(a)
        for s, n in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            qx, qy = x + ux * s * PIECE / 2 - uy * n * HALF_T, y + uy * s * PIECE / 2 + ux * n * HALF_T
            if not (STRIP[0] <= qx <= STRIP[2] and STRIP[1] <= qy <= STRIP[3]): bad.append(f'tyres out of the strip ({qx:.2f}, {qy:.2f})')
            if math.dist((qx, qy), LAMP) < 0.8: bad.append('tyres at the lamp post')
            if qx < CX and abs(qy - MY) < ENTRY - 0.6: bad.append(f'tyres in the way in ({qx:.2f}, {qy:.2f})')
    for (xa, ya, _), (xb, yb, _) in zip(t, t[1:]):
        if abs(math.dist((xa, ya), (xb, yb)) - PIECE) > 0.12: bad.append(f'tyre pieces {math.dist((xa, ya), (xb, yb)):.2f} m apart')
    if R - ISLAND < LANE_MIN: bad.append('lane too narrow')
    for m in marks():
        for x, y in m:
            cy = min(max(y, CIRCLES[0][1]), CIRCLES[1][1])
            if math.dist((x, y), (CX, cy)) > R - 0.9: bad.append(f'a tyre mark off the track ({x:.1f}, {y:.1f})'); break
            if min(math.dist((x, y), c) for c in CIRCLES) < ISLAND + 0.9: bad.append(f'a tyre mark over an island ({x:.1f}, {y:.1f})'); break
    return bad


if __name__ == '__main__':
    b = check(); print('DRIFT_PLAN_FAIL' if b else 'DRIFT_PLAN_PASS', b or {'tyre pieces': len(tyres()), 'cones': len(cones()), 'marks': len(marks())})
