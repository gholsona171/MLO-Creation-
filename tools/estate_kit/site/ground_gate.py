"""The site's ground gate, offline on the BUILT files: everything is read back from the assembled stream folder through CodeWalker XML, never
from our own tables. Collision = every static collision file the game loads here (our edited copy where one ships, Rockstar's otherwise,
base names: what is live on b3258) + vc_site_col.ybn. Drawn = our ground tiles at their ymap spots + the vanilla ground models we cut.
On a 0.25 m grid (rays off the grid lines), tolerance in TOL; every count must be 0:
  COL_HOLE       no collision under a cell of the site outside site_plan.holes (a second ray 4 cm off must miss too)
  COL_GRADE      the lowest collision off the planned grade (1.5 m inside the outline; between, the ground runs from the grade to Rockstar's own height on the outline)
  COL_IN_HOLE    any ground collision inside a building / pool hole (0.15 m in): it would come up through the floor
  DRAWN_HOLE     nothing drawn there                     DRAWN_FLOAT  drawn ground too far over / under the collision
  DRAWN_IN_HOLE  our drawn ground inside a hole
  TERRAIN_SHOWS  a vanilla ground face left above our ground, or anywhere in / within 1.2 m of a building's footprint
  OVERLAY_LEFT   a face of a merged overlay or vine row (kind trim) left on the site
  ROCKSTAR_COL   a Rockstar collision face (any direction, boxes and other primitives included) left on the site (0.3 m in)
  EDGE_STEP      along the outline (every 0.25 m) our collision 2 cm inside vs Rockstar's 2 cm outside, over TOL and over what
                 Rockstar's own untouched ground drops between the same two points (his rock faces)
  GONE_WALL      collision of the winery's walls outside the site (orphan_ground.json gone) left standing over 0.5 m
  OUTSIDE_HOLE   within 4 m outside the outline: ground Rockstar drew, gone from his cut models and not ours either (you see the sky through it)
  SLAB_LEFT      a face of the winery yard's brick paving or stone face left within 3 m outside the outline
  PAINT_LEFT     a face of the exit lettering / arrows left anywhere
  HOLE_FLOOR     a cell of a hole (building, pool, spa) with no built floor in it: players fall out of the world there
  FLOOR          the grade within 1 m outside a building's walls over its floor top (but the hill side of the workshop, by the design)
Run: py -3 ground_gate.py [<stream folder>]      GROUND_GATE_PASS (+ counts) / GROUND_GATE_FAIL with the worst cells; ../site/ground_gate.json
gate_proof.py plants a defect of every kind in a copy of the stream and checks that this gate fails on it."""
import json, re, sys, xml.etree.ElementTree as ET
import numpy as np
from pathlib import Path
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T))
from scipy import ndimage
import ground_scan as GS, grade as GR, site_plan as SP, shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union
M = T.parent; STEP = 0.25
TOL = dict(grade=0.03, drawn_hi=0.07, drawn_lo=-0.01, edge=0.15)


def ydr_tris(xml_path, origin):
    s = Path(xml_path).read_text(encoding='utf-8'); hi = s.split('<DrawableModelsMedium')[0]; out = []
    for g in re.finditer(r'<VertexBuffer>.*?<Data2?>(.*?)</Data2?>.*?<IndexBuffer>\s*<Data>(.*?)</Data>', hi, re.S):
        V = np.array([[float(q) for q in ln.split()[:3]] for ln in g.group(1).strip().splitlines()]) + np.array(origin)
        out.append(V[np.array([int(q) for q in g.group(2).split()]).reshape(-1, 3)])
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def ydr_tris_of(xml_path, origin, keys):
    """the high-detail triangles whose diffuse texture's name holds one of keys."""
    r = ET.parse(xml_path).getroot(); sh = [next((p.findtext('Name') or '' for p in s.find('Parameters') if p.get('type') == 'Texture' and p.find('Name') is not None), '').lower() for s in r.find('ShaderGroup/Shaders')]; out = [np.zeros((0, 3, 3))]
    for g in r.find('DrawableModelsHigh').iter('Item'):
        if g.find('ShaderIndex') is None or g.find('VertexBuffer/Data') is None or not any(k in sh[int(g.find('ShaderIndex').get('value'))] for k in keys): continue
        V = np.array([[float(v) for v in l.split()[:3]] for l in g.find('VertexBuffer/Data').text.strip().splitlines()]) + np.array(origin); out.append(V[np.array(g.find('IndexBuffer/Data').text.split(), int).reshape(-1, 3)])
    return np.concatenate(out)


def prims(el):
    """centres of a bounds tree's primitives (boxes, spheres, capsules, cylinders), world."""
    out = []
    def walk(b, parent):
        m = parent; ct = b.find('CompositeTransform')
        if ct is not None: m = GS.mat4(ct.text) @ parent
        kids = b.find('Children')
        for c in (kids if kids is not None else []): walk(c, m)
        vs = b.find('Vertices')
        if vs is None or not (vs.text or '').strip(): return
        gc = b.find('GeometryCenter'); g = np.array([float(gc.get(k)) for k in 'xyz']) if gc is not None else np.zeros(3)
        V = np.array([[float(a) for a in ln.split(',')] for ln in vs.text.strip().splitlines()]) + g; V = (np.c_[V, np.ones(len(V))] @ m)[:, :3]
        for tag, keys in (('Box', ('v1', 'v2', 'v3', 'v4')), ('Sphere', ('v',)), ('Capsule', ('v1', 'v2')), ('Cylinder', ('v1', 'v2'))):
            for p in b.iter(tag): out.append(V[[int(p.get(k)) for k in keys if p.get(k) is not None]].mean(0))
    walk(el, np.eye(4)); return np.array(out) if out else np.zeros((0, 3))


_B = {}
def pz(T_, x, y):
    """the lowest up-facing hit of a vertical ray at (x, y), exactly; None: nothing there."""
    k = id(T_)
    if k not in _B:
        n = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0])[:, 2]; U = T_[n > 1e-9]; _B[k] = (U, U.min(1), U.max(1), T_)
    U, lo, hi, _ = _B[k]; t = U[(lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y) & (hi[:, 2] > GS.ZLO) & (lo[:, 2] < GS.ZHI)]
    if not len(t): return None
    a, b, c = t[:, 0], t[:, 1], t[:, 2]; dn = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / dn; l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / dn
    ok = (l1 >= -1e-6) & (l2 >= -1e-6) & (1 - l1 - l2 >= -1e-6); z = (l1 * a[:, 2] + l2 * b[:, 2] + (1 - l1 - l2) * c[:, 2])[ok]
    return float(z.min()) if len(z) else None


def run(ST, mut=None):
    """mut (gate_proof.py only): a function that spoils the read-back triangles, to prove the gate sees it."""
    XG = M / 'site' / 'xml_gate'; XG.mkdir(parents=True, exist_ok=True)
    for f in XG.glob('*'): f.unlink()
    van = sorted((M / 'vanilla').glob('*.ybn')); edited = [ST / f.name for f in van if (ST / f.name).exists()]; assert edited, 'no edited collision in the stream'
    models = [l.split('\t') for l in (M / 'vanilla' / 'models.tsv').read_text().splitlines()]
    near = lambda x, y: SP.near_site(float(x), float(y), 420)
    terr = [(ST / f'{a}.ydr', (float(x), float(y), float(z)), k) for a, k, x, y, z in models if (ST / f'{a}.ydr').exists()]
    untouched = [(a, (float(x), float(y), float(z)), k) for a, k, x, y, z in models if not (ST / f'{a}.ydr').exists() and near(x, y) and (M / 'site' / 'orphan_xml' / f'{a}.ydr.xml').exists()]
    gi = json.load(open(M / 'site' / 'ground' / 'ground_info.json')); tiles = [(ST / f'{n}.ydr', v['origin']) for n, v in gi.items()]
    own = ST / 'vc_site_col.ybn'; assert own.exists(), 'vc_site_col.ybn not in the stream'
    GS.export(edited + [own] + [p for p, *_ in terr] + [p for p, _ in tiles], XG)
    xml = lambda f: (XG if (ST / f.name).exists() else M / 'site' / 'xml_vanilla') / (f.name + '.xml')
    live = GS.live_copies(van); rock = {f: GS.tris_of(GS.bounds_of(xml(f))) for f in van}
    pr = np.concatenate([prims(GS.bounds_of(xml(f))) for f in van]); mine = GS.tris_of(GS.bounds_of(XG / (own.name + '.xml')))
    D = {'mine': mine, 'floors': dict(SP.derived()['floors'])}
    D['dt'] = np.concatenate([ydr_tris(XG / (p.name + '.xml'), o) for p, o in tiles])
    D['built'] = np.concatenate([np.load(f).astype(float) for f in sorted((M / 'site').glob('bld/*/tris_*.npy')) + sorted((M / 'site' / 'struct').glob('tris_*.npy'))])
    D['tt'] = np.concatenate([ydr_tris(XG / (p.name + '.xml'), o) for p, o, k in terr if k == 'terrain'] + [ydr_tris(M / 'site' / 'orphan_xml' / f'{a}.ydr.xml', o) for a, o, k in untouched if k == 'terrain'])
    if mut: mut(D)
    mine, dt, floors = D['mine'], D['dt'], D['floors']
    col = np.concatenate([rock[f] for f in live] + [mine])
    xs = [p[0] for p in SP.SITE]; ys = [p[1] for p in SP.SITE]
    x0, y0 = np.floor(min(xs)) - 2, np.floor(min(ys)) - 2; nx, ny = int((max(xs) - x0 + 2) / STEP), int((max(ys) - y0 + 2) / STEP)
    low = GS.cast(col, x0, y0, nx, ny, STEP); low2 = GS.cast(col, x0 + .031, y0 + .027, nx, ny, STEP); minez = GS.cast(mine, x0, y0, nx, ny, STEP)
    drawn = GS.cast(dt, x0, y0, nx, ny, STEP, lowest=False); drawn2 = GS.cast(dt, x0 + .031, y0 + .027, nx, ny, STEP, lowest=False)
    tt = D['tt']
    trim = np.concatenate([ydr_tris(XG / (p.name + '.xml'), o) for p, o, k in terr if k == 'trim'] + [ydr_tris(M / 'site' / 'orphan_xml' / f'{a}.ydr.xml', o) for a, o, k in untouched if k == 'trim']); tz = GS.cast(tt, x0, y0, nx, ny, STEP, lowest=False)
    old = GS.fill_gaps(GS.cast(np.concatenate([GS.tris_of(GS.bounds_of(M / 'site' / 'xml_vanilla' / (f.name + '.xml'))) for f in live]), x0, y0, nx, ny, STEP))
    cx = x0 + STEP / 2 + GS.JX + np.arange(nx) * STEP; cy = y0 + STEP / 2 + GS.JY + np.arange(ny) * STEP; X, Y = np.meshgrid(cx, cy)
    S = Polygon(SP.SITE); H = unary_union([Polygon(h) for h in SP.holes()]); J = SP.derived(); FP = {k: Polygon(p) for k, p in J['footprints'].items()}
    inn = lambda g: shapely.contains_xy(g, X, Y)
    ok = S.difference(H); on = inn(ok.buffer(-.03)); W_ = shapely.MultiLineString(J['held']).buffer(.015); deep = inn(S.buffer(-.3).difference(H.buffer(.03)).difference(W_)); hole = inn(H.buffer(-.15))
    G = np.vectorize(GR.grade_z)(X, Y); fails = {}
    def flag(name, mask, val):
        idx = np.argwhere(mask); v = np.abs(np.nan_to_num(val[mask], nan=9)) if mask.any() else []
        fails[name] = {'cells': int(mask.sum()), 'worst': [[round(float(X[j, i]), 2), round(float(Y[j, i]), 2), round(float(np.nan_to_num(val[j, i], nan=-9)), 3)] for j, i in idx[np.argsort(-v)][:6]] if mask.any() else []}
    flag('COL_HOLE', on & np.isnan(low) & np.isnan(low2), low)
    flag('COL_GRADE', inn(S.buffer(-1.5).difference(H.buffer(.03)).difference(W_)) & ~np.isnan(low) & (np.abs(low - G) > TOL['grade']), low - G)
    flag('COL_IN_HOLE', hole & ~np.isnan(minez), minez)
    bt = D['built']; bn = np.cross(bt[:, 1] - bt[:, 0], bt[:, 2] - bt[:, 0]); bt = bt[(bn[:, 2] > .3 * np.linalg.norm(bn, axis=1)) & (bt[..., 2].max(1) < max(floors.values()) + .4)]
    under = GS.cast(bt, x0, y0, nx, ny, STEP, lowest=False); under2 = GS.cast(bt, x0 + .031, y0 + .027, nx, ny, STEP, lowest=False)
    flag('HOLE_FLOOR', ndimage.binary_opening(inn(H.buffer(-.1)) & np.isnan(under) & np.isnan(under2), np.ones((3, 3))), under)      # (0.75 m clear: not the inside of a wall)
    flag('DRAWN_HOLE', on & inn(S.buffer(-.05)) & np.isnan(drawn) & np.isnan(drawn2), drawn)
    dd = drawn - minez
    flag('DRAWN_FLOAT', deep & ~np.isnan(drawn) & ~np.isnan(minez) & ((dd > TOL['drawn_hi']) | (dd < TOL['drawn_lo'])), dd)
    flag('DRAWN_IN_HOLE', hole & ~np.isnan(drawn), drawn)
    vt = np.concatenate([ydr_tris(M / 'site' / 'orphan_xml' / f'{p.stem}.ydr.xml', o) for p, o, k in terr if k == 'terrain']); vz = GS.cast(vt, x0, y0, nx, ny, STEP, lowest=False); tz2 = GS.cast(tt, x0 + .031, y0 + .027, nx, ny, STEP, lowest=False)
    flag('OUTSIDE_HOLE', ndimage.binary_opening(inn(S.buffer(4).difference(S.buffer(.05))) & ~np.isnan(vz) & np.isnan(tz) & np.isnan(tz2) & np.isnan(drawn)), vz)
    tex = lambda f, o, keys: np.concatenate([np.zeros((0, 3, 3))] + [ydr_tris_of(f, o, keys)])
    SL = next(((XG / (p.name + '.xml'), o) for p, o, k in terr if p.stem == 'ch1_09b_vineland01'), None); PT = next(((XG / (p.name + '.xml'), o) for p, o, k in terr if p.stem == 'ch1_09b_vnld01_dec'), None)
    sl = tex(*SL, ('bricktile', 'stoneclad')).mean(1) if SL else np.zeros((0, 3)); sl = sl[shapely.contains_xy(S.buffer(3).difference(S.buffer(.02)), sl[:, 0], sl[:, 1])]; fails['SLAB_LEFT'] = {'cells': len(sl), 'worst': sl[:6].round(2).tolist()}
    pa = tex(*(PT or (M / 'site' / 'orphan_xml' / 'ch1_09b_vnld01_dec.ydr.xml', (0, 0, 0))), ('rnos_ch109brdmrkgs', 'im_roadmarkings02')).mean(1); fails['PAINT_LEFT'] = {'cells': len(pa), 'worst': pa[:6].round(2).tolist()}
    bld = inn(unary_union([p.buffer(1.2) for p in FP.values()]))
    flag('TERRAIN_SHOWS', (deep & ~np.isnan(tz) & (tz > np.where(np.isnan(drawn), -1e9, drawn) - .02)) | (bld & ~np.isnan(tz)), tz - G)
    rt = np.concatenate(list(rock.values())); ctr = rt.mean(1); m = shapely.contains_xy(S.buffer(-.3), ctr[:, 0], ctr[:, 1]); pm = shapely.contains_xy(S.buffer(-.3), pr[:, 0], pr[:, 1]) if len(pr) else np.zeros(0, bool)
    fails['ROCKSTAR_COL'] = {'cells': int(m.sum() + pm.sum()), 'worst': [[round(float(v), 2) for v in c] for c in np.concatenate([ctr[m], pr[pm]])[:6]]}
    tc = trim.mean(1); tm = shapely.contains_xy(S.buffer(-.3), tc[:, 0], tc[:, 1])
    fails['OVERLAY_LEFT'] = {'cells': int(tm.sum()), 'worst': [[round(float(v), 2) for v in c] for c in tc[tm][:6]]}
    gone = unary_union([Polygon(g) for g in json.load(open(M / 'site' / 'orphan_ground.json'))['gone']]).difference(S.buffer(.1))
    nn = np.cross(rt[:, 1] - rt[:, 0], rt[:, 2] - rt[:, 0]); nz = nn[:, 2] / (np.linalg.norm(nn, axis=1) + 1e-9)
    g2 = shapely.contains_xy(gone.buffer(-.1), ctr[:, 0], ctr[:, 1]) & (np.abs(nz) < .3)
    g2[g2] = [ctr[i, 2] > GR.raw_z(ctr[i, 0], ctr[i, 1]) + .5 for i in np.nonzero(g2)[0]]; gp = shapely.contains_xy(gone.buffer(-.05), pr[:, 0], pr[:, 1]) if len(pr) else np.zeros(0, bool)
    fails['GONE_WALL'] = {'cells': int(g2.sum() + gp.sum()), 'worst': [[round(float(v), 2) for v in c] for c in np.concatenate([ctr[g2], pr[gp]])[:6]]}
    gaps = 0; steps = []; bd = S.exterior; RB = np.concatenate([rock[f] for f in live]); OLD = np.concatenate([GS.tris_of(GS.bounds_of(M / 'site' / 'xml_vanilla' / (f.name + '.xml'))) for f in live])
    for d in np.arange(0, bd.length, STEP):                            # 2 cm either side of the outline, exactly
        p = bd.interpolate(d); q = bd.interpolate((d + .05) % bd.length); t = np.array([q.x - p.x, q.y - p.y]); t /= np.linalg.norm(t) + 1e-12; n_in = np.array([-t[1], t[0]])
        za = pz(mine, p.x + n_in[0] * .02, p.y + n_in[1] * .02); zb = pz(RB, p.x - n_in[0] * .02, p.y - n_in[1] * .02)
        if za is None: continue
        if zb is None: gaps += 1; continue
        ov = pz(OLD, p.x + n_in[0] * .02, p.y + n_in[1] * .02); dv = 0.0 if ov is None else ov - zb
        rz = [z for z in (pz(RB, p.x - n_in[0] * .02 + t[0] * o, p.y - n_in[1] * .02 + t[1] * o) for o in (-.2, -.125, .125, .2)) if z is not None]   # (the outline follows his heights every 0.125 m)
        if min([zb] + rz) - TOL['edge'] <= za <= max([zb] + rz) + TOL['edge']: continue
        if not (min(0.0, dv) - TOL['edge'] <= za - zb <= max(0.0, dv) + TOL['edge']): steps.append([round(p.x, 2), round(p.y, 2), round(za - zb, 3)])
    fails['EDGE_STEP'] = {'cells': len(steps), 'worst': sorted(steps, key=lambda s: -abs(s[2]))[:6]}
    fl = np.zeros_like(on); val = np.zeros_like(X)
    for k, p in FP.items():
        ring = inn(p.buffer(1.0, join_style=2).difference(p)); up = ring & (G > floors[k] - .03)
        if k == 'shop': up &= ((X - p.centroid.x) * .9962 - (Y - p.centroid.y) * .0872 > 7.0) & (np.abs((X - p.centroid.x) * .0872 + (Y - p.centroid.y) * .9962) < 12.0)                                        # (its door side only: the rest is dug into the hill)
        if k == 'shop': up &= ~inn(shapely.LineString([(-1924.0, 2018.9), (-1921.4, 2022.5)]).buffer(1.1))     # (the retaining wall off its corner)
        fl |= up; val = np.where(up, G - floors[k], val)
    flag('FLOOR', fl, val)
    stats = {'cells_on_site': int(on.sum()), 'drawn_minus_col_median': round(float(np.nanmedian(np.where(deep, dd, np.nan))), 3), 'collision_files': len(van) + 1, 'ground_models_cut': len(terr), 'outline_points_with_no_ground_outside': gaps, 'col_vs_grade_max': round(float(np.nanmax(np.abs(np.where(inn(S.buffer(-1.5).difference(H.buffer(.03))), low - G, np.nan)))), 3)}
    np.savez_compressed(M / 'site' / 'ground_gate_cells.npz', X=X, Y=Y, low=low, drawn=drawn, tz=tz, G=G, old=old, on=on, deep=deep)
    return fails, stats


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('-')]
    st = Path(a[0]) if a else (M / 'resource' / 'vineyard_compound' / 'stream'); st = st if (st / 'vc_site_col.ybn').exists() else M / 'site' / 'stage' / 'stream'
    fails, stats = run(st); json.dump({'fails': fails, 'stats': stats, 'stream': str(st)}, open(M / 'site' / 'ground_gate.json', 'w'), indent=1)
    bad = {k: v for k, v in fails.items() if v['cells']}
    print(('GROUND_GATE_FAIL ' if bad else 'GROUND_GATE_PASS ') + json.dumps({'stats': stats, 'fails': bad or {k: 0 for k in fails}}))
    if bad: sys.exit(1)
