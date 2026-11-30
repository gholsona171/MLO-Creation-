"""The estate's site outline, measured from the approved design (site_design.py) and Rockstar's ground (ground_scan.py):
  the boundary wall's polygon (site_design.WALL; its ends run into the rock, closed across the hill) grown MARGIN, the workshop's
  footprint grown SHOP_MARGIN (it is dug into the hill outside that line), and wherever the graded ground (survey/graded.npz) leaves
  the old ground outside the wall by more than BANK (a narrow bank) that ground grown BANK_GROW;
  minus everything within ROAD_CLEAR of a road's collision; closed / opened by ROUND so no finger is thinner than 2 x ROUND.
Rockstar's visitor car park outside the gate stays his (his model draws it, his collision carries it).
Run: py -3 site_outline.py      Output ../site_outline.json {site} + ../review/site_outline.png      SITE_OUTLINE_PASS"""
import json, sys
import numpy as np
from pathlib import Path
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T)); M = T.parent
# Rockstar's yard slab (ch1_09b_vineland01) ran on past our line here; its edge hung in the air once the winery's walls were gone
YARD = [[(-1940.0, 2039.0), (-1941.7, 2039.9), (-1940.0, 2047.1), (-1938.5, 2047.1), (-1938.5, 2039.0)],
        [(-1936.9, 2060.0), (-1935.6, 2065.5), (-1932.0, 2064.7), (-1931.0, 2063.0), (-1934.0, 2060.0)]]
YARD_GROW = 0.8
MARGIN, SHOP_MARGIN, BANK, BANK_GROW, ROAD_CLEAR, ROUND = 1.5, 2.5, 0.15, 1.5, 2.0, 1.0


def build():
    import site_design as D, shapely
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union
    W = Polygon(D.WALL); shop = D.poly_of(D.PIECES['shop'])
    g = np.load(M / 'survey' / 'graded.npz'); G, N, xs, ys = g['G'], g['N'], g['xs'], g['ys']; st = float(xs[1] - xs[0])
    core = unary_union([W.buffer(MARGIN), shop.buffer(SHOP_MARGIN, join_style=2), D.poly_of(D.PIECES['gate']).buffer(MARGIN, join_style=2), unary_union([shop, Polygon(D.WALL[-2:] + [(D.PIECES['shop']['c'])])]).convex_hull.buffer(MARGIN)])   # (+ the rock between the wall's west end and the workshop)
    X, Y = np.meshgrid(xs, ys)
    near = shapely.contains_xy(W.buffer(4.5), X, Y) & ~shapely.contains_xy(core, X, Y) & (np.abs(G - N) > BANK)
    bank = unary_union([shapely.box(x - st / 2, y - st / 2, x + st / 2, y + st / 2) for x, y in zip(X[near], Y[near])]).buffer(BANK_GROW) if near.any() else Polygon()
    R = np.load(M / 'site' / 'ground_raw.npz'); rs = float(R['road_step']); x0, y0 = (float(v) for v in R['box'][:2])
    j, i = np.nonzero(R['road']); ok = shapely.contains_xy(W.buffer(25), x0 + (i + .5) * rs, y0 + (j + .5) * rs)
    road = unary_union([shapely.box(x0 + a * rs, y0 + b * rs, x0 + (a + 1) * rs, y0 + (b + 1) * rs) for a, b in zip(i[ok], j[ok])])
    road = unary_union([p for p in road.geoms if p.area > 4.0])                     # (a pole's own collision is not a road)
    s = unary_union([core, bank] + [Polygon(y).buffer(YARD_GROW) for y in YARD]).difference(road.buffer(ROAD_CLEAR + 0.05))
    s = s.buffer(ROUND).buffer(-2 * ROUND).buffer(ROUND).difference(road.buffer(ROAD_CLEAR + 0.05))
    s = max(getattr(s, 'geoms', [s]), key=lambda p: p.area); s = Polygon(s.exterior).simplify(0.12)
    return orient(s, 1), road, W, shop


def main():
    s, road, W, shop = build()
    json.dump({'site': [[round(x, 3), round(y, 3)] for x, y in list(s.exterior.coords)[:-1]]}, open(M / 'site_outline.json', 'w'))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, site_design as D
    fig, ax = plt.subplots(figsize=(13, 12))
    for p in getattr(road, 'geoms', [road]): ax.fill(*p.exterior.xy, color='.7')
    ax.plot(*s.exterior.xy, 'r-', lw=2); ax.plot(*zip(*D.WALL), 'k-')
    for p in D.PIECES.values(): ax.fill(*D.poly_of(p).exterior.xy, alpha=.4)
    ax.set_aspect('equal'); ax.set_xlim(-1955, -1830); ax.set_ylim(1995, 2108); (M / 'review').mkdir(exist_ok=True); fig.savefig(M / 'review' / 'site_outline.png', dpi=70, bbox_inches='tight')
    print('SITE_OUTLINE_PASS', round(s.area), 'm2', len(s.exterior.coords) - 1, 'corners', round(s.distance(road), 2), 'm to the road')


if __name__ == '__main__': main()
