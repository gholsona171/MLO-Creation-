"""Three concept layouts in the client's style (white render, steep slate gables, black frames, brass screens, pool, helipad, walled
garden). Metres; x east, y north, street side south. Concepts only: the site is not known yet. FF 3.6 = 18 risers of 0.20.
blocks: (name, x0, x1, y0, y1, base, eave, roof); roof ('gx', rise) = ridge along x, ('gy', rise) = ridge along y, ('flat',)
rooms: level -> [(name, kind, x0, x1, y0, y1)]; doors: level -> [(axis of the wall plane, at, s0, s1)]"""
FF = 3.6
A = dict(
    key='A', title='THE COURTYARD', sub='One big house wrapped round the pool. Lab and vault hidden underneath.',
    lot=(64, 64), gate=(27, 37), pool=[(27, 43, 42.5, 49.5)], spa=(45.2, 48.2, 43.5, 46.5), pad=(3, 17, 48, 62), padz=1.2,
    court=[(22, 57, 2, 16), (19, 44, 16, 22)], paving=[(18, 44, 33, 41), (24.5, 60, 41, 52)],
    blocks=[('main', 18, 44, 22, 33, 0, 7.0, ('gx', 4.6)), ('west', 8, 18, 22, 44, 0, 7.0, ('gy', 5.0)),
            ('garage', 44, 56, 16, 31, 0, 4.2, ('gy', 4.2)), ('entry', 28, 34, 19.5, 24, 0, 7.0, ('gy', 3.6)),
            ('poolhouse', 48, 60, 53, 61, 0, 3.4, ('flat',)), ('gate', 20.5, 25, 1.5, 6, 0, 3.2, ('flat',))],
    terrace=[(18, 44, 33, 37.2, 3.2)], chimney=[(7.2, 8.4, 36, 38, 14.0), (24, 25.4, 27, 28.2, 13.2)], firepit=[(21.5, 46.5)],
    trees=[(19.5, 60), (46, 34), (60, 34), (4, 30), (4, 12), (14, 10), (61, 10), (24, 59), (36, 57), (44, 59)],
    cars=[(47, 8, 90), (52, 8, 90), (40, 10, 60)], umb=[(30, 51), (36, 51), (41, 51)],
    rooms={
        'GROUND': [('Great room', 'lounge', 8, 18, 33, 44), ('Kitchen + dining', 'kitchen', 8, 18, 22, 33),
                   ('Foyer + stairs', 'foyer', 28, 34, 19.5, 33), ('Boss office', 'office', 18, 28, 22, 27.5),
                   ('Family room', 'lounge', 18, 28, 27.5, 33), ('Bar + games', 'games', 34, 44, 22, 33),
                   ('Garage, 3 cars', 'garage', 44, 56, 16, 27), ('Gear', 'store', 44, 49, 27, 31),
                   ('Security', 'security', 49, 56, 27, 31), ('Pool bar', 'bar', 48, 55, 53, 61), ('Sauna + WC', 'bath', 55, 60, 53, 61)],
        'UPPER': [('Master suite', 'bed', 8, 18, 22, 33), ('Open to great room', 'void', 8, 18, 33, 44),
                  ('Gallery', 'hall', 18, 28, 29.5, 33), ('Dressing', 'closet', 18, 23, 22, 29.5), ('Master bath', 'bath', 23, 28, 22, 29.5),
                  ('Landing', 'stair', 28, 34, 19.5, 33), ('Bedroom 2', 'bed', 34, 44, 22, 27.5), ('Bedroom 3', 'bed', 34, 44, 27.5, 33)],
        'BASEMENT (hidden)': [('Vault lobby', 'stair', 28, 34, 22, 33), ('Armory', 'armory', 18, 28, 22, 27.5),
                              ('Stash + money count', 'stash', 18, 28, 27.5, 33), ('Meeting room', 'meeting', 34, 44, 22, 27.5),
                              ('Packing', 'packing', 34, 44, 27.5, 33), ('Drug lab', 'lab', 44, 56, 16, 31)]},
    doors={
        'GROUND': [('y', 33, 11, 15), ('x', 18, 28.5, 31.5), ('x', 28, 24, 25), ('x', 28, 29, 32), ('x', 34, 25, 28), ('x', 44, 24, 25),
                   ('y', 27, 46, 47), ('y', 27, 52, 53), ('y', 19.5, 30, 32), ('x', 55, 56, 57), ('x', 48, 56, 60), ('x', 18, 38, 43)],
        'UPPER': [('x', 18, 30.5, 31.5), ('x', 18, 25, 26), ('x', 23, 25, 26), ('x', 28, 30.5, 31.5), ('x', 34, 24, 25), ('x', 34, 30, 31)],
        'BASEMENT (hidden)': [('x', 28, 24, 25), ('x', 28, 30, 31), ('x', 34, 24, 25), ('x', 34, 30, 31), ('x', 44, 29, 30)]},
    secret=['Bookcase in the boss office slides to the basement stair', 'Second way out: lab tunnel up to the pool house',
            'Garage roll-up doors face the motor court'],
    cam=((4, 122, 54), (32, 34, -1), 32), front=((58, -52, 40), (33, 27, 1), 30))
B = dict(
    key='B', title='THE RIDGE HOUSE', sub='A long barn on two levels for a hillside. Party floor opens to the pool, helipad on the garage roof.',
    lot=(52, 66), gate=(22, 31), pool=[(9, 35, 48, 55)], spa=(37, 40.5, 49.5, 53), pad=(3, 17, 5, 19), padz=4.85,
    court=[(18, 50, 2, 16.5)], low=(0, 52, 38, 66, -3.6), paving=[(3, 49, 41, 57)],
    blocks=[('barn', 8, 42, 26, 38, 0, 6.8, ('gx', 5.4)), ('entry', 29, 38, 16.5, 30, 0, 6.8, ('gy', 4.6)), ('gable', 9, 19, 32, 38.8, 0, 6.8, ('gy', 4.9)),
           
            ('link', 13, 29, 20, 26, 0, 3.4, ('flat',)), ('garage', 2, 18, 4, 20, 0, 4.4, ('flat',)),
            ('lower', 5, 46, 26, 41, -3.6, -0.02, ('flat',)), ('gate', 32.5, 36.5, 1.5, 6, 0, 3.2, ('flat',))],
    terrace=[], chimney=[(6.9, 8.2, 31, 33, 14.4)], firepit=[(43.5, 60)],
    trees=[(47, 22), (49, 30), (4, 30), (5, 60), (20, 61.5), (30, 61.5), (48, 44), (47, 10), (4, 23.5)],
    cars=[(41, 8, 90), (46, 8, 90), (24, 10, 120)], umb=[(13, 45), (19, 45), (31, 45)],
    rooms={
        'LOWER (party level)': [('Lounge + bar', 'bar', 17, 32, 30, 41), ('Games + DJ', 'games', 32, 46, 30, 41),
                                ('Spa + gym', 'gym', 5, 17, 30, 41), ('Vault hall + hidden stair', 'stair', 13, 29, 22, 30),
                                ('Stair hall', 'stair', 29, 46, 26, 30), ('Stash + armory', 'armory', 29, 46, 20, 26), ('Packing + count', 'packing', 2, 13, 20, 30),
                                ('Drug lab', 'lab', 2, 18, 4, 20)],
        'GROUND': [('Great room', 'lounge', 8, 20, 26, 38), ('Kitchen + dining', 'kitchen', 20, 31, 26, 38),
                   ('Cinema', 'cinema', 31, 42, 30, 38), ('Stair hall', 'stair', 31, 42, 26, 30), ('Foyer + stairs', 'foyer', 29, 38, 16.5, 26),
                   ('Boss office', 'office', 18, 29, 20, 26), ('Gear', 'store', 13, 18, 20, 26), ('Garage, 6 cars', 'garage', 2, 18, 4, 20)],
        'UPPER': [('Open to great room', 'void', 8, 16, 26, 38), ('Bedroom 2', 'bed', 16, 25, 32, 38), ('Bedroom 3', 'bed', 16, 25, 26, 32),
                  ('Master bath', 'bath', 25, 31, 32, 38), ('Gallery', 'hall', 25, 31, 26, 32), ('Master suite', 'bed', 31, 42, 26, 38),
                  ('Landing', 'stair', 29, 38, 16.5, 26)]},
    doors={
        'LOWER (party level)': [('x', 17, 34, 36), ('x', 32, 34, 37), ('y', 30, 22, 23), ('x', 29, 23, 24), ('x', 13, 27, 28), ('y', 30, 40, 41),
                                ('y', 20, 7, 8), ('y', 41, 19, 30), ('y', 41, 34, 44), ('y', 41, 7, 15)],
        'GROUND': [('x', 20, 29, 35), ('x', 31, 27, 29), ('y', 30, 36, 37.2), ('y', 26, 32, 35), ('x', 29, 22, 23), ('x', 18, 22, 23),
                   ('y', 20, 15, 16), ('y', 16.5, 32.5, 34.5)],
        'UPPER': [('y', 26, 29.4, 30.6), ('x', 31, 34, 35), ('x', 31, 29, 30), ('x', 25, 28, 29), ('y', 32, 23, 24)]},
    secret=['Wine wall in the party bar opens to the vault hall; a hidden stair goes up to the boss office', 'Second way out: hillside door behind the lab',
            'Lab sits under the garage, so supplies go straight down'],
    cam=((-12, 116, 38), (26, 33, -1), 32), front=((58, -50, 36), (25, 24, 0), 30))
C = dict(
    key='C', title='THE COMPOUND', sub='Main house, party barn and workshop: three buildings inside one wall.',
    lot=(80, 66), gate=(35, 45), pool=[(43.5, 50.5, 30, 53)], spa=(45, 49, 55, 59), pad=(4, 20, 4, 20), padz=1.0,
    court=[(29, 76, 2, 9.5), (38, 52, 9.5, 27), (52, 76, 24, 33)], paving=[(22, 28, 27, 33), (40, 53, 28, 61), (53, 74, 36, 41)],
    blocks=[('house1', 9, 22, 30, 54, 0, 7.0, ('gy', 5.6)), ('house2', 28, 40, 30, 54, 0, 7.0, ('gy', 5.2)),
            ('link', 22, 28, 33, 51, 0, 6.6, ('flat',)), ('barn', 54, 74, 41, 54, 0, 5.2, ('gx', 5.4)),
            ('shop', 52, 76, 10, 24, 0, 4.8, ('gx', 3.8)), ('gate', 46.5, 51, 1.5, 6, 0, 3.4, ('flat',))],
    terrace=[(54, 74, 37.4, 41, 3.2)], chimney=[(7.8, 9, 40, 42, 14.6), (73.8, 75, 46.5, 48.5, 12.6)], firepit=[(32, 60)],
    trees=[(6, 26), (6, 57), (16, 61), (24, 60), (40, 62), (54, 59), (66, 60), (77, 37), (77, 59), (24, 22), (4, 44)],
    cars=[(60, 28, 90), (66, 28, 90), (44, 18, 30)], umb=[(41.8, 36), (41.8, 44), (52, 33)], hoop=(23, 36, 11, 25),
    rooms={
        'GROUND': [('Great room', 'lounge', 9, 22, 41, 54), ('Kitchen + dining', 'kitchen', 9, 22, 30, 41),
                   ('Glass foyer', 'foyer', 22, 28, 33, 51), ('Cinema', 'cinema', 28, 40, 43, 54), ('Boss office', 'office', 28, 40, 36, 43),
                   ('Guest suite', 'bed', 28, 40, 30, 36), ('Party barn: bar, stage, games', 'club', 54, 68, 41, 54),
                   ('Studio', 'studio', 68, 74, 41, 48), ('WC', 'bath', 68, 74, 48, 54), ('Workshop, 7 cars', 'garage', 52, 70, 10, 24),
                   ('Gear', 'store', 70, 76, 17, 24), ('Hidden stair', 'stair', 70, 76, 10, 17)],
        'UPPER (house)': [('Master suite', 'bed', 9, 22, 41, 54), ('Master bath', 'bath', 9, 16, 30, 41), ('Dressing', 'closet', 16, 22, 30, 41),
                          ('Bridge', 'stair', 22, 28, 33, 51), ('Bedroom 2', 'bed', 28, 40, 43, 54), ('Bedroom 3', 'bed', 28, 40, 36, 43),
                          ('Bath', 'bath', 28, 40, 30, 36)],
        'BASEMENT (under workshop)': [('Drug lab', 'lab', 52, 64, 10, 24), ('Packing', 'packing', 64, 70, 10, 17),
                                      ('Stash + count', 'stash', 64, 70, 17, 24), ('Armory', 'armory', 70, 76, 17, 24),
                                      ('Stair', 'stair', 70, 76, 10, 17)]},
    doors={
        'GROUND': [('y', 41, 13, 18), ('x', 22, 35, 38), ('x', 22, 44, 48), ('x', 28, 46, 48), ('x', 28, 39, 40), ('x', 28, 33.6, 34.6),
                   ('y', 33, 24, 26), ('x', 68, 44, 45), ('y', 48, 70, 71), ('y', 41, 57, 65), ('x', 70, 19, 20), ('x', 70, 13, 14)],
        'UPPER (house)': [('x', 22, 45, 46), ('y', 41, 18, 19), ('x', 16, 35, 36), ('x', 28, 46, 47), ('x', 28, 39, 40), ('x', 28, 33.6, 34.6)],
        'BASEMENT (under workshop)': [('x', 64, 13, 14), ('x', 70, 13, 14), ('y', 17, 66, 67), ('x', 70, 20, 21)]},
    secret=['Tool wall in the workshop opens to the basement stair', 'Second way out: tunnel to the party barn',
            'Gatehouse and one drive in: easy to defend'],
    cam=((0, 130, 58), (40, 32, -1), 34), front=((14, -60, 46), (41, 28, 0), 34))
ALL = [A, B, C]


def hit(p, q): return min(p[1], q[1]) - max(p[0], q[0]) > .01 and min(p[3], q[3]) - max(p[2], q[2]) > .01


def check():
    bad = []
    for c in ALL:
        W, D = c['lot']
        for lv, rs in c['rooms'].items():
            reach = {}
            for i, r in enumerate(rs):
                for q in rs[i + 1:]:
                    if hit(r[2:], q[2:]): bad.append((c['key'], lv, r[0], q[0], 'overlap'))
            doors = c['doors'][lv]
            for r in rs:
                if r[1] in ('void', 'garage'): continue
                ok = any((ax == 'x' and at in (r[2], r[3]) and r[4] <= s0 and r[5] >= s1) or
                         (ax == 'y' and at in (r[4], r[5]) and r[2] <= s0 and r[3] >= s1) for ax, at, s0, s1 in doors)
                if not ok: bad.append((c['key'], lv, r[0], 'no door'))
            # every room must be reached on foot from a stair or an outside door
            def touch(r, dr):
                ax, at, s0, s1 = dr
                return (ax == 'x' and at in (r[2], r[3]) and r[4] <= s0 and r[5] >= s1) or (ax == 'y' and at in (r[4], r[5]) and r[2] <= s0 and r[3] >= s1)
            link = [[r for r in rs if touch(r, dr)] for dr in doors]
            seen = {r[0] for r in rs if r[1] == 'stair'} | {l[0][0] for l in link if len(l) == 1} | {r[0] for r in rs if r[1] == 'garage'}
            for _ in rs:
                for l in link:
                    if any(r[0] in seen for r in l): seen |= {r[0] for r in l}
            bad += [(c['key'], lv, r[0], 'not reachable') for r in rs if r[1] != 'void' and r[0] not in seen]
            for dr in doors:
                if not any(touch(r, dr) for r in rs): bad.append((c['key'], lv, dr, 'door on no wall'))
        for b in c['blocks']:
            if b[1] < 1 or b[2] > W - 1 or b[3] < 1 or b[4] > D - 1: bad.append((c['key'], b[0], 'outside lot'))
            for p in c['pool'] + [c['spa']]:
                if hit(p, b[1:5]): bad.append((c['key'], b[0], 'on the pool'))
            for t in c['trees']:
                if b[1] - 1 < t[0] < b[2] + 1 and b[3] - 1 < t[1] < b[4] + 1: bad.append((c['key'], b[0], 'tree', t))
    return bad


if __name__ == '__main__':
    b = check()
    print('\n'.join(map(str, b)) or 'CONCEPT_PASS')
