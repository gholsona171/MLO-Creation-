"""The JG Customs logo (reference/jg_customs_logo.png, the client's own) for the two 3D signs: its opaque silhouette (the letters inside their black
outline, counters cut through where they are really open) and the picture for the front, on black, 2048 x 1024.
-> site/logo/logo.json (outlines for a 1 m wide logo: x from the centre, z from the lowest point, u, v), site/logo/logo_front.png
Run: py logo_trace.py     LOGO_PASS"""
import json
import cv2
import numpy as np
from pathlib import Path
from scipy import ndimage as nd
from shapely.geometry import Polygon
from shapely.ops import unary_union
M = Path(__file__).resolve().parents[1]; SRC = M / 'reference' / 'jg_customs_logo.png'; OUT = M / 'site' / 'logo'
PAD, HOLE, PIECE = 40, 9000, 2000                       # px, smallest counter kept open (px2), smallest piece (px2)


def main():
    im = cv2.imread(str(SRC), cv2.IMREAD_UNCHANGED).astype(np.float32); H, W = im.shape[:2]
    m = nd.binary_closing(np.pad(im[..., 3] > 40, PAD), iterations=12); f = nd.binary_fill_holes(m)
    lab, n = nd.label(f & ~m); sz = nd.sum(f & ~m, lab, range(1, n + 1)); m |= np.isin(lab, 1 + np.nonzero(sz < HOLE)[0])
    lab, n = nd.label(m); sz = nd.sum(m, lab, range(1, n + 1)); m = np.isin(lab, 1 + np.nonzero(sz > PIECE)[0])[PAD:-PAD, PAD:-PAD]
    ys, xs = np.nonzero(m); s = 1 / (xs.max() - xs.min() + 1); xc, yb = (xs.max() + xs.min() + 1) / 2, ys.max() + 1
    cs, hier = cv2.findContours((m * 255).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); raw = []
    for i, c in enumerate(cs):
        if hier[0][i][3] != -1 or len(c) < 4: continue
        hs, k = [], hier[0][i][2]
        while k != -1:
            if len(cs[k]) > 3: hs.append(cs[k].reshape(-1, 2))
            k = hier[0][k][0]
        raw.append(Polygon(c.reshape(-1, 2), hs).buffer(0))
    G = unary_union(raw).buffer(-2).buffer(4).buffer(-2).simplify(1.3); P = [g for g in getattr(G, 'geoms', [G]) if g.area > PIECE]
    q = lambda r: [[round((x - xc) * s, 5), round((yb - y) * s, 5), round(x / W, 5), round(1 - y / H, 5)] for x, y in list(r.coords)[:-1]]
    shapes = [dict(outer=q(g.exterior), holes=[q(h) for h in g.interiors]) for g in P]
    a = im[..., 3:4] / 255; px = np.full((H, W, 3), (9, 5, 6), np.float32) * (1 - a) + im[..., :3] * a          # over near-black: the logo's own black rims
    OUT.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(OUT / 'logo_front.png'), cv2.resize(px, (2048, 1024), interpolation=cv2.INTER_CUBIC).clip(0, 255))
    json.dump(dict(height=round((ys.max() - ys.min() + 1) * s, 5), shapes=shapes), open(OUT / 'logo.json', 'w'))
    assert 1 <= len(shapes) <= 4 and sum(len(g['outer']) for g in shapes) < 900, [len(g['outer']) for g in shapes]
    print('LOGO_PASS', [(len(g['outer']), len(g['holes'])) for g in shapes], 'height', round((ys.max() - ys.min() + 1) * s, 3))


if __name__ == '__main__': main()
