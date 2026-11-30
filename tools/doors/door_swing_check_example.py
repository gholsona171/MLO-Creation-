"""Offline door-swing clearance (round 7 door fix, 2026-10-23): for every door of the shop MLO (jy_shop8_mlo.ytyp, Rocky's
swinging doors jy_rocky_door67 / 68; the roll-ups 112 / 113 lift and are listed apart) the whole swing - the half disc the leaf
sweeps from shut to 90 degrees open, BOTH ways (the doors swing both ways) - is sampled every 5 cm against the BUILT collision (every shipped ybn + our
placed drawables' bounds, as hole_grid_offline.py reads them), every flat face (|nz| > 0.5, either way up: the door's own physics is
not a ray) within 0.3 m of the door's bottom. Clearance = door bottom - highest such face. Below CLEAR the door drags (the north
porch door jammed at -0.009 m).
Also: nothing solid in the doorway itself (see SOMETHING SOLID).
Run after hole_grid_offline.py has exported the build: py -3 door_swing_check.py   -> DOOR lines; exit 1 if any swing door drags."""
import math, sys, numpy as np, xml.etree.ElementTree as ET
from pathlib import Path
import hole_grid_offline as H
M = Path(__file__).resolve().parents[1]
CLEAR = 0.0                                             # the shop's own doors clear its floor by 1-4 mm: anything above that drags
SWING = {'jy_rocky_door67', 'jy_rocky_door68'}


def main():
    Tr = All = H.load_all()
    n = np.cross(Tr[:, 1] - Tr[:, 0], Tr[:, 2] - Tr[:, 0]); nz = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
    Tr = Tr[np.abs(nz) > 0.5]
    bb = {}
    for f in (M / 'xml').glob('jy_rocky_door*.ytyp.xml'):
        for a in ET.parse(f).getroot().iter('Item'):
            if a.findtext('name'): bb[a.findtext('name')] = (float(a.find('bbMin').get('x')), float(a.find('bbMax').get('x')), float(a.find('bbMin').get('z')))
    ox, oy, oz = H.MLO_ORIGIN; bad = 0
    for e in ET.parse(M / 'xml' / 'jy_shop8_mlo.ytyp.xml').getroot().iter('Item'):
        a = e.findtext('archetypeName')
        if a not in bb: continue
        p = e.find('position'); q = e.find('rotation')
        x, y, z = np.array([float(p.get(k)) for k in 'xyz']) @ H.MLO_R + np.array([ox, oy, oz])
        h = -2 * math.atan2(float(q.get('z')), float(q.get('w'))) + H._H
        x0, x1, zb = bb[a]; bottom = z + zb; w = max(abs(x0), abs(x1))
        if a not in SWING:
            print(f'DOOR {a:17s} ({x:.2f}, {y:.2f})  roll-up, lifts vertically: bottom {bottom:.3f} (not a swing)'); continue
        sgn = 1.0 if x1 > -x0 else -1.0                                     # the leaf runs along local +x (or -x) from its hinge
        pts = [(x + r * math.cos(h + (0 if sgn > 0 else math.pi) + t), y + r * math.sin(h + (0 if sgn > 0 else math.pi) + t))
               for r in np.arange(0.05, w + 0.001, 0.05) for t in np.radians(np.arange(-90, 91, 2.5))]   # swept both ways from shut
        P = np.array(pts); top = -1e9
        lo = Tr.min(axis=1); hi = Tr.max(axis=1)
        near = Tr[(hi[:, 0] >= x - w) & (lo[:, 0] <= x + w) & (hi[:, 1] >= y - w) & (lo[:, 1] <= y + w) & (hi[:, 2] > bottom - 0.3) & (lo[:, 2] < bottom + 0.3)]
        for t in near:
            (ax, ay, az), (bx, by_, bz), (cx, cy, cz) = t
            d = (by_ - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(d) < 1e-12: continue
            l1 = ((by_ - cy) * (P[:, 0] - cx) + (cx - bx) * (P[:, 1] - cy)) / d; l2 = ((cy - ay) * (P[:, 0] - cx) + (ax - cx) * (P[:, 1] - cy)) / d; l3 = 1 - l1 - l2
            ins = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            if ins.any():
                zz = (l1 * az + l2 * bz + l3 * cz)[ins]; zz = zz[(zz > bottom - 0.3) & (zz < bottom + 0.3)]
                if len(zz): top = max(top, float(zz.max()))
        # the doorway itself (round 15: the old window sill's collision crossed the front door 1.15 m up): rays through the opening, along it and
        # up it, from 0.5 m one side to 0.5 m the other, against every built collision face
        ux, uy = math.cos(h) * sgn, math.sin(h) * sgn; nx, ny = -uy, ux; inside = []
        pt = lambda r, d, zz: np.array([x + ux * r + nx * d, y + uy * r + ny * d, bottom + zz])
        for r in np.arange(.12, w - .1, .08): inside += [(pt(r, -.5, zz), pt(r, .5, zz)) for zz in np.arange(.15, 1.85, .1)]
        for d in np.arange(-.48, .49, .04):
            inside += [(pt(.12, d, zz), pt(w - .12, d, zz)) for zz in np.arange(.15, 1.85, .1)] + [(pt(r, d, .15), pt(r, d, 1.85)) for r in np.arange(.15, w - .1, .15)]
        lo3, hi3 = All.min(axis=1), All.max(axis=1); C = np.array([x, y, bottom + 1.0]); nt = All[((lo3 < C + 1.6) & (hi3 > C - 1.6)).all(1)]; hits = []
        for a_, b_ in inside:
            e1, e2 = nt[:, 1] - nt[:, 0], nt[:, 2] - nt[:, 0]; dv = b_ - a_; hh = np.cross(dv, e2); aa = (e1 * hh).sum(1); okk = np.abs(aa) > 1e-12; ff = np.where(okk, 1 / np.where(okk, aa, 1), 0)
            ss = a_ - nt[:, 0]; uu = ff * (ss * hh).sum(1); qq = np.cross(ss, e1); vv = ff * (qq @ dv); tt = ff * (e2 * qq).sum(1)
            if (okk & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (tt > 0) & (tt < 1)).any(): hits.append(a_)
        if hits: print(f'DOOR {a}  ({x:.2f}, {y:.2f})  SOMETHING SOLID IN THE DOORWAY: {len(hits)} rays, z {min(q_[2] for q_ in hits) - bottom:.2f} .. {max(q_[2] for q_ in hits) - bottom:.2f} over the floor'); bad += 1
        c = bottom - top; bad += c < CLEAR
        print(f'DOOR {a:17s} ({x:.2f}, {y:.2f}) heading {math.degrees(h):6.1f}  bottom {bottom:.3f}  highest ground in its swing {top:.3f}  '
              f'clearance {c:+.3f}  {"OK" if c >= CLEAR else "DRAGS"}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
