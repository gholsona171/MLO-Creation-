"""Does a car fit the drift track sideways? (Antonio, Nov 29 2026: "make sure it's large enough for a car".) Geometry only: a car's
whole rectangle held at a drift angle, nose into the turn, is swept along each line a driver can take - round a circle, switching
circles, round both and straight down the sides - against the tyre wall's inner face and the islands' kerbs.
For each car: the steepest angle that still has a line through with MARGIN to spare each side, and the room left at 35 degrees.
Whether the physics really holds that line is the rig's job (drift_rig.lua). Run: py -3 drift_fit.py"""
import math
from shapely.geometry import Polygon, Point, LineString
import drift_plan as DP

CARS = {'small coupe (futo)': (4.35, 1.85), 'muscle (dominator)': (4.95, 2.05), 'long sedan (buffalo)': (5.15, 2.10), 'pickup (sadler)': (6.1, 2.45)}
MARGIN = 0.40
WALL_IN = DP.R + DP.WALL - 0.45                                # the tyre wall's collision face (drift_track.py: blocks +-0.45)
OUT = LineString(DP.CIRCLES).buffer(WALL_IN, 64)
ISL = [Point(c).buffer(DP.ISLAND + 0.05, 48) for c in DP.CIRCLES]
FREE = OUT
for i in ISL: FREE = FREE.difference(i)


def car(x, y, h, L, W):
    c, s = math.cos(h), math.sin(h)
    return Polygon([(x + a * c - b * s, y + a * s + b * c) for a, b in ((L / 2, W / 2), (L / 2, -W / 2), (-L / 2, -W / 2), (-L / 2, W / 2))])


def room(line, beta, L, W):
    """least distance from the car to a wall / kerb along the line, drifting beta into each bend (negative: it hits)."""
    worst = 9.0; n = len(line); SIDE = [OUT.exterior] + [i.exterior for i in ISL]
    for k in range(2, n - 2, 2):
        (xa, ya), (x, y), (xb, yb) = line[k - 2], line[k], line[k + 2]
        h1, h2 = math.atan2(y - ya, x - xa), math.atan2(yb - y, xb - x); turn = (h2 - h1 + math.pi) % (2 * math.pi) - math.pi
        kap = turn / max(0.1, math.dist((xa, ya), (xb, yb)) / 2); f = max(-1.0, min(1.0, kap * 7.0))      # full angle from a 7 m bend down, none straight on
        p = car(x, y, (h1 + h2) / 2 + beta * f, L, W); g = min(p.distance(b) for b in SIDE)
        worst = min(worst, g if FREE.contains(p) else -p.difference(FREE).area)
    return worst


def lines():
    c = DP.CIRCLES[0]; out = {}
    for r10 in range(50, 95, 2):
        r = r10 / 10; out.setdefault('one circle', []).append([(c[0] + r * math.cos(t * math.pi / 60), c[1] + r * math.sin(t * math.pi / 60)) for t in range(126)])
        out.setdefault('round both', []).append(DP.path(r, 0.4))
        ys, yn = DP.CIRCLES[0][1], DP.CIRCLES[1][1]; d = yn - ys; a = math.acos(min(1.0, 2 * r / d))         # crossing: the inner tangent of the two circles
        t0 = math.pi / 2 - a
        p0 = [(DP.CX + r * math.cos(t), ys + r * math.sin(t)) for t in (t0 - math.pi * .9 + math.pi * .9 * k / 60 for k in range(61))]   # counter-clockwise up to the tangent point
        p1 = [(DP.CX + r * math.cos(t), yn + r * math.sin(t)) for t in (t0 + math.pi - math.pi * .9 * k / 60 for k in range(61))]        # then clockwise round the other
        st = [(p0[-1][0] + (p1[0][0] - p0[-1][0]) * k / 30, p0[-1][1] + (p1[0][1] - p0[-1][1]) * k / 30) for k in range(1, 30)]
        out.setdefault('switch circles', []).append(p0 + st + p1)
    return out


if __name__ == '__main__':
    LN = lines(); ok = True
    print(f'lane: {WALL_IN - DP.ISLAND:.2f} m from kerb to tyre wall; way in {2 * DP.ENTRY:.1f} m')
    for nm, (L, W) in CARS.items():
        row = []
        for what, ls in LN.items():
            best = 0
            for deg in range(0, 75, 5):
                if max(room(l, math.radians(deg), L, W) for l in ls) >= MARGIN: best = deg
                else: break
            at35 = max(room(l, math.radians(35), L, W) for l in ls); row.append(f'{what}: up to {best} deg, {at35:.2f} m each side at 35')
            if 'pickup' not in nm and best < 35: ok = False
        print(f'{nm:22s}', ' | '.join(row))
    print('DRIFT_FIT_PASS' if ok else 'DRIFT_FIT_TIGHT')
