"""The stage 2 sheets of the picked concept: the 17 renders (stage2.py), both floor plans drawn from tools/life.py, what changed and what is open;
and the entrance sign, drawn from lot_plan.MONUMENT. Run: py -3 sheet2.py -> out/BlockBoyz_stage2.jpg, out/BlockBoyz_sign.jpg"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
T = Path(__file__).resolve().parent; sys.path.insert(0, str(T)); sys.path.insert(0, str(T.parent / 'tools'))
G = {'__name__': 'plans_head', '__file__': str(T / 'plans.py')}; exec((T / 'plans.py').read_text(encoding='utf-8').split('\nfor c in D.CONCEPTS')[0], G)
import life as L
F, floor, wrap, W, S, MX = (G[k] for k in ('F', 'floor', 'wrap', 'W', 'S', 'MX'))
Q = lambda x, y: (MX + (x + 1) * S, 60 + (31.5 - y) * S)
UP = ('mezz', 'landing', 'meeting', 'office', 'presoffice')
COL = [('planter', '#6fa060'), ('booth', '#8f6bb0'), ('sofa', '#a8714a'), ('chair', '#c39a78'), ('stool', '#c39a78'), ('speaker', '#222222'), ('arcade', '#d05a9a'), ('carpet', '#d9c9ea'), ('rug', '#d9dfe8'), ('dancefloor', '#c9a8f0'), ('stage', '#5a4a8a'), ('podium', '#8f6bb0'),
       ('photowall', '#c060d0'), ('bottles', '#b58a2e'), ('stalls', '#9fb8c0'), ('sinks', '#9fb8c0'), ('safe', '#7d838b'), ('tab', '#e6e0d0'), ('', '#a77f56')]
NAME = {'#stage': 'stage', '#dancefloor': 'LED dance floor', '#podium': 'podium', '#photowall': 'photo wall', '#reception': 'front desk', '#bottles': 'bottle wall', '#studio desk': 'mixing desk', '#vocal booth': 'vocal booth', '#stalls': 'stalls', '#sinks': 'sinks',
        'ch_chint09_seating_booth': 'booth', 'ex_off2a_boardtable': 'table', 'ex_office2a_desk': 'desk', 'h4_prop_h4_safe_01a': 'safe', 'sf_prop_sf_drum_kit_01a': 'drums', 'sf_prop_sf_sofa_chefield_01a': 'sofa', 'ch_prop_arcade_street_01b': 'arcade', 'ch_prop_arcade_street_01a': 'arcade'}


def plan(fl):
    G['P'].ROOMS_KEEP = G['P'].ROOMS; G['P'].ROOMS = ({}, {}); im = floor({'key': 'C', 'items': []}, fl); G['P'].ROOMS = G['P'].ROOMS_KEEP; d = ImageDraw.Draw(im)
    its = [i for i in L.PROPS + L.KIT if (i['room'] in UP) == bool(fl) and i['kind'] in ('floor', 'seat', 'flat')]
    for i in sorted(its, key=lambda i: i['kind'] != 'flat'): d.polygon([Q(*p[:2]) for p in i['poly']], fill=next(c for k, c in COL if k in i['model']), outline='#55504a')
    for i in its:
        if i['model'] in NAME: d.text(Q(i['x'], i['y']), NAME[i['model']], font=F(13, True), fill='#111', anchor='mm', stroke_width=2, stroke_fill='white')
    if not fl: d.rectangle([*Q(9.4, 5.05), *Q(12.6, 2.95)], fill='#3f8a57', outline='#55504a'); d.text(Q(11, 4), 'pool table', font=F(13, True), fill='#111', anchor='mm', stroke_width=2, stroke_fill='white')
    for x, y, t in (((1.2, 25.6, "Men's"), (13.0, 26.4, "Women's"), (1.2, 15.6, 'Lobby'), (10.6, .9, 'Pool room')) if not fl else ((4.6, 27.6, 'Studio'), (11.6, 28.2, 'President'), (1.4, 14.2, 'Landing'), (10.6, .9, 'Meeting room'))): d.text(Q(x, y), t, font=F(19, True), fill='#222', stroke_width=4, stroke_fill='#fafafa')
    return im


def text(head, lines, bg='#15151a'):
    im = Image.new('RGB', (W, 4000), bg); d = ImageDraw.Draw(im); y = 26; d.text((40, y), head, font=F(50, True), fill='white'); y += 78
    for t, f, col in lines:
        for l in wrap(d, t, f, W - 80): d.text((40, y), l, font=f, fill=col); y += f.size + 9
        y += 7
    return im.crop((0, 0, W, y + 18))


def shot(n, t, w):
    im = Image.open(T / 'out' / f'S2_{n}.png').convert('RGB').resize((w, w * 720 // 1280), Image.LANCZOS); s = 30 if w == W else 22
    ImageDraw.Draw(im).text((18, im.height - s - 20), t, font=F(s, True), fill='white', stroke_width=3, stroke_fill='black'); return im


def pair(a, b):
    w = W // 2; i, j = shot(*a, w), shot(*b, w); r = Image.new('RGB', (W, i.height)); r.paste(i, (0, 0)); r.paste(j, (w, 0)); return r


def save(ims, n):
    s = Image.new('RGB', (W, sum(i.height for i in ims)), 'white'); y = 0
    for i in ims: s.paste(i, (0, y)); y += i.height
    s.save(T / 'out' / n, quality=88); print(n, s.size)


B, Y = F(27), '#f0d890'
save([text('C.  BLOCK PARTY: the drawings', [('Real GTA furniture at its real size, in the real building. The trucks are stand-ins: the building ships with empty bays.', B, Y)]),
      shot('hall', 'The hall from the mezzanine', W), shot('party', 'Stage and dance floor', W), shot('floor', 'From the dance floor, back to the bar', W), shot('aisle', 'The aisle', W),
      pair(('booths', 'VIP booths'), ('bar', 'The bar')), pair(('photo', 'Photo wall'), ('mezz', 'Mezzanine booth')), pair(('pool', 'Pool room'), ('lobby', 'Lobby')), pair(('landing', 'Landing'), ('meet', 'Meeting room')),
      pair(('pres', "President's office"), ('pres2', "President's office")), pair(('studio', 'Recording studio'), ('mens', "Men's room")), shot('womens', "Women's room", W),
      plan(0), plan(1),
      text('Different from the concept picture', [(t, B, '#dddddd') for t in (
          '• The light truss runs the whole length of the hall and hangs higher, so it does not block the view from the mezzanine.',
          '• Three booths at the glass instead of two. Sofas on a rug in the lobby and on the landing.',
          "• The studio also has drums, guitars and an amp. The meeting room gets a safe and a sofa. Arcade machines on the landing. Two urinals in the men's room, not three.")]),
      text('Not confirmed until it is tested in the game', [(t, B, '#dddddd') for t in (
          '• Some of this furniture comes from Rockstar interiors. If a piece will not show in our building, I make our own version of it.',
          '• Colors and brightness will shift in the game.',
          '• The LED floor and screen glow but do not move. Music, a moving light show and dancers are scripts, not part of the map.')])], 'BlockBoyz_stage2.jpg')

# ---------------- the sign
import lot_plan as LP, site_plan as SP
M = LP.MONUMENT; OLD = dict(x=894.0, y=513.5, w=3.2, h=3.4); w, h = W, 800; im = Image.new('RGB', (w, h), '#1c2233'); d = ImageDraw.Draw(im); K = 88; gy = 720
d.rectangle([0, gy, w, h], fill='#2e3a2a'); logo = Image.open(T.parent / 'tex' / 'life' / 'mono.png').convert('RGB')
for cx, o, t in ((260, OLD, 'before'), (940, M, 'now')):
    k = o['h'] / 3.4; bw, bh = o['w'] * K, o['h'] * K; x0, y0 = cx - bw / 2, gy - bh
    d.rectangle([x0, y0, x0 + bw, gy], fill='#0c0c0e'); d.rectangle([x0, gy - .6 * k * K, x0 + bw, gy], fill='#b8b5ad'); d.rectangle([x0 - 4, y0, x0 + bw + 4, y0 + .12 * k * K], fill='#b8b5ad')
    s = int(min(o['w'] - .6 * k, o['h'] - 1.2 * k) * K); zc = gy - (.6 * k + o['h'] - .12 * k) / 2 * K; im.paste(logo.resize((s, s)), (int(cx - s / 2), int(zc - s / 2)))
    d.text((cx, gy + 38), f"{t}: {o['w'] * 3.281:.0f} ft wide, {o['h'] * 3.281:.0f} ft tall", font=F(30, True), fill='white', anchor='mm')
px = 480; d.ellipse([px - 14, gy - 1.8 * K, px + 14, gy - 1.8 * K + 30], fill='#e8c8a0'); d.rounded_rectangle([px - 22, gy - 1.8 * K + 32, px + 22, gy], 12, fill='#8fa0b8')
x0, x1, y0, y1 = 850, 930, 455, 545; ks = W / (x1 - x0); pm = Image.new('RGB', (W, int((y1 - y0) * ks)), '#c9c6bd'); d = ImageDraw.Draw(pm); R = lambda x, y: ((x - x0) * ks, (y1 - y) * ks)
import shapely.geometry as sg
d.polygon([R(*p) for p in SP.SITE], fill='#a9c795'); L_ = sg.Polygon(LP.lot() if callable(getattr(LP, 'lot', None)) else __import__('json').load(open(T.parent / 'site_outline.json'))['lot']); d.polygon([R(*p) for p in L_.exterior.coords], fill='#8b8f96')
for o, c, t in ((OLD, '#d08080', 'old spot'), (M, '#c01818', 'new sign')):
    a, b = (o['w'] / 2, .6) if o is M else (.3, 1.6); d.rectangle([*R(o['x'] - a, o['y'] + b), *R(o['x'] + a, o['y'] - b)], fill=c); d.text((R(o['x'], o['y'])[0], R(o['x'], o['y'] - b)[1] + 30), t, font=F(32, True), fill='#111', anchor='mm', stroke_width=3, stroke_fill='white')
d.text(R(886, SP.DRIVE['yc']), 'the way in', font=F(32, True), fill='white', anchor='mm', stroke_width=3, stroke_fill='#333'); d.text(R(914, 486), 'Marlowe Dr', font=F(32, True), fill='#222', anchor='mm')
save([text('The entrance sign', [('To the left as you drive in, on the grass, and about twice the size. Two faces, across the road, so you read it coming and going.', B, Y)]), im, pm], 'BlockBoyz_sign.jpg')
print('SHEET2_PASS')
