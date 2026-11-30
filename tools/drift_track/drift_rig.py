r"""Drives the drift track in the game by itself and measures it (drift_rig.lua). The rig lock must be held as graveyard-r14, the yard loaded
and the player logged in (C:\\C9Test\\gy_r14.sh). Run: py -3 drift_rig.py <player id>
Films it (rec.sh: C:\C9Test\videos\graveyard\drift_test.mp4). Writes ../review/round14/drift_rig.json and drift_rig.png (each run's line and the car's outline, every 0.2 s, over the plan)."""
import json, math, os, subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import drift_plan as DP

T = Path(__file__).resolve().parent; OUT = T.parent / 'review' / 'round14'; BASH = r'C:\Program Files\Git\bin\bash.exe'
RUNS = [('futo', 'circle_left', 6.3, True, 6.2, 3), ('futo', 'circle_right', 6.3, True, 6.2, 3), ('futo', 'switch', 6.3, True, 6.4, 2), ('futo', 'round_both', 6.5, True, 6.6, 2),
        ('dominator', 'switch', 6.3, True, 6.4, 2), ('sadler', 'switch', 7.3, False, 6.0, 1)]
RAMS = [('dominator', DP.CX + 3, DP.MY, 270.0), ('dominator', DP.CX, DP.MY, 180.0), ('dominator', DP.CX + 6.5, DP.CIRCLES[1][1], 0.0)]   # tyre wall, island, north curve


def sh(*a):
    return subprocess.run([BASH, *a], capture_output=True, text=True, cwd=r'C:\C9Test', timeout=90).stdout


def mine():
    for _ in range(4):                                                # (the lock file reads empty for a moment while it is being refreshed)
        w = sh('rig_lock.sh', 'who').split()
        if w: break
        time.sleep(1)
    assert w and w[0] == 'graveyard-r14', 'RIG NOT OURS'


def cl(pid, code): mine(); return sh('t.sh', 'cl', pid, code)


def wait(pid):
    for _ in range(45):
        time.sleep(3); o = cl(pid, 'return _G.__drift_out or "WAIT"')
        if '{' in o and 'WAIT' not in o: break
    return json.loads(json.loads(o)['data']['result'])


def picture(res):
    S = 11; x0, y0, x1, y1 = DP.STRIP; w, h = int((x1 - x0) * S), int((y1 - y0) * S); f = ImageFont.truetype('arialbd.ttf', 14)
    runs = [r for r in res if r.get('rows')]; cols = min(5, len(runs)); im = Image.new('RGB', (cols * w, math.ceil(len(runs) / cols) * (h + 64)), (20, 20, 22)); d = ImageDraw.Draw(im)
    for n, r in enumerate(runs):
        ox, oy = (n % cols) * w, (n // cols) * (h + 64) + 64; p = lambda x, y: (ox + (x - x0) * S, oy + (y1 - y) * S)
        d.polygon([p(*q) for q in DP.path(DP.R + DP.WALL - 0.45)], fill=(88, 88, 92)); L, W = r['size'][1], r['size'][0]
        for q in r['rows'].split(';'):
            x, y, a = map(float, q.split(',')); c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            d.polygon([p(x + u * c - v * s, y + u * s + v * c) for u, v in ((L / 2, W / 2), (L / 2, -W / 2), (-L / 2, -W / 2), (-L / 2, W / 2))], outline=(255, 150, 40) if r['drift'] else (120, 200, 255))
        for c in DP.CIRCLES: d.ellipse([p(c[0] - DP.ISLAND, c[1] + DP.ISLAND), p(c[0] + DP.ISLAND, c[1] - DP.ISLAND)], fill=(170, 60, 40))
        for x, y, a in DP.tyres():
            c, s = math.cos(math.radians(a)) * 1.68, math.sin(math.radians(a)) * 1.68; d.line([p(x - c, y - s), p(x + c, y + s)], fill=(240, 240, 240), width=5)
        for k, t in enumerate((f"{r['car']} {r['path']} {'DRIFT' if r['drift'] else 'grip'}", f"{r['laps']} laps, up to {r['maxslip']:.0f} deg", f"wall {r['wall']:.2f} m, kerb {r['kerb']:.2f} m, {r['hits']} hits")): d.text((ox + 6, oy - 60 + k * 18), t, font=f, fill=(255, 255, 255))
    im.save(OUT / 'drift_rig.png')


def rec(*a): print(subprocess.run([BASH, 'rec.sh', *a, *(['drift_test'] if a[0] == 'start' else [])], cwd=r'C:\C9Test', env={**os.environ, 'RECDIR': 'graveyard'}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60).returncode)


def load(pid):
    src = (T / 'drift_rig.lua').read_text(encoding='utf-8'); cl(pid, "_G.__dsrc = '' return 1")
    for k in range(0, len(src), 4000): cl(pid, '_G.__dsrc = _G.__dsrc .. [==[' + chr(10) + src[k:k + 4000] + ']==] return 1')      # (the harness cuts code at ~8000 characters)
    o = cl(pid, 'return load(_G.__dsrc)()'); assert 'DRIFT_RIG_LOADED' in o, o


def run(pid, car, pa, r, dr, vt, laps):
    cl(pid, f"return __drift_run('{car}','{pa}',{r},{'true' if dr else 'false'},{vt},{laps})"); return wait(pid)


def main(pid):
    load(pid); res = []; cl(pid, '_G.__tune = nil _G.__K = nil return 1')
    sh('t.sh', 'srv', 'GlobalState.currentTime = {hour = 15, minute = 0} GlobalState.freezeTime = true local w = GlobalState.weather w.weather = "EXTRASUNNY" GlobalState.weather = w return 1'); time.sleep(25)
    cl(pid, "return __drift_cam({'sky','chase','crane'}, 6.5)"); rec('start'); t0 = time.time()
    for car, pa, r, dr, vt, laps in RUNS:
        a = time.time() - t0; o = run(pid, car, pa, r, dr, vt, laps); o['film'] = [round(a, 1), round(time.time() - t0, 1)]; res.append(o); print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in o.items() if k != 'rows'}, flush=True)
    rec('stop'); cl(pid, '_G.__camrun = -1 return 1'); sh('t.sh', 'srv', 'GlobalState.freezeTime = false return 1')
    for car, x, y, hd in RAMS:
        cl(pid, f"return __drift_ram('{car}',{x},{y},{hd})"); o = wait(pid); res.append(o); print(o, flush=True)
    json.dump(res, open(OUT / 'drift_rig.json', 'w'), indent=1); picture(res); print('DRIFT_RIG_DONE')


if __name__ == '__main__': main(sys.argv[1])
