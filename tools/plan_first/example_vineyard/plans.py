"""Concept floor plans + one phone-friendly sheet per concept: aerial, street view, dusk, every floor with furniture."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import data
T = Path(__file__).resolve().parent
F = lambda s, b=False: ImageFont.truetype('C:/Windows/Fonts/' + ('segoeuib.ttf' if b else 'segoeui.ttf'), s)
COL = dict(lounge='#f3e9da', kitchen='#e9eef0', foyer='#efe7dc', office='#e6dccb', games='#e3e9df', garage='#dcdcdc', store='#e5e2dd', security='#d9e2ea',
           bar='#efdcc8', bath='#d8e9ec', bed='#e7e1ee', void='#fafafa', closet='#eee6f1', stair='#eeeae4', hall='#eeeae4', armory='#e3d4d0', stash='#e0e6d2',
           meeting='#e6dccb', packing='#e8e0c8', lab='#d5e8d6', cinema='#d9d5e2', gym='#dde8e6', club='#efd9d3', studio='#dcd6ea')
LIFE = dict(lounge='fireplace, sectional, 181 in TV, art wall, throw blankets, drinks out', kitchen='island with food out, wine wall, set table, herbs, dish rack',
            office='desk with cash and cigars, safe, trophy shelves, bookcase door', bed='unmade bed, shoes, luggage, vanity, phone charging',
            garage='tool wall, lift, bikes, tyres, half-built engine', lab='benches, drums, vents, hazmat rack', bar='full back bar, kegs, neon, empties',
            games='pool table, poker, arcade, DJ corner', armory='gun walls, ammo crates, vests, bench', club='stage, DJ, bar, poker, booths, neon')


def furn(kind, x0, x1, y0, y1):
    """simple furniture footprints in plan (metres)"""
    w, d = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; o = []
    R = lambda a, b, c, e, k='f': o.append((a, b, c, e, k))
    if kind == 'lounge':
        R(cx - 2.4, cx + 2.4, cy - 2, cy + 1.9, 'rug'); R(cx - 2, cx + 1.1, cy - 1.8, cy - .9); R(cx + 1.1, cx + 2, cy - 1.8, cy + .9); R(cx - .9, cx + .3, cy - .3, cy + .4, 'w'); R(cx - 1.9, cx - 1.1, cy + .5, cy + 1.3)
        R(x0 + .3, x0 + .75, cy - 1.5, cy + 1.5, 'w')
        for a, b in ((x0 + .4, y1 - 1), (x1 - 1, y1 - 1)): R(a, a + .6, b, b + .6, 'p')
    elif kind == 'kitchen':
        R(x0 + .25, x0 + .9, y0 + .3, cy, 'w'); R(x0 + .9, x0 + 4, y0 + .3, y0 + .95, 'w'); R(x0 + 2.1, x0 + 3.3, y0 + 1.9, cy, 'c')
        for i in range(4): R(x0 + 3.5, x0 + 3.9, y0 + 2.1 + i * .8, y0 + 2.5 + i * .8)
        R(cx - .2, cx + 2.8, cy + 1.2, cy + 2.4, 'w')
        for i in range(4):
            R(cx - .05 + i * .72, cx + .4 + i * .72, cy + .6, cy + 1.05); R(cx - .05 + i * .72, cx + .4 + i * .72, cy + 2.55, cy + 3)
    elif kind == 'bed':
        bx = min(cx, x0 + w * .5)
        R(bx - 1.8, bx + 1.8, y1 - 3.2, y1 - .8, 'rug'); R(bx - 1, bx + 1, y1 - 2.5, y1 - .3, 'b'); R(bx - 1.6, bx - 1.1, y1 - .8, y1 - .3, 'w'); R(bx + 1.1, bx + 1.6, y1 - .8, y1 - .3, 'w')
        R(bx - 1.2, bx + 1.2, y0 + .3, y0 + .75, 'w'); R(x1 - 1.3, x1 - .5, y0 + 1, y0 + 1.8); R(x0 + .4, x0 + .9, y0 + .4, y0 + .9, 'p')
        if d > 9: R(x0 + 1, x0 + 3.4, cy - 2, cy - 1.1); R(x0 + 1.6, x0 + 2.8, cy - .7, cy, 'w')
    elif kind == 'office':
        R(cx - 1.2, cx + 1.2, cy - .2, cy + .7, 'w'); R(cx - .4, cx + .4, cy + .95, cy + 1.6); R(cx - 1.2, cx - .5, cy - 1.4, cy - .8); R(cx + .5, cx + 1.2, cy - 1.4, cy - .8); R(x0 + .6, x1 - .6, y1 - .6, y1 - .25, 'w'); R(x0 + .3, x0 + 1.1, y0 + .4, y0 + 1.2, 's')
    elif kind == 'games':
        R(cx - 1.5, cx + 1.5, cy + 1, cy + 2.6, 'g'); R(x0 + .4, x1 - .4, y0 + .3, y0 + .7, 'w'); R(x0 + 1, x1 - 1, y0 + 1.7, y0 + 2.3, 'c')
        for i in range(5): R(x0 + 1.3 + i * 1.4, x0 + 1.7 + i * 1.4, y0 + 2.5, y0 + 2.9)
        for i in range(3): R(x1 - .9, x1 - .3, cy + 1 + i, cy + 1.7 + i, 's')
    elif kind in ('bar', 'club'):
        R(x0 + .3, x0 + .75, y0 + 1, y1 - 1, 'w'); R(x0 + 1.7, x0 + 2.4, y0 + 1, y1 - 1, 'c')
        for i in range(int((d - 2) / 1.2)): R(x0 + 2.6, x0 + 3, y0 + 1.3 + i * 1.2, y0 + 1.7 + i * 1.2)
        if w > 9:
            for i in range(2):
                a = x0 + 5.2 + i * 4; R(a, a + 2.6, y0 + 1.2, y0 + 2); R(a, a + .8, y0 + 2, y0 + 3.4); R(a + 1.1, a + 2, y0 + 2.4, y0 + 3, 'w')
            R(cx, cx + 1.8, cy + .3, cy + 2.1, 'g')
        if kind == 'club': R(x1 - 4.2, x1 - .4, y1 - 3, y1 - .4, 'st'); R(x1 - 3, x1 - 1.6, y1 - 2, y1 - 1.3, 's')
    elif kind == 'garage':
        n = max(2, int(w / 3.6))
        for i in range(n): a = x0 + (w - n * 3.2) / 2 + i * 3.2 + .6; R(a, a + 2, y0 + 1, y0 + 5.6, 'car')
        R(x0 + .6, x1 - .6, y1 - .7, y1 - .2, 'w')
        if d > 13: R(x0 + 2, x0 + 4.2, y0 + 7.6, y0 + 12.2, 'car'); R(x0 + 7.5, x0 + 9.5, y0 + 7.6, y0 + 12.2, 'car')
    elif kind == 'lab':
        for i in range(2): R(x0 + 2 + i * 4.6, x0 + 3.2 + i * 4.6, y0 + 2, y1 - 2.4, 'c')
        R(x0 + .3, x0 + .9, y0 + 1, y1 - 1, 's'); R(x1 - 1.1, x1 - .3, y0 + 1, y1 - 3, 's')
        for i in range(4): R(x0 + 2 + i, x0 + 2.7 + i, y1 - 1.2, y1 - .5, 'p')
    elif kind in ('packing', 'stash', 'meeting'):
        R(cx - 1.6, cx + 1.6, cy - .6, cy + .6, 'w')
        for i in range(3): R(cx - 1.4 + i * 1.1, cx - .9 + i * 1.1, cy - 1.2, cy - .75); R(cx - 1.4 + i * 1.1, cx - .9 + i * 1.1, cy + .75, cy + 1.2)
        R(x0 + .25, x0 + .75, y0 + .5, y1 - .5, 's'); R(x1 - .75, x1 - .25, y0 + .5, y1 - .5, 's') if kind != 'meeting' else None
    elif kind == 'armory':
        R(x0 + .25, x0 + .7, y0 + .5, y1 - .5, 's'); R(x0 + 1.2, x1 - .5, y1 - .7, y1 - .25, 's'); R(cx - 1.1, cx + 1.1, cy - .6, cy + .3, 'w')
    elif kind == 'bath':
        R(x0 + .3, x0 + 1.1, cy - .9, cy + .9, 'tub'); R(x1 - .8, x1 - .25, y0 + .6, y0 + 2.2, 'c'); R(x1 - 1.3, x1 - .25, y1 - 1.3, y1 - .25, 'tub'); R(cx - .2, cx + .3, y1 - .9, y1 - .25, 'tub')
    elif kind == 'closet':
        R(x0 + .25, x0 + .85, y0 + .5, y1 - .5, 'w'); R(x1 - .85, x1 - .25, y0 + .5, y0 + d * .4, 'w'); R(cx - .5, cx + .5, cy - 1, cy + 1, 'c')
    elif kind == 'cinema':
        R(x0 + 1, x1 - 1, y1 - .4, y1 - .2, 's')
        for j in range(2):
            for i in range(int((w - 3) / 1.3)): R(x0 + 1.6 + i * 1.3, x0 + 2.5 + i * 1.3, y0 + 1.2 + j * 2, y0 + 2.1 + j * 2)
    elif kind == 'gym':
        R(x0 + 1, x0 + 3.2, y1 - 3.4, y1 - 1.2, 'tub'); R(cx, cx + .9, y0 + 1.4, y0 + 3.2, 's'); R(cx + 1.6, cx + 2.5, y0 + 1.4, y0 + 3.2, 's'); R(x0 + .7, x0 + 3, y0 + .8, y0 + 1.5); R(x1 - .8, x1 - .3, y0 + 4, y1 - 1, 'w')
    elif kind in ('foyer', 'stair'):
        if d > 5:
            a = x0 + .4; st = y0 + (d - 4.6) / 2 + 1
            for i in range(17): R(a, a + 1.4, st + i * .27, st + i * .27 + .25, 'step')
            R(cx - .2, cx + 1.4, y0 + 1, y0 + 2.4, 'rug'); R(x1 - .9, x1 - .3, cy, cy + .6, 'p')
        else:
            for i in range(17): R(x0 + 1 + i * .27, x0 + 1.25 + i * .27, cy - .7, cy + .7, 'step')
    elif kind in ('store', 'studio', 'security'):
        R(x0 + .3, x1 - .3, y1 - .8, y1 - .25, 'w'); R(cx - .4, cx + .4, y1 - 1.7, y1 - 1); R(x0 + .25, x0 + .7, y0 + .5, y1 - 1.2, 's')
    # stay in the room
    return [(max(a, x0 + .2), min(b, x1 - .2), max(e, y0 + .2), min(g, y1 - .2), k) for a, b, e, g, k in o if a < x1 - .3 and b > x0 + .3 and e < y1 - .3 and g > y0 + .3]


LOW = ('bed', 'office', 'store', 'studio', 'security', 'cinema', 'club', 'bath')   # label at the foot of these rooms
FC = dict(f='#b9a68c', rug='#e2d3c4', w='#a77f56', c='#8d8f92', p='#7ea06c', b='#cfc3de', s='#7d838b', g='#4f8a5b', st='#b5544d', car='#93a2b3', tub='#9ccbd6', step='#cfc8bd')


def floor(c, lv, width):
    rs = c['rooms'][lv]
    x0, x1 = min(r[2] for r in rs), max(r[3] for r in rs); y0, y1 = min(r[4] for r in rs), max(r[5] for r in rs)
    s = min((width - 60) / (x1 - x0), 24)
    W, H = int((x1 - x0) * s + 60), int((y1 - y0) * s + 100)
    im = Image.new('RGB', (width, H), 'white'); d = ImageDraw.Draw(im); ox = (width - (x1 - x0) * s) / 2
    P = lambda x, y: (ox + (x - x0) * s, 70 + (y1 - y) * s)
    def rect(a, b, e, g, **k): p, q = P(a, g), P(b, e); d.rectangle([p[0], p[1], q[0], q[1]], **k)
    d.text((30, 14), lv, font=F(32, True), fill='#222')
    for r in rs: rect(*r[2:], fill=COL[r[1]], outline='#222', width=5)
    for r in rs:
        for a, b, e, g, k in furn(r[1], *r[2:]): rect(a, b, e, g, fill=FC[k], outline='#6d665c', width=1)
    for ax, at, s0, s1 in c['doors'][lv]:
        p, q = (P(at, s1), P(at, s0)) if ax == 'x' else (P(s0, at), P(s1, at))
        d.line([p, q], fill='#e8a33a', width=8)
    for r in rs:
        n, k, a, b, e, g = r
        lx, ly = P(a, g); ww = (b - a) * s - 14
        words = [n]
        fs = 21
        while fs > 14 and F(fs, True).getlength(n) > ww: fs -= 1
        if F(fs, True).getlength(n) > ww:
            t = n.split(); h = len(t) // 2 or 1; words = [' '.join(t[:h]), ' '.join(t[h:])]
        words.append(f'{b - a:g} x {g - e:g} m')
        if k in LOW: ly += (g - e) * s - len(words) * (fs + 2) - 12
        for i, t in enumerate(words):
            f = F(fs - (5 if i == len(words) - 1 else 0), i < len(words) - 1); d.text((lx + 8, ly + 3 + i * (fs + 2)), t, font=f, fill='#111', stroke_width=3, stroke_fill=COL[k])
    return im


def wrap(t, f, w):
    out, cur = [], ''
    for x in t.split():
        if f.getlength(cur + ' ' + x) > w: out.append(cur); cur = x
        else: cur = (cur + ' ' + x).strip()
    return out + [cur]


for c in data.ALL:
    W = 1200; parts = []
    hd = Image.new('RGB', (W, 170), '#16181b'); d = ImageDraw.Draw(hd)
    d.text((30, 20), f"{c['key']}  {c['title']}", font=F(56, True), fill='#e8b64c'); d.text((32, 100), c['sub'], font=F(24), fill='white')
    d.text((32, 132), f"Lot about {c['lot'][0]} x {c['lot'][1]} m. Location, name and colours can change.", font=F(20), fill='#b8bcc2'); parts.append(hd)
    for lv in c['rooms']: parts.append(floor(c, lv, W))
    kinds = [k for rs in c['rooms'].values() for r in rs for k in [r[1]]]
    ft = Image.new('RGB', (W, 620), '#f4f1ec'); d = ImageDraw.Draw(ft); y = 20
    d.text((30, y), 'Secret routes and security', font=F(28, True), fill='#222'); y += 42
    for t in c['secret']: d.text((45, y), '•  ' + t, font=F(23), fill='#222'); y += 33
    y += 12; d.text((30, y), 'What makes it feel alive', font=F(28, True), fill='#222'); y += 42
    for k in LIFE:
        if k in kinds:
            nm = next(r[0] for rs in c['rooms'].values() for r in rs if r[1] == k)
            for i, t in enumerate(wrap(f'{nm}: {LIFE[k]}', F(21), W - 90)): d.text((45 if i == 0 else 65, y), ('•  ' if i == 0 else '') + t, font=F(21), fill='#222'); y += 29
    d.text((30, y + 10), 'Orange lines are doors or open doorways. Furniture is shown for scale.', font=F(19), fill='#666')
    parts.append(ft.crop((0, 0, W, y + 50)))
    s = Image.new('RGB', (W, sum(p.height for p in parts)), 'white'); y = 0
    for p in parts: s.paste(p, (0, y)); y += p.height
    s.save(T / 'out' / f"{c['key']}_plans.jpg", quality=90)
    v = Image.new('RGB', (1600, 170 + 3 * 900 + 20), '#16181b'); d = ImageDraw.Draw(v)
    d.text((30, 20), f"{c['key']}  {c['title']}", font=F(62, True), fill='#e8b64c'); d.text((32, 108), c['sub'], font=F(30), fill='white')
    for i, n in enumerate(('day', 'front_day', 'dusk')): v.paste(Image.open(T / 'out' / f"{c['key']}_{n}.png").convert('RGB'), (0, 170 + i * 910))
    v.save(T / 'out' / f"{c['key']}_views.jpg", quality=90)
print('PLANS_PASS')
