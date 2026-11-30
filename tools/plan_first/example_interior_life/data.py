"""Block Boyz, the life inside (Antonio 2026-11-29: "let's go through the process of giving the building more life like we did with the
new MLO"): three truly different concepts for the SAME shell, as data. Building frame (x east, y north, metres), floors 0 and FF.
Each item: (room, kind, x, y, w, d, h, heading); heading 0 = front to -y, 90 = +x, 180 = +y, 270 = -x. Run: py -3 data.py -> LIFE_CONCEPT_PASS"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import club_plan as P, concept_v3 as C
FF = P.FF
B = [b[0] for b in C.BAYS[1:]]                                # the lines between the bays
PIERS = [(b, 28.95) for b in B]                               # solid wall between two bay doors


def row(room, kind, x, y, w, d, h, hd, n, dx=0.0, dy=0.0): return [(room, kind, x + dx * i, y + dy * i, w, d, h, hd) for i in range(n)]


def rooms_wc():
    return (row('mens', 'stall', 2.9, 24.4, 1.2, 1.6, 2.0, 0, 3, 1.35) + row('mens', 'urinal', 8.15, 20.6, .45, .35, 1.1, 270, 3, 0, 1.0) + [('mens', 'sinks', 6.2, 18.45, 2.6, .55, .9, 180)]
            + row('womens', 'stall', 10.0, 26.4, 1.2, 1.6, 2.0, 0, 4, 1.35) + [('womens', 'sinks', 10.2, 18.45, 2.6, .55, .9, 180), ('womens', 'vanity', 16.3, 22.5, 2.2, .5, 1.6, 270)])


def office(room, x, y):
    return [(room, 'desk', x, y, 2.2, .9, .76, 0), (room, 'chair', x, y + 1.05, .65, .65, 1.1, 0), (room, 'chair', x - .6, y - 1.25, .6, .6, .9, 180), (room, 'chair', x + .6, y - 1.25, .6, .6, .9, 180)]


def meeting(x, y, w, n):
    o = [('meeting', 'table', x, y, w, 1.5, .76, 0)]
    for i in range(n):
        t = x - w / 2 + w * (i + .5) / n; o += [('meeting', 'chair', t, y - 1.15, .6, .6, 1.1, 180), ('meeting', 'chair', t, y + 1.15, .6, .6, 1.1, 0)]
    return o


POOL = [('poolroom', 'pool', 11.0, 4.0, 3.1, 2.0, .9, 0), ('poolroom', 'hightable', 7.6, 1.7, .7, .7, 1.1, 0), ('poolroom', 'hightable', 14.9, 5.6, .7, .7, 1.1, 0), ('poolroom', 'neon', 11.2, 7.88, 2.4, .06, .8, 0), ('poolroom', 'tv', 15.4, 7.86, 1.9, .08, 1.1, 0)]
for _x, _y in ((7.6, 1.7), (14.9, 5.6)): POOL += [('poolroom', 'stool', _x - .62, _y, .42, .42, .78, 0), ('poolroom', 'stool', _x + .62, _y, .42, .42, .78, 0)]
PRES = [('presoffice', 'neon', 10.6, 18.12, 1.8, .06, .8, 180), ('presoffice', 'tv', 14.8, 18.14, 1.9, .08, 1.1, 180)] + office('presoffice', 12.8, 23.8) + [('presoffice', 'rug', 12.8, 22.6, 4.4, 3.4, .02, 0)]

VAULT = dict(key='A', name='THE VAULT', line='Black, walnut and gold. A private club built round show trucks: cigars, poker, champagne, cash.',
    style=dict(wall=(.028, .026, .025), accent=(.83, .60, .22), wood=(.16, .075, .035), seat=(.10, .045, .025), floor=(.012, .012, .013), light=(1.0, .80, .55), club=(.07, .055, .045)),
    needs='Walnut slat walls and ceilings, gold LED lines, one ring light over the turntable. Rockstar casino and penthouse furniture.',
    things='Ring light over the turntable. Wheels on lit plinths. Cigar lounge at the glass. Poker hand left on the table. Whisky wall and a second bar. Cash counter and safes. Aquarium in the president\'s office.',
    items=[('hall', 'plinth', 28.0, 8.0, .9, .9, 1.0, 0), ('hall', 'plinth', 28.9, 9.4, .9, .9, .65, 0), ('hall', 'plinth', 39.9, 8.2, .9, .9, 1.0, 0), ('hall', 'plinth', 39.2, 9.6, .9, .9, .65, 0),
           ('hall', 'rug', 56.2, 7.2, 6.4, 5.0, .02, 0), ('hall', 'sofa', 56.2, 4.6, 2.8, 1.0, .85, 180), ('hall', 'sofa', 56.2, 9.9, 2.8, 1.0, .85, 0), ('hall', 'chair', 53.3, 7.2, .9, .9, .9, 90), ('hall', 'chair', 59.1, 7.2, .9, .9, .9, 270),
           ('hall', 'ctable', 56.2, 7.2, 1.5, .9, .42, 0), ('hall', 'plant', 52.6, 4.9, .8, .8, 2.0, 0), ('hall', 'plant', 60.4, 6.6, .8, .8, 2.0, 0), ('hall', 'poker', 56.5, 21.0, 2.6, 1.5, .78, 0),
           ('hall', 'bottles', 56.0, 28.0, 4.4, .5, 2.6, 0), ('hall', 'bar', 56.0, 26.0, 4.4, .7, 1.1, 0), ('hall', 'safe', 61.6, 20.0, .9, .8, 1.5, 270), ('hall', 'island', 56.6, 15.2, 3.6, 3.6, 1.1, 0), ('hall', 'trophies', 51.8, 18.2, 2.2, .5, 2.1, 0), ('hall', 'plant', 61.6, 17.2, .8, .8, 2.0, 0), ('hall', 'plant', 52.4, 23.6, .8, .8, 2.0, 0),
           ('hall', 'sofa', 18.2, 8.0, 3.0, .9, .85, 90), ('hall', 'ctable', 19.6, 8.0, .7, 1.2, .42, 0)]
          + row('hall', 'chair', 55.6, 19.8, .6, .6, .9, 180, 2, 1.8) + row('hall', 'chair', 55.6, 22.2, .6, .6, .9, 0, 2, 1.8) + row('hall', 'stool', 54.4, 25.1, .45, .45, .8, 180, 5, .8)
          + [('hall', 'cabinet', x, y, 1.5, .55, 1.0, 0) for x, y in PIERS]
          + POOL + [('poolroom', 'sofa', 4.9, 5.2, 2.2, .95, .85, 90), ('poolroom', 'ctable', 6.4, 5.2, .7, 1.1, .42, 0), ('poolroom', 'bottles', 8.1, 7.65, 2.6, .4, 2.2, 0)]
          + [('lobby', 'reception', 5.0, 12.6, 3.0, .8, 1.1, 180), ('lobby', 'bottles', 6.4, 17.6, 2.4, .4, 2.2, 0), ('lobby', 'plant', 15.9, 17.2, .8, .8, 2.0, 0)]
          + [('landing', 'sofa', 6.5, 17.3, 2.6, .9, .85, 0), ('landing', 'ctable', 6.5, 15.9, 1.2, .7, .42, 0), ('landing', 'plant', 7.0, 9.0, .8, .8, 2.0, 0)]
          + meeting(9.5, 2.6, 6.4, 5) + [('meeting', 'bottles', 8.6, 7.65, 2.4, .4, 2.2, 0)]
          + PRES + [('presoffice', 'safe', 9.3, 26.6, .9, .8, 1.5, 0), ('presoffice', 'cash', 12.2, 23.8, .5, .4, .2, 0), ('presoffice', 'aquarium', 16.3, 22.4, 3.0, .6, 1.9, 270)]
          + office('office', 4.6, 23.0) + [('office', 'countdesk', 7.9, 22.5, 2.4, .8, .9, 270), ('office', 'safe', 7.8, 25.6, .9, .8, 1.5, 270)]
          + [('mezz', 'sofa', 19.2, 26.4, 2.6, .9, .85, 180), ('mezz', 'ctable', 19.2, 27.8, 1.2, .7, .42, 0), ('mezz', 'sofa', 18.2, 9.0, 2.6, .9, .85, 90), ('mezz', 'ctable', 19.6, 9.0, .7, 1.2, .42, 0)] + rooms_wc())

SHOP = dict(key='B', name='THE SHOP', line='A working truck shop the crew lives in. Half-built trucks, tools out, arcade, jukebox, banners.',
    style=dict(wall=(.23, .085, .055), accent=(1.0, .06, .03), wood=(.30, .17, .08), seat=(.16, .08, .04), floor=(.20, .20, .20), light=(1.0, .88, .72), club=(.22, .10, .07)),
    needs='Brick and raw steel walls, red neon, tool walls between the bay doors, banners from the roof. Rockstar tuner and biker props.',
    things='Tool walls. An engine on a stand, one on the hoist. Tyre racks and a parts counter. Red neon BLOCK BOYZ. Club banners from the roof. Arcade, jukebox, vending. Pizza and cans out. Merch wall. Trophy case. Build sheets on the board.',
    items=[('hall', 'toolwall', x, y, 1.7, .6, 2.2, 0) for x, y in PIERS] + [('hall', 'bench', B[i], 21.8, 2.2, .8, .92, 90) for i in (0, 2)]
          + [('hall', 'engine', B[1], 20.6, .9, .9, 1.2, 0), ('hall', 'hoist', B[3], 20.4, .8, 1.3, 2.0, 0), ('hall', 'engine', 50.4, 5.6, .9, .9, 1.2, 0),
             ('hall', 'counter', 56.2, 21.6, 5.0, .8, 1.08, 0), ('hall', 'tyrerack', 54.6, 27.9, 2.6, .7, 3.2, 0), ('hall', 'tyrerack', 57.4, 27.6, 2.6, .7, 3.2, 0), ('hall', 'shelf', 61.8, 21.0, 3.0, .6, 2.2, 270), ('hall', 'tyres', 52.6, 25.2, .9, .9, 1.3, 0), ('hall', 'tyres', 52.5, 26.6, .9, .9, .9, 0),
             ('hall', 'rug', 56.4, 7.4, 5.4, 4.4, .02, 0), ('hall', 'sofa', 56.4, 5.0, 2.8, .95, .85, 180), ('hall', 'sofa', 53.4, 7.6, 2.4, .95, .85, 90), ('hall', 'pallet', 56.4, 7.5, 1.3, 1.1, .45, 0),
             ('hall', 'vend', 62.6, 16.6, 1.0, .8, 1.9, 270), ('hall', 'jukebox', 62.5, 18.2, .8, .7, 1.6, 270), ('hall', 'barrel', 59.4, 9.8, .6, .6, .9, 0), ('hall', 'barrel', 51.8, 9.6, .6, .6, .9, 0),
             ('hall', 'merch', 18.0, 8.0, 3.4, .6, 2.0, 90), ('hall', 'chassis', 56.4, 14.6, 6.4, 2.3, 1.2, 12), ('hall', 'cart', 51.8, 17.6, .9, .5, 1.0, 0), ('hall', 'cart', 60.4, 12.6, .9, .5, 1.0, 90), ('hall', 'bench', 51.6, 20.8, 2.2, .8, .92, 90), ('hall', 'tyres', 18.0, 11.0, .9, .9, 1.3, 0)]
          + row('hall', 'arcade', 61.6, 7.6, .75, .85, 1.8, 270, 2, -.35, -1.1)
          + POOL + [('poolroom', 'sofa', 4.9, 5.2, 2.2, .95, .85, 90), ('poolroom', 'pallet', 6.5, 5.2, 1.0, 1.0, .45, 0), ('poolroom', 'jukebox', 8.9, 7.45, .8, .6, 1.6, 0), ('poolroom', 'barrel', 14.9, 1.4, .6, .6, .9, 0), ('poolroom', 'arcade', 13.2, 7.4, .75, .8, 1.8, 0)]
          + [('lobby', 'counter', 5.0, 12.6, 3.0, .8, 1.08, 180), ('lobby', 'merch', 6.2, 17.5, 3.0, .6, 2.0, 0), ('lobby', 'tyres', 15.9, 17.2, .9, .9, 1.3, 0)]
          + [('landing', 'lockers', 6.5, 17.55, 4.0, .55, 1.9, 0), ('landing', 'pallet', 6.5, 15.0, 2.0, .6, .45, 0)]
          + meeting(9.5, 2.6, 5.4, 4) + [('meeting', 'board', 8.6, 7.75, 2.4, .2, 1.8, 0)]
          + PRES + [('presoffice', 'trophies', 16.3, 22.4, 2.6, .5, 2.2, 270), ('presoffice', 'safe', 9.3, 26.6, .9, .8, 1.5, 0)]
          + office('office', 4.6, 23.0) + [('office', 'shelf', 7.9, 23.5, 3.0, .5, 2.2, 270), ('office', 'board', 5.6, 18.25, 2.2, .2, 1.8, 180)]
          + [('mezz', 'sofa', 18.3, 25.6, 2.6, .95, .85, 90), ('mezz', 'pallet', 19.8, 25.6, 1.0, 1.0, .45, 0), ('mezz', 'poker', 20.3, 27.8, 1.4, 1.2, .78, 0)] + row('mezz', 'arcade', 18.1, 8.4, .75, .8, 1.8, 90, 3, 0, 1.0) + rooms_wc())

PARTY = dict(key='C', name='BLOCK PARTY', line='A night club with trucks in it. Stage, LED dance floor, booths, two bars, light show.',
    style=dict(wall=(.02, .02, .035), accent=(.50, .04, 1.0), wood=(.05, .05, .06), seat=(.10, .03, .18), floor=(.02, .02, .025), light=(.70, .72, 1.0), club=(.05, .03, .08)),
    needs='LED floor and screen, light truss under the roof, violet strips. Rockstar nightclub props. Music and a moving light show are scripts, not part of the map.',
    things='Stage, DJ, LED wall and dance floor in the east end. Booths at the glass. Podiums by the turntable. Light truss. Arcade by the pool table. Photo wall. Recording studio upstairs.',
    items=[('hall', 'stage', 57.4, 22.4, 7.0, 4.6, .6, 0), ('hall', 'screen', 57.4, 24.5, 6.4, .25, 3.6, 0), ('hall', 'dj', 57.4, 22.4, 2.8, 1.0, 1.1, 0), ('hall', 'ledfloor', 56.4, 15.4, 8.4, 6.0, .03, 0), ('hall', 'speaker', 52.9, 20.6, .9, .9, 2.4, 0), ('hall', 'speaker', 61.8, 19.0, .9, .9, 2.4, 0),
           ('hall', 'booth', 53.4, 5.6, 3.4, 2.4, 1.1, 180), ('hall', 'booth', 57.6, 6.0, 3.4, 2.4, 1.1, 180), ('hall', 'hightable', 51.6, 10.0, .7, .7, 1.1, 0), ('hall', 'hightable', 60.6, 9.4, .7, .7, 1.1, 0),
           ('hall', 'photowall', 18.0, 8.4, 4.0, .4, 2.4, 90), ('hall', 'rug', 19.6, 8.4, 2.0, 3.0, .02, 0), ('hall', 'podium', 28.6, 9.0, 1.2, 1.2, .7, 0), ('hall', 'podium', 39.6, 9.2, 1.2, 1.2, .7, 0)]
          + [('hall', 'speaker', x, y, .9, .6, 1.6, 0) for x, y in PIERS]
          + POOL + [('poolroom', 'booth', 5.8, 5.0, 2.6, 2.0, 1.1, 90)] + row('poolroom', 'arcade', 8.4, 7.4, .75, .8, 1.8, 0, 3, 1.0)
          + [('lobby', 'reception', 5.0, 12.6, 3.0, .8, 1.1, 180), ('lobby', 'photowall', 6.2, 17.6, 3.4, .4, 2.4, 0), ('lobby', 'plant', 15.9, 17.2, .8, .8, 2.0, 0)]
          + [('landing', 'booth', 6.9, 16.6, 3.4, 2.2, 1.1, 0)] + meeting(9.5, 2.6, 4.8, 4) + [('meeting', 'bottles', 8.6, 7.65, 2.4, .4, 2.2, 0)]
          + PRES + [('presoffice', 'sofa', 16.2, 21.6, 2.6, .9, .85, 270), ('presoffice', 'bottles', 8.85, 24.0, 2.0, .4, 2.2, 90)]
          + [('office', 'desk', 4.8, 24.0, 3.0, 1.0, .9, 0), ('office', 'chair', 4.8, 25.1, .65, .65, 1.1, 0), ('office', 'speaker', 2.9, 24.2, .5, .5, 1.3, 0), ('office', 'speaker', 6.8, 24.2, .5, .5, 1.3, 0), ('office', 'sofa', 6.2, 18.8, 2.6, .9, .85, 180), ('office', 'micbooth', 7.5, 22.0, 2.0, 1.4, 2.2, 270)]
          + [('mezz', 'booth', 18.8, 26.2, 2.6, 2.6, 1.1, 90), ('mezz', 'booth', 18.9, 8.8, 3.0, 2.4, 1.1, 90), ('mezz', 'hightable', 21.0, 11.6, .7, .7, 1.1, 0)] + rooms_wc())
CONCEPTS = [VAULT, SHOP, PARTY]


def poly_of(room):
    from shapely.geometry import Polygon
    if room == 'mezz': return [(17.35, P.MEZZ_Y0 + .1), (P.MEZZ_X1 - .15, P.MEZZ_Y0 + .1), (P.MEZZ_X1 - .15, 29.2), (17.35, 29.2)], FF
    pts = P.RUN['back'] + P.RUN['front'] + P.RUN['east'][1:-1] if room == 'hall' else P.RUN['club']
    q = Polygon(pts).buffer(-.31, join_style=2)
    if room == 'hall': return list(q.exterior.coords)[:-1], 0.0
    fl = 0 if room in P.ROOMS[0] else 1; x0, x1, y0, y1 = P.ROOMS[fl][room]; h = .07
    q = q.intersection(Polygon([(x0 + h, y0 + h), (x1 - h, y0 + h), (x1 - h, y1 - h), (x0 + h, y1 - h)]))
    return list(q.exterior.coords)[:-1], FF * fl


def rect(it):
    _, k, x, y, w, d, h, hd = it; a = math.radians(hd); c, s = math.cos(a), math.sin(a)
    return [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


FLAT = ('rug', 'ledfloor', 'cash'); ONSTAGE = ('dj', 'screen', 'neon', 'tv')
BAYW = P.BAY_DOOR[0] / 2
KEEP = {'hall': [('drive-in 1', 20.8, 26.2, -4, 2.0), ('drive-in 2', 37.8, 43.2, -4, -.5), ('the aisle', 22.5, 51.0, 11.0, 15.2), ('the zone door', 17.3, 18.6, 12.0, 14.4), ('the lounge slider', 62.0, 64, 10.8, 14.0), ('the back door', 19.3, 21.0, 28.4, 30)]
                + [(f'lift {i}', (a + b) / 2 - 2.0, (a + b) / 2 + 2.0, 22.6, 27.0) for i, (a, b) in enumerate(C.BAYS[:4])] + [(f'bay door {i}', (a + b) / 2 - BAYW, (a + b) / 2 + BAYW, 16, 30) for i, (a, b) in enumerate(C.BAYS)],
        'poolroom': [('the door', 4.0, 6.4, 6.8, 8)], 'lobby': [('the pool room door', 4.0, 6.4, 8, 9.4), ('a door', 3.0, 4.0, 16.8, 18), ('a door', 12.0, 13.0, 16.8, 18), ('the zone door', 15.8, 17, 12.0, 14.4), ('the stair', 11.0, 17.0, 8.0, 10.2)],
        'mens': [('the door', 3.0, 4.0, 18, 19.2)], 'womens': [('the door', 12.0, 13.0, 18, 19.2)], 'meeting': [('the door', 4.0, 5.0, 6.8, 8)],
        'landing': [('a door', 4.0, 5.0, 8, 9.2), ('a door', 3.0, 4.0, 16.8, 18), ('a door', 12.0, 13.0, 16.8, 18), ('the zone door', 15.8, 17, 12.0, 13.5), ('the stair', 11.2, 16.8, 8.0, 10.0), ('the deck slider', 0, 1.6, 12.4, 15.6)],
        'office': [('the door', 3.0, 4.0, 18, 19.2)], 'presoffice': [('the door', 12.0, 13.0, 18, 19.2)], 'mezz': [('the landing door', 17.3, 18.4, 12.0, 13.5), ('the DJ', 18.6, 22, 16.4, 20.6)]}


def check():
    from shapely.geometry import Polygon, box, Point
    bad = []
    for c in CONCEPTS:
        its = [(i, Polygon(rect(i))) for i in c['items']]
        for i, p in its:
            pl, z = poly_of(i[0])
            if not Polygon(pl).buffer(.02).contains(p): bad.append((c['key'], i[0], i[1], i[2:4], 'outside its room'))
            if i[1] in FLAT: continue
            for n, x0, x1, y0, y1 in KEEP.get(i[0], []):
                if p.intersection(box(x0, y0, x1, y1)).area > .01: bad.append((c['key'], i[0], i[1], i[2:4], 'blocks ' + n))
            if i[0] == 'hall':
                tx, ty, tr, _ = C.TURNTABLE
                if p.distance(Point(tx, ty)) < tr + .5: bad.append((c['key'], i[1], i[2:4], 'on the turntable'))
                for x, y, h in C.DISPLAY[1:]:
                    if p.distance(Point(x, y)) < 1.4: bad.append((c['key'], i[1], i[2:4], 'in a display truck'))
                if p.intersection(box(17.3, 15.4, 21.2, 29)).area > .01: bad.append((c['key'], i[1], i[2:4], 'in the bar'))
        so = [(i, p) for i, p in its if i[1] not in FLAT + ONSTAGE]
        for a in range(len(so)):
            for b in range(a):
                if so[a][0][0] == so[b][0][0] and so[a][1].intersection(so[b][1]).area > .02: bad.append((c['key'], so[a][0][0], so[a][0][1], so[a][0][2:4], 'in', so[b][0][1]))
    return bad


if __name__ == '__main__':
    b = check(); [print(x) for x in b]; print('LIFE_CONCEPT_PASS' if not b else 'LIFE_CONCEPT_FAIL', [len(c['items']) for c in CONCEPTS])
