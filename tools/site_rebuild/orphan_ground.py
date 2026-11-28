"""Ground that goes with a removed model (2026-11-28, the blue strip along Marlowe Dr at the entrance): site_clear removes every model
of the area's own family standing on the site, whole. Some of them also draw ground OUTSIDE the site (the Bowl's entrance
ch2_04_vbsign01, 47 x 128 m, drew the verge between the lot and Marlowe Dr's sidewalk); with them gone nothing draws there and the
sky shows through. Antonio's pick: our own ground runs out to the road there. This step finds that ground:
  ORPHAN = the up-facing faces (normal z >= UP) of every cleared model (../vanilla/cleared.tsv, vanilla_models.py; its high-detail
           mesh, placed by its entity position + rotation), outside the site,
           minus what Rockstar's kept models still draw there (every ground model in ../vanilla/models.tsv, unchanged outside the
           site, and every other kept model near the site in ../vanilla/cover.tsv: the road models draw the sidewalk), minus the road (ground_scan's road-collision mask, so ours stops at the road's edge),
           pieces under MIN_AREA m2 dropped (a sliver between two kept meshes).
site_outline.py adds ORPHAN to the site (natural ground, graded and drawn like the rest of the verge).
Run: py -3 orphan_ground.py      Output ../site/orphan_ground.json {pieces: [[x, y] ...], by_model: {name: m2}} + ../review/orphan_ground.png
ORPHAN_PASS <pieces> <m2>
     py -3 orphan_ground.py --gate   (build.sh, after site_plan: on the current outline nothing may be orphaned) writes nothing;
ORPHAN_GATE_PASS, or ORPHAN_GATE_FAIL with the pieces (run the plain step + site_outline.py)"""
import json, math, subprocess, sys, xml.etree.ElementTree as ET
import numpy as np
from pathlib import Path
import shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T)); import site_plan as SP
M = T.parent; VAN = M / 'vanilla'; XML = M / 'site' / 'orphan_xml'; OUT = M / 'site' / 'orphan_ground.json'
UP, MIN_AREA = 0.5, 2.0


def export(names):
    """CodeWalker XML of each extracted model (cw_xml.ps1), only when missing or older than the .ydr."""
    XML.mkdir(parents=True, exist_ok=True)
    todo = [str(VAN / 'models' / f'{n}.ydr') for n in names if (VAN / 'models' / f'{n}.ydr').exists()
            and (not (XML / f'{n}.ydr.xml').exists() or (XML / f'{n}.ydr.xml').stat().st_mtime < (VAN / 'models' / f'{n}.ydr').stat().st_mtime)]
    for p in todo:
        r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(T / 'cw_xml.ps1'), '-OutDir', str(XML), '-Files', p],
                           capture_output=True, text=True)
        assert 'ok ' in r.stdout, f'cw_xml failed on {p}: {r.stdout[-300:]} {r.stderr[-300:]}'


def rot(q):
    """world rotation matrix of an entity: ymap XML stores the inverse quaternion of a map entity -> conjugate."""
    x, y, z, w = -q[0], -q[1], -q[2], q[3]
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def tris(name, pos, q=(0, 0, 0, 1)):
    """the high-detail mesh's triangles in world space: (n, 3, 3)."""
    f = XML / f'{name}.ydr.xml'
    if not f.exists(): return np.zeros((0, 3, 3))
    R = rot(q); out = []
    hi = ET.parse(f).getroot().find('DrawableModelsHigh')
    for model in (hi if hi is not None else []):
        gs = model.find('Geometries')
        for g in (gs if gs is not None else []):
            vb, ib = g.find('VertexBuffer'), g.find('IndexBuffer')
            if vb is None or ib is None or vb.find('Data') is None: continue
            V = np.array([[float(v) for v in l.split()[:3]] for l in vb.find('Data').text.strip().splitlines()])
            I = np.array(ib.find('Data').text.split(), int).reshape(-1, 3)
            out.append((V @ R.T + np.array(pos))[I])
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def polys(t, up):
    """2D footprints of the triangles (only up-facing ones when up)."""
    if not len(t): return []
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ln = np.linalg.norm(n, axis=1); ok = ln > 1e-9
    if up: ok &= (n[:, 2] / np.where(ln > 0, ln, 1)) >= UP
    return [Polygon(x[:, :2]) for x in t[ok] if Polygon(x[:, :2]).area > 1e-4]


def road_poly():
    G = np.load(M / 'site' / 'ground_raw.npz'); R = G['road']; rs = float(G['road_step']); x0, y0 = (float(v) for v in G['box'][:2])
    j, i = np.nonzero(R)
    return unary_union(shapely.box(x0 + i * rs, y0 + j * rs, x0 + (i + 1) * rs, y0 + (j + 1) * rs)) if len(i) else Polygon()


def main():
    cleared = [l.split('\t') for l in (VAN / 'cleared.tsv').read_text().splitlines() if l.strip()]
    kept = [l.split('\t') for l in (VAN / 'models.tsv').read_text().splitlines() if l.strip() and l.split('\t')[1] == 'terrain']
    cover = [l.split('\t') for l in (VAN / 'cover.tsv').read_text().splitlines() if l.strip()]
    export(sorted({c[0] for c in cleared} | {k[0] for k in kept} | {c[0] for c in cover}))
    site = Polygon(SP.SITE)
    kept_cover = unary_union([p.buffer(0) for k in kept for p in polys(tris(k[0], tuple(map(float, k[2:5]))), up=False)]
                             + [p.buffer(0) for c in cover for p in polys(tris(c[0], tuple(map(float, c[1:4])), tuple(map(float, c[4:8]))), up=False)])
    road = road_poly(); by_model = {}; lost = []
    for c in cleared:
        name, pos, q = c[0], tuple(map(float, c[1:4])), tuple(map(float, c[4:8]))
        up = unary_union([p.buffer(0) for p in polys(tris(name, pos, q), up=True)])
        o = up.difference(site).difference(kept_cover).difference(road)
        if o.area >= MIN_AREA: by_model[name] = round(o.area, 1); lost.append(o)
    pieces = [g for g in getattr(unary_union(lost).buffer(0.25).buffer(-0.25), 'geoms', [unary_union(lost).buffer(0.25).buffer(-0.25)])
              if g.area >= MIN_AREA and not g.is_empty]
    if '--gate' in sys.argv:
        print('ORPHAN_GATE_PASS' if not pieces else 'ORPHAN_GATE_FAIL %d pieces %.1f m2 %s %s' % (len(pieces), sum(g.area for g in pieces),
              [[round(v) for v in g.bounds] for g in pieces], json.dumps(by_model))); return
    json.dump({'pieces': [[[round(x, 2), round(y, 2)] for x, y in g.exterior.coords[:-1]] for g in pieces], 'by_model': by_model},
              open(OUT, 'w'), indent=1)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(14, 10)); ax.plot(*site.exterior.xy, color='goldenrod', lw=1.5, label='site')
    for g in getattr(road, 'geoms', [road]):
        if not g.is_empty: ax.fill(*g.exterior.xy, color='0.6', lw=0)
    for g in pieces: ax.fill(*g.exterior.xy, color='deepskyblue', alpha=.8)
    ax.set_aspect('equal'); ax.set_title('orphan ground: drawn only by removed models, outside the site (blue) | road (grey)')
    fig.savefig(M / 'review' / 'orphan_ground.png', dpi=110, bbox_inches='tight')
    print('ORPHAN_PASS', len(pieces), round(sum(g.area for g in pieces), 1), json.dumps(by_model))


if __name__ == '__main__': main()
