"""Writes rig_walk.lua: the walk test. Each route starts by placing the ped, then every leg is walked straight (TaskGoStraightToCoord, doors are
pushed open); a leg fails if the ped ends more than 0.9 m off or more than 0.6 m above / below the target floor."""
import math
import plan_house as H, plan_works as W, plan_barn as B, plan_gate as G


def w(P, u, v, z):
    (cx, cy), h = P.PC['c'], math.radians(P.PC['h']); return cx + u * math.cos(h) - v * math.sin(h), cy + u * math.sin(h) + v * math.cos(h), z


F0, F1, Wf, Wb, Bf = H.F0, H.F1, W.F0, W.B0, B.F0
h = lambda *q: [w(H, u, v, z) for u, v, z in q]; s = lambda *q: [w(W, u, v, z) for u, v, z in q]; b = lambda *q: [w(B, u, v, z) for u, v, z in q]
R = {'front_kitchen': h((.5, -10.6, F0), (.5, -7.4, F0), (-.6, -5.5, F0), (-4, -5.5, F0)),
     'foyer_office': h((2.6, -2.5, F0), (5.2, -2.5, F0)), 'foyer_guest': h((2.6, -7.9, F0), (5.2, -7.9, F0)), 'foyer_cinema': h((2.4, 4.8, F0), (5, 4.8, F0)),
     'foyer_garden': h((2.3, 7.6, F0), (2.3, 11, F0)), 'great_pool': h((-13.8, 10.2, F0), (-17.4, 10.2, F0)),
     'stair_up': h((-1.6, -2.9, F0), (-1.6, 3.4, F1), (.6, 4.2, F1), (2.5, 4, F1), (2.5, -2.4, F1), (5.2, -2.5, F1)),
     'master': h((.2, 3.8, F1), (-4.2, 3.8, F1)), 'dressing': h((-6, .2, F1), (-6, -2, F1)), 'bed2': h((2.6, 4.7, F1), (5, 4.7, F1)), 'bath': h((2.6, -7.9, F1), (5, -7.9, F1)),
     'workshop_in': s((-.5, 9.6, Wf), (-.5, 4.5, Wf)), 'gear': s((4.8, 2.5, Wf), (7.2, 2.5, Wf)),
     'tool_stair': s((4.6, -3.8, Wf), (7.2, -3.8, Wf), (8.8, -6.3, Wf), (10.9, -6.35, Wf), (10.9, -.5, Wb), (8, -.6, Wb), (7, -3.5, Wb), (4.9, -3.5, Wb)),
     'packing_lab': s((1.2, -3.5, Wb), (-1.4, -3.5, Wb)), 'packing_stash': s((2.5, -1.2, Wb), (2.5, 1.2, Wb)), 'stash_armory': s((4.9, 3.5, Wb), (7.1, 3.5, Wb)),
     'tunnel': s((-10.8, 4.8, Wb), (-20, 4.8, Wb), (-31, 4.8, Wb)) + b((-9, 5, B.B0), (-8.95, 3.7, B.B0), (-8.95, -1.9, Bf), (-8.95, -2.8, Bf), (-7.2, -2.8, Bf), (-5, -2.5, Bf), (-2.6, -2.5, Bf)),
     'wc': b((-2.9, 2.7, Bf), (-5.2, 2.7, Bf)), 'barn_terrace': b((-.7, -5.6, Bf), (-.7, -8, Bf)),
     'terrace_pool': [(-1900.5, 2068, 139.3), (-1893.0, 2078, 138.4)], 'gate': [(-1896.5, 2012, 140.4), (-1895.5, 2030, 139.8)]}
out = ["_G.__walk={} _G.__Q={} _G.__walkdone=false return 'a'"]
for n, q in R.items(): out.append("_G.__Q[#_G.__Q+1]={'%s',{%s}} return 'a'" % (n, ','.join('{%.2f,%.2f,%.2f}' % c for c in q)))
out.append("""CreateThread(function() local p=PlayerPedId() RenderScriptCams(false,false,0,true,true) ClearFocus() SetEntityVisible(p,true) SetEntityInvincible(p,true)
for _,R in ipairs(_G.__Q) do local q,r=R[2],R[1]..':' SetEntityCoordsNoOffset(p,q[1][1],q[1][2],q[1][3]+1.05,false,false,false) FreezeEntityPosition(p,true) local e0=GetGameTimer()+15000 repeat RequestCollisionAtCoord(q[1][1],q[1][2],q[1][3]) Wait(100) until (HasCollisionLoadedAroundEntity(p) and GetGameTimer()>e0-12500) or GetGameTimer()>e0 FreezeEntityPosition(p,false) Wait(600)
for i=2,#q do local t=q[i] TaskGoStraightToCoord(p,t[1],t[2],t[3],1.0,-1,0.0,0.2) local e=GetGameTimer()+3000+math.floor(1400*#(GetEntityCoords(p)-vector3(t[1],t[2],t[3]+1.0)))
repeat Wait(100) local c=GetEntityCoords(p) until #(vector2(c.x,c.y)-vector2(t[1],t[2]))<0.5 or GetGameTimer()>e
local c=GetEntityCoords(p) local d=#(vector2(c.x,c.y)-vector2(t[1],t[2])) local z=c.z-1.0-t[3] r=r..string.format(' %d %s d%.1f z%.2f',i,(d<0.9 and math.abs(z)<0.6) and 'ok' or 'FAIL',d,z) end
ClearPedTasks(p) _G.__walk[#_G.__walk+1]=r end _G.__walkdone=true end) return 'started'""".replace('\n', ' '))
open(__file__.replace('.py', '.lua'), 'w', newline='\n').write('\n'.join(out) + '\n'); print('WALK', len(R), max(map(len, out)))
