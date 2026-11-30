"""Writes C:/C9Test/bb_life.sh: the rig test of Block Party (run by the rig queue). Deploy + login (as bb_doors2.sh), then
  every room shot at 22:00 from the drawings' own cameras (concepts_life/stage2.py), the hall by day too,
  close looks, the road corner by day, the lot at night,
  walks: up onto the stage, over the dance floor, through every doorway of the club, and into a booth / table / desk / planter (must stop).
Run: py -3 life_rig.py"""
import math, re
from pathlib import Path
import json, life as L, club_plan as P
T = Path(__file__).resolve().parent; S = json.load(open(T.parent / 'site.json')); H = math.radians(S['heading']); FF = P.FF
W = lambda x, y, z: (S['x'] + x * math.cos(H) - y * math.sin(H), S['y'] + x * math.sin(H) + y * math.cos(H), S['z'] + z)
src = (T.parent / 'concepts_life' / 'stage2.py').read_text(encoding='utf-8'); V = eval(src[src.index('V = {') + 4:src.index('\nfor n in WANT')], {'FF': FF})
base = Path(r'C:\C9Test\bb_doors2.sh').read_text(); head = base[:base.index('s d_backdoor1_in')]; tail = base[base.index('bash t.sh cl $ID "RenderScriptCams(false'):base.index('\nw(){')]; walk = base[base.index('w(){'):base.index('w d_slider1_out')]
rc = r'robocopy "C:\Users\anton\Documents\Codex\blockboyz_truckclub\resource\blockboyz_truckclub"'; assert head.count(rc) == 1
head = head.replace(rc, r'robocopy "C:\C9Test\bb_snap_edge\res"').replace('#!/bin/bash\n', '#!/bin/bash\nfor i in $(seq 1 60); do [ -f /c/C9Test/bb_snap_edge/DONE ] && break; sleep 5; done; [ -f /c/C9Test/bb_snap_edge/DONE ] || { echo NO_SNAPSHOT; exit 1; }\n', 1)   # (the build's own copy: bb_build_edge.sh)
o = [head.replace('hour = 13', 'hour = 22'), 'export HR=22 WAIT=7']
num = lambda q: ' '.join(f'{v:.2f}' for v in q)
first = True
for n, (p, t, le) in V.items():
    fov = 2 * math.degrees(math.atan(10.125 / le)); line = f's p_{n} {num(W(*p))} {num(W(*t))} {min(fov, 62):.0f}'
    if first: o += [line, 'sleep 25']; first = False
    o.append(line)
o += ['export HR=13', f"s p_hall_day {num(W(*V['hall'][0]))} {num(W(*V['hall'][1]))} 60", f"s p_party_day {num(W(*V['party'][0]))} {num(W(*V['party'][1]))} 60", 'export HR=22', 'echo SHOTS_DONE']
# (the game has no object handle for most fixed props - GetClosestObjectOfType missed booths, desks and tables that are in the pictures, 2026-11-30: furniture is judged by eye)
for n, p, t in (('toilet', (6.0, 22.9, 1.6), (8.0, 23.0, .6)), ('mens_sinks', (6.0, 20.6, 1.6), (6.3, 18.2, 1.1)), ('womens_stall', (11.2, 22.9, 1.6), (9.0, 22.9, .6)), ('mezz2', (21.6, 13.5, FF + 1.7), (18.0, 8.6, FF + .6)), ('stage_close', (57.0, 18.8, 1.8), (57.4, 23.0, 1.4)), ('lobby_desk', (8.4, 14.6, 1.7), (5.0, 12.4, .8)), ('bar_back', (23.0, 25.0, 1.7), (17.5, 20.0, 1.7)), ('under_mezz', (21.0, 16.0, 1.5), (18.5, 9.0, 3.2)), ('podium', (30.4, 11.0, 1.7), (28.6, 9.0, 1.0)), ('glassfront', (34.0, -22.0, 2.5), (34.0, 4.0, 3.0))):
    o.append(f's p_{n} {num(W(*p))} {num(W(*t))} 60')
for n, q in (('n_sign', '914 458 122.5 894 478.5 124.5'), ('n_from_drive', '892 515 123.5 640 640 134'), ('n_from_club', '690 545 130 840 650 130'), ('n_lot_w', '800 560 126 600 600 140')): o.append(f's p_{n} {q} 55')
o.append('export HR=13')
for n, q in (('c_top', '905 528 150 905.5 528.5 118'), ('c_south', '906 519 123.5 901.8 522.6 121.1'), ('c_south2', '899 518 122.6 903.5 522.5 121.1'), ('c_low', '911 512 123.0 902 523 121.1'), ('c_north', '909 531 123.5 904.5 535.8 121.2'), ('c_edge', '903 500 123.0 906 516 121.0'), ('c_drive', '908 490 123 903 520 121')): o.append(f's p_{n} {q} 55')
import grade as GR, site_plan as SP                                # the outline where the ground's edge was cut finer (grade.edge_lattice): seen from inside the site, 7 m off
for n, (x, y) in {'e_1': (874.5, 412.5), 'e_2': (576.0, 644.2), 'e_3': (944.0, 541.7), 'e_4': (745.0, 660.7), 'e_5': (917.3, 536.6), 'e_6': (743.0, 662.7)}.items():
    cx, cy = SP.SITE_C if hasattr(SP, 'SITE_C') else (760.0, 560.0); d = math.hypot(cx - x, cy - y); ux, uy = (cx - x) / d, (cy - y) / d
    o.append(f"s p_{n} {x + 7 * ux:.2f} {y + 7 * uy:.2f} {max(GR.grade_z(x + k * ux, y + k * uy) for k in (3, 5, 7, 8)) + 2.2:.2f} {x:.2f} {y:.2f} {GR.grade_z(x, y):.2f} 60")
o.append(f"s p_e_toe 893.0 541.0 {GR.grade_z(893, 541) + 1.8:.2f} 893.0 565.0 {GR.grade_z(893, 565):.2f} 60")
o.append('export HR=22')
o += [tail, walk]
F0, F1 = L.FIN, FF + L.FIN
def w(n, a, b): o.append(f"w {n} {num(W(*a))} {num(W(*b))}")
w('stage_up', (54.8, 18.9, F0 + 1), (54.8, 21.6, F0 + 1.6)); w('dancefloor', (52.0, 13.5, F0 + 1), (60.4, 13.5, F0 + 1)); w('aisle', (49.0, 13.0, F0 + 1), (41.0, 13.0, F0 + 1))
w('zone_door', (19.5, 13.2, F0 + 1), (15.2, 13.2, F0 + 1)); w('pool_door', (5.2, 9.4, F0 + 1), (5.2, 6.6, F0 + 1)); w('mens', (3.5, 16.8, F0 + 1), (3.5, 19.6, F0 + 1)); w('womens', (12.5, 16.8, F0 + 1), (12.5, 19.6, F0 + 1))
w('meeting', (4.5, 9.2, F1 + 1), (4.5, 6.6, F1 + 1)); w('studio', (3.5, 16.8, F1 + 1), (3.5, 19.6, F1 + 1)); w('president', (12.5, 16.8, F1 + 1), (12.5, 19.4, F1 + 1)); w('landing_mezz', (15.6, 12.75, F1 + 1), (19.5, 12.75, F1 + 1))
w('STOP_booth', (53.4, 8.6, F0 + 1), (53.4, 5.6, F0 + 1)); w('STOP_boardtable', (9.6, 5.6, F1 + 1), (9.6, 2.6, F1 + 1)); w('STOP_desk', (12.8, 20.9, F1 + 1), (12.8, 23.8, F1 + 1)); w('STOP_planter', (15.9, 15.6, F0 + 1), (15.9, 17.3, F0 + 1)); w('STOP_photo_rope', (18.9, 5.6, F0 + 1), (18.9, 8.6, F0 + 1)); w('STOP_podium', (28.6, 12.2, F0 + 1), (28.6, 9.0, F0 + 1))
# a walk straight at something thin, followed on the way: how far off the line the ped went (a ped steers round a 1.4 m rope, 2026-11-30) and how far along
o.append(r'''r(){ bash rig_lock.sh mine blockboyz >/dev/null || { echo LOST_LOCK; exit 1; }
bash t.sh cl $ID "local p=PlayerPedId() ClearPedTasksImmediately(p) FreezeEntityPosition(p,false) SetEntityCoords(p,$2,$3,$4-0.95,false,false,false,false) Wait(1500) local a,b=vector2($2,$3),vector2($5,$6) local n=#(b-a) local u=(b-a)/n TaskGoStraightToCoord(p,$5,$6,$7,1.0,30000,0.0,0.1) local side,far=0.0,0.0 local t=GetGameTimer() while GetGameTimer()-t<8000 do Wait(0) local c=GetEntityCoords(p) local d=vector2(c.x,c.y)-a local k=d.x*u.x+d.y*u.y local q=math.abs(d.x*u.y-d.y*u.x) if k<n-0.3 and q>side then side=q end if k>far then far=k end end return string.format('along %.2f of %.2f m, off the line %.2f m',far,n,side)" 25 | grep -o '"result":"[^"]*"' | tr '\n' ' '; echo "ROPE $1"; }''')
for n_, x in (('rope_end', 18.4), ('rope_mid', 18.9), ('rope_end2', 19.4)): o.append(f"r {n_} {num(W(x, 5.6, F0 + 1))} {num(W(x, 8.6, F0 + 1))}")
# the roll-ups, each driven through twice by a pickup held at walking pace: `auto` (nothing set: does the game open it?) and `open` (opened through the
# door system, as a lock script does); the door's own rise is read from a fresh handle on the way
o.append(r'''v(){ bash rig_lock.sh mine blockboyz >/dev/null || { echo LOST_LOCK; exit 1; }
bash t.sh cl $ID "local p=PlayerPedId() ClearPedTasksImmediately(p) FreezeEntityPosition(p,false) SetEntityVisible(p,true) RequestCollisionAtCoord($2,$3,$4) SetEntityCoords(p,$2,$3,$4,false,false,false,false) local m=joaat('sadler') RequestModel(m) while not HasModelLoaded(m) do Wait(0) end Wait(2500) ClearAreaOfVehicles($2,$3,$4,12.0,false,false,false,false,false) local c=CreateVehicle(m,$2,$3,$4+0.3,GetHeadingFromVector_2d($5-($2),$6-($3)),false,false) SetEntityAsMissionEntity(c,true,true) SetVehicleOnGroundProperly(c) SetPedIntoVehicle(p,c,-1) _G.__bbv=c Wait(1500) local h=joaat('bbt_$1') if '${11}'=='open' then AddDoorToSystem(h,joaat('$7'),$8,$9,${10},false,false,false) DoorSystemSetDoorState(h,0,false,true) DoorSystemSetOpenRatio(h,1.0,false,true) Wait(3000) end local rise,seen=0.0,false local t=GetGameTimer() local e=GetEntityCoords(c) local hit=0 while GetGameTimer()-t<16000 do Wait(0) e=GetEntityCoords(c) local L=#(vector2(e.x,e.y)-vector2($5,$6)) if L<0.5 then break end SetVehicleForwardSpeed(c,math.min(3.0,L+0.5)) local o=GetClosestObjectOfType($8,$9,${10},5.0,joaat('$7'),false,false,false) if o~=0 then seen=true local z=GetEntityCoords(o).z-(${10}) if math.abs(z)>math.abs(rise) then rise=z end end end local L=#(vector2(e.x,e.y)-vector2($5,$6)) local past=#(vector2($2,$3)-vector2(e.x,e.y))-#(vector2($2,$3)-vector2($8,$9)) if '${11}'=='open' then DoorSystemSetOpenRatio(h,0.0,false,true) RemoveDoorFromSystem(h) end local bh=GetVehicleBodyHealth(c) ClearPedTasksImmediately(p) SetEntityCoords(p,$2,$3,$4,false,false,false,false) DeleteEntity(c) return string.format('left %.2f m, centre %.2f m past the door, door %s moved %.2f m, body %.0f, car gone %s',L,past,seen and 'seen' or 'NOT SEEN',rise,bh,tostring(not DoesEntityExist(c)))" 40 | grep -o '"result":"[^"]*"' | tr '\n' ' '; echo "DRIVE $1 ${11}"; }''')
DR = json.load(open(T.parent / 'resource' / 'blockboyz_truckclub' / 'mlo-data' / 'doors.json')); n_ = {}
for d in DR:
    if d['model'] not in ('bb_bay', 'bb_glassbay'): continue
    dx, dy = d['pos'][0] - S['x'], d['pos'][1] - S['y']; lx, ly = dx * math.cos(H) + dy * math.sin(H), -dx * math.sin(H) + dy * math.cos(H)
    n_[d['model']] = n_.get(d['model'], 0) + 1; sg = 1 if ly > 0 else -1                           # (outside is +y at the bays, -y at the glass)
    a, b = W(lx, ly + sg * 9.0, .4), W(lx, ly - sg * 4.6, .4)
    for mode in ('auto', 'open'): o.append(f"v {d['model']}{n_[d['model']]} {num(a)} {b[0]:.2f} {b[1]:.2f} {d['model']} {num(d['pos'])} {mode}")
o += ['echo WALKS_DONE', tail, 'grep -aiE "bb_|life" /c/C9Test/logs/server.log | tail -3 | cut -c1-200']
Path(r'C:\C9Test\bb_life.sh').write_text('\n'.join(o) + '\n', newline='\n'); print('LIFE_RIG_PASS', len(V))
