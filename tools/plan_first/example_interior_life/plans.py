"""One phone-width sheet per life concept: the renders, then both floor plans with the furniture (data.py, the shell's real walls).
Run: py -3 plans.py  -> out/<key>_sheet.png"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import data as D
T = Path(__file__).resolve().parent; P, C, FF = D.P, D.C, D.FF
F = lambda s, b=False: ImageFont.truetype('C:/Windows/Fonts/' + ('segoeuib.ttf' if b else 'segoeui.ttf'), s)
W = 1500; S = 22.0; MX = (W - 66 * S) / 2
COL = {'sofa': '#a8714a', 'booth': '#8f6bb0', 'chair': '#c39a78', 'stool': '#c39a78', 'bar': '#7a4a24', 'counter': '#7d838b', 'reception': '#7a4a24', 'bottles': '#b58a2e', 'trophies': '#b58a2e', 'island': '#b58a2e', 'pool': '#3f8a57', 'poker': '#3f8a57', 'rug': '#e6d3c6',
       'plant': '#6fa060', 'arcade': '#d05a9a', 'jukebox': '#e08a2e', 'vend': '#c43a30', 'toolwall': '#c43a30', 'bench': '#b58a5a', 'engine': '#7d838b', 'hoist': '#c43a30', 'chassis': '#c43a30', 'cart': '#c43a30', 'tyrerack': '#333', 'tyres': '#333', 'stage': '#5a4a8a', 'ledfloor': '#c9a8f0', 'screen': '#7a30d0', 'dj': '#222',
       'speaker': '#222', 'safe': '#7d838b', 'aquarium': '#58a8d8', 'photowall': '#c060d0', 'neon': '#e0302a', 'tv': '#3a6ab0', 'stall': '#9fb8c0', 'urinal': '#9fb8c0', 'sinks': '#9fb8c0', 'vanity': '#9fb8c0', 'micbooth': '#8f6bb0', 'lockers': '#c43a30'}
NAME = {'ctable': 'table', 'countdesk': 'cash desk', 'hightable': '', 'stool': '', 'chair': '', 'stall': '', 'urinal': '', 'plant': '', 'rug': '', 'neon': 'neon', 'tv': 'TV', 'cash': '', 'cart': '', 'bottles': 'bottle wall', 'tyrerack': 'tyre rack', 'toolwall': 'tools', 'chassis': 'bare chassis', 'photowall': 'photo wall', 'ledfloor': 'LED dance floor', 'dj': 'DJ', 'micbooth': 'mic booth', 'pallet': '', 'island': 'champagne bar', 'podium': 'podium', 'plinth': 'wheel'}


def floor(c, fl):
    im = Image.new('RGB', (W, int(36 * S) + 70), 'white'); d = ImageDraw.Draw(im); Q = lambda x, y: (MX + (x + 1) * S, 60 + (31.5 - y) * S)
    d.text((MX, 8), 'Ground floor' if fl == 0 else 'Upper floor (the hall below shown pale)', font=F(30, True), fill='#222')
    out = [p for _, r in P.RUNS for p in r]; d.polygon([Q(*p) for p in out], fill='#f4f3f1' if fl == 0 else '#fafafa', outline='#222')
    d.line([Q(*p) for p in out + out[:1]], fill='#222', width=6)
    if fl: d.polygon([Q(17.3, P.MEZZ_Y0), Q(P.MEZZ_X1, P.MEZZ_Y0), Q(P.MEZZ_X1, 29.5), Q(17.3, 29.5)], fill='#efe6da', outline='#555')
    d.line([Q(P.ZONE_X, P.y_at('f', 17)), Q(P.ZONE_X, P.y_at('b', 17))], fill='#222', width=6)
    for ax, at, f in P.PARTS:
        if f == fl: d.line([Q(P.x_at('f' if at < 14 else 'b', 'w', at), at), Q(17, at)] if ax == 'y' else [Q(at, 18), Q(at, P.y_at('b', at))], fill='#222', width=4)
    for ax, at, a, b, f, leaf in P.DOORS_IN:
        if f == fl: d.line([Q(a, at), Q(b, at)], fill='#e8a33a', width=7)
    for y0, y1, f in P.ZONE_DOORS:
        if f == fl: d.line([Q(17, y0), Q(17, y1)], fill='#e8a33a', width=7)
    h = P.STAIR_HOLE; d.rectangle([*Q(h[0], h[3]), *Q(h[1], h[2])], fill='#dcd8d0', outline='#888'); d.text(Q(h[0] + .3, h[3] - .3), 'stair', font=F(14), fill='#555')
    if fl == 0:
        x, y, r, _ = C.TURNTABLE; a, b = Q(x - r, y + r), Q(x + r, y - r); d.ellipse([*a, *b], outline='#888', width=3); d.text(Q(x - 2, y + 4.2), 'turntable', font=F(15), fill='#777')
        for i, (b0, b1) in enumerate(C.BAYS): d.rectangle([*Q(b0, 29.5), *Q(b1, P.RAIL_Y)], outline='#d0b060', width=2); d.text(Q(b0 + .4, 18.0), f'bay {i + 1}' if i < 4 else 'wash', font=F(15), fill='#998040')
        for x, y, hd in C.DISPLAY + [((b0 + b1) / 2, 23.5, 90) for b0, b1 in C.BAYS[:4]]:
            q = D.rect(('', '', x, y, 7.0, 2.5, 0, hd)); d.polygon([Q(*p) for p in q], fill='#d7dde4', outline='#8a96a4')
        d.rectangle([*Q(19.2, 26.8), *Q(20.0, 16.5)], fill='#7a4a24'); d.rectangle([*Q(17.3, 28.6), *Q(17.85, 15.6)], fill='#b58a2e'); d.text(Q(20.2, 27.8), 'bar', font=F(15), fill='#333')
        for i in range(13): x, y = Q(20.6, 17.1 + .8 * i); d.ellipse([x - 4, y - 4, x + 4, y + 4], fill='#c39a78')
    rooms = [(n, r) for n, r in P.ROOMS[fl].items()]
    for n, r in rooms:
        x0 = max(r[0], P.x_at('f', 'w', max(r[2], -2)) if r[2] < 14 else P.x_at('b', 'w', min(r[3], 28)) if r[3] > 18 else 0)
        pos = {'poolroom': (12.6, .9), 'lobby': (8.4, 15.6), 'mens': (1.6, 22.3), 'womens': (9.0, 22.6), 'meeting': (11.4, .4), 'landing': (9.6, 12.6), 'office': (1.6, 20.6), 'presoffice': (8.8, 21.0)}[n]
        d.text(Q(*pos), {'poolroom': 'Pool room', 'lobby': 'Lobby', 'mens': "Men's", 'womens': "Women's", 'meeting': 'Meeting room', 'landing': 'Landing', 'office': 'Studio' if c['key'] == 'C' else 'Office', 'presoffice': "President"}[n], font=F(18, True), fill='#222')
    its = [i for i in c['items'] if (i[0] in P.ROOMS[fl] or (i[0] == 'hall' and fl == 0) or (i[0] == 'mezz' and fl == 1))]
    for i in sorted(its, key=lambda q: q[1] not in D.FLAT):
        d.polygon([Q(*p) for p in D.rect(i)], fill=COL.get(i[1], '#a77f56'), outline='#55504a')
    for i in its:
        t = NAME.get(i[1], i[1])
        if t and (i[4] >= 1.2 or i[1] in ('jukebox', 'vend', 'safe', 'engine', 'hoist')): x, y = Q(i[2], i[3]); d.text((x, y), t, font=F(13, True), fill='#111', anchor='mm', stroke_width=2, stroke_fill='white')
    if fl: d.text(Q(18.2, 18.6), 'DJ', font=F(16, True), fill='#333'); d.text(Q(17.6, 22.5), 'Mezzanine', font=F(16, True), fill='#333')
    return im


def wrap(d, t, f, w):
    o, l = [], ''
    for q in t.split():
        if f.getlength(l + ' ' + q) > w: o.append(l); l = q
        else: l = (l + ' ' + q).strip()
    return o + [l]


for c in D.CONCEPTS:
    k = c['key']; V = [('hall', 'The hall from the mezzanine, night'), ('east', 'The east end'), ('bays', 'Back toward the bar and bays'), ('pool', 'Pool room'), ('pres', "President's office"), ('meet', 'Meeting room')]
    ims = []
    hd = Image.new('RGB', (W, 330), '#15151a'); d = ImageDraw.Draw(hd); d.text((40, 24), f'{k}.  {c["name"]}', font=F(58, True), fill='white'); y = 108
    for t, f, col in ((c['line'], F(28), '#f0d890'), ('In it: ' + c['things'], F(23), '#ddd'), ('Needs: ' + c['needs'], F(23), '#aab')):
        for l in wrap(d, t, f, W - 80): d.text((40, y), l, font=f, fill=col); y += f.size + 7
        y += 5
    ims.append(hd.crop((0, 0, W, y + 14)))
    for n, t in V:
        p = T / 'out' / f'{k}_{n}.png'
        if not p.exists(): continue
        im = Image.open(p).resize((W, W * 720 // 1280)) if n in ('hall', 'east', 'bays') else Image.open(p)
        if n in ('hall', 'east', 'bays'): ImageDraw.Draw(im).text((24, im.height - 48), t, font=F(28, True), fill='white', stroke_width=3, stroke_fill='black'); ims.append(im)
    sm = [Image.open(T / 'out' / f'{k}_{n}.png').resize((W // 3, W // 3 * 720 // 1280)) for n, _ in V[3:] if (T / 'out' / f'{k}_{n}.png').exists()]
    if sm:
        r = Image.new('RGB', (W, sm[0].height)); [r.paste(i, (W // 3 * j, 0)) for j, i in enumerate(sm)]; d = ImageDraw.Draw(r)
        for j, (_, t) in enumerate(V[3:]): d.text((W // 3 * j + 12, r.height - 34), t, font=F(20, True), fill='white', stroke_width=3, stroke_fill='black')
        ims.append(r)
    ims += [floor(c, 0), floor(c, 1)]
    s = Image.new('RGB', (W, sum(i.height for i in ims)), 'white'); y = 0
    for i in ims: s.paste(i, (0, y)); y += i.height
    s.save(T / 'out' / f'{k}_sheet.png'); print(k, s.size)
print('SHEETS_PASS')
