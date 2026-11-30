-- drift_rig.lua (rig test only, never shipped): a car drives the drift track by itself through the game's own driving physics, gripping
-- and drifting, and everything is measured: nearest the tyre wall / kerb, drift angle, speed, contacts. Plan numbers = drift_plan.py.
-- Sent by drift_rig.py through the test harness. Pedals and wheel are pressed with SetControlNormal (a real player's inputs).
local CX, YS, YN, R, ISL = 2422.75, 3077.6, 3108.4, 10.6, 3.45
local WALL_IN = R + 1.0 - 0.45
local rad, deg, pi = math.rad, math.deg, math.pi
local function clamp(v, a, b) return v < a and a or v > b and b or v end
local function wrap(a) return (a + pi) % (2 * pi) - pi end
local function arc(t, cx, cy, r, a0, a1) local n = math.max(4, math.floor(math.abs(a1 - a0) * r / 0.4)) for k = 0, n - 1 do local a = a0 + (a1 - a0) * k / n t[#t + 1] = { cx + r * math.cos(a), cy + r * math.sin(a) } end end
local function seg(t, x0, y0, x1, y1) local n = math.floor(math.sqrt((x1 - x0) ^ 2 + (y1 - y0) ^ 2) / 0.4) for k = 0, n - 1 do t[#t + 1] = { x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n } end end
local KD = { lead = 0.3, damp = 0.26, lock = 40.0, aim = 40.0, gain = 2.4, base = 0.6, sp = 0.1, low = 4.0 }
local PATHS = {}
-- the usual drift tune (this spawned car only): rear drive, power, less grip, a wide steering lock
local TUNE = { fDriveBiasFront = 0.0, fInitialDriveForce = 1.0, fTractionCurveMax = 1.5, fTractionCurveMin = 1.35, fTractionCurveLateral = 16.0, fTractionBiasFront = 0.57,
    fLowSpeedTractionLossMult = 0.3, fSteeringLock = 48.0 }
function PATHS.circle_left(r) local t = {} arc(t, CX, YS, r, 0, 2 * pi) return t end
function PATHS.circle_right(r) local t = {} arc(t, CX, YN, r, 0, -2 * pi) return t end
function PATHS.round_both(r) local t = {} seg(t, CX + r, YS, CX + r, YN) arc(t, CX, YN, r, 0, pi) seg(t, CX - r, YN, CX - r, YS) arc(t, CX, YS, r, pi, 2 * pi) return t end
function PATHS.switch(r)                                              -- figure of eight through the open middle
    local t, t0 = {}, pi / 2 - math.acos(2 * r / (YN - YS))
    arc(t, CX, YS, r, pi - t0, 2 * pi + t0); local c, s = r * math.cos(t0), r * math.sin(t0)
    seg(t, CX + c, YS + s, CX - c, YN - s); arc(t, CX, YN, r, pi + t0, -t0); seg(t, CX + c, YN - s, CX - c, YS + s)
    return t
end
local function clearance(v, lo, hi)                                   -- the car's outline against the tyre wall and the kerbs
    local out, isl = 9.0, 9.0
    for i = 0, 6 do for j = 0, 6 do if i == 0 or i == 6 or j == 0 or j == 6 then
        local p = GetOffsetFromEntityInWorldCoords(v, lo.x + (hi.x - lo.x) * i / 6, lo.y + (hi.y - lo.y) * j / 6, 0.0)
        local cy = clamp(p.y, YS, YN)
        out = math.min(out, WALL_IN - math.sqrt((p.x - CX) ^ 2 + (p.y - cy) ^ 2))
        for _, y in ipairs { YS, YN } do isl = math.min(isl, math.sqrt((p.x - CX) ^ 2 + (p.y - y) ^ 2) - ISL) end
    end end end
    return out, isl
end
-- car, path name, radius, drift (bool), target speed m/s, laps
_G.__drift_run = function(car, pname, r, drift, vt, laps)
    _G.__drift_out = nil
    CreateThread(function()
        local h, ped = joaat(car), PlayerPedId()
        RequestModel(h) local tm = GetGameTimer() while not HasModelLoaded(h) and GetGameTimer() - tm < 15000 do Wait(50) end
        if not HasModelLoaded(h) then _G.__drift_out = json.encode({ err = 'model ' .. car }) return end
        if _G.__drift_veh and DoesEntityExist(_G.__drift_veh) then DeleteEntity(_G.__drift_veh) end
        FreezeEntityPosition(ped, false) SetEntityVisible(ped, true, false) SetEntityCollision(ped, true, true)
        local P = PATHS[pname](r) local n = #P local a, b = P[1], P[4]
        SetEntityCoords(ped, a[1], a[2], 48.3, false, false, false, false) FreezeEntityPosition(ped, true) RequestCollisionAtCoord(a[1], a[2], 48.3)
        Wait(3000) FreezeEntityPosition(ped, false)
        local ok, gz = GetGroundZFor_3dCoord(a[1], a[2], 60.0, false)
        local v = CreateVehicle(h, a[1], a[2], (ok and gz or 47.2) + 0.6, deg(math.atan(b[2] - a[2], b[1] - a[1])) - 90.0, false, false)
        _G.__drift_veh = v SetVehicleOnGroundProperly(v) SetPedIntoVehicle(ped, v, -1) SetVehicleFixed(v) SetVehicleUndriveable(v, false)
        SetVehicleEngineOn(v, true, true, false) if drift then for k, x in pairs(_G.__tune or TUNE) do SetVehicleHandlingFloat(v, 'CHandlingData', k, x) end ModifyVehicleTopSpeed(v, 1.0) end
        local lo, hi = GetModelDimensions(h) Wait(1200)
        local i, gone, t0, last, rows = 1, 0, GetGameTimer(), 0, {}
        local rate, ps = 0.0, 0.0 local mo, mi, ms, ssum, sn, over, vmax, hits, was, lost, spin = 9.0, 9.0, 0.0, 0.0, 0, 0, 0.0, 0, false, 0, 0
        local hp0 = GetVehicleBodyHealth(v)
        while gone < n * laps and GetGameTimer() - t0 < 90000 do
            Wait(0)
            local p, f, vel = GetEntityCoords(v), GetEntityForwardVector(v), GetEntityVelocity(v) local sp = math.sqrt(vel.x ^ 2 + vel.y ^ 2)
            local bi, bd = i, 1e9                                     -- nearest point ahead on the line
            for k = 0, 12 do local q = P[(i - 1 + k) % n + 1] local d = (q[1] - p.x) ^ 2 + (q[2] - p.y) ^ 2 if d < bd then bd, bi = d, k end end
            if bd < 1e9 then gone = gone + bi i = (i - 1 + bi) % n + 1 end
            local q = P[(i - 1 + math.floor((2.6 + 0.28 * sp) / 0.4)) % n + 1]
            local ah, aq = math.atan(f.y, f.x), math.atan(q[2] - p.y, q[1] - p.x)
            local want = wrap(aq - ah)                                -- + = left. Pointing the wheels at the line is also the counter-steer
            local slip = sp > 2.0 and wrap(math.atan(vel.y, vel.x) - ah) or 0.0
            local dt = math.max(GetFrameTime(), 0.005) rate = rate * 0.8 + 0.2 * clamp(wrap(slip - ps) / dt, -6.0, 6.0) ps = slip
            local K = _G.__K or KD local ss = math.abs(slip + rate * K.lead)
            local st, th, hb = clamp(-want / rad(28), -1.0, 1.0), clamp((vt - sp) * 0.45, 0.0, 1.0), 0.0
            if drift then                                             -- wheels at the line, counter-steer led by how fast the tail is moving, angle held on the throttle
                st = clamp(-(want + rate * K.damp) / rad(K.lock), -1.0, 1.0)
                if sp < K.low then th = 0.75 else th = clamp(K.base + (rad(K.aim) - ss) * K.gain + (vt - sp) * K.sp, 0.0, 1.0) end
            end
            local br = sp > vt + 1.5 and 0.5 or 0.0
            SetVehicleEngineOn(v, true, true, false)
            SetControlNormal(0, 59, st) SetControlNormal(0, 71, br > 0 and 0.0 or th) SetControlNormal(0, 72, br) SetControlNormal(0, 76, hb)
            local now = GetGameTimer() - t0
            if now > 2500 then
                local o, s = clearance(v, lo, hi) mo, mi = math.min(mo, o), math.min(mi, s)
                local sd = math.abs(deg(slip)) if sd < 90 then ms = math.max(ms, sd) end ssum, sn = ssum + sd, sn + 1
                if sd > 15 then over = over + 1 end if sd > 100 then spin = spin + 1 end
                vmax = math.max(vmax, sp)
                local c = (o < 0.15 or s < 0.15) and HasEntityCollidedWithAnything(v) if c and not was then hits = hits + 1 end was = c
                if math.sqrt(bd) > 4.5 then lost = lost + 1 end
            end
            if now - last > 200 then last = now rows[#rows + 1] = string.format('%.2f,%.2f,%.0f', p.x, p.y, deg(ah)) end
        end
        _G.__drift_out = json.encode({ car = car, path = pname, r = r, drift = drift, laps = math.floor(gone / n * 10) / 10, secs = (GetGameTimer() - t0) / 1000, wall = mo, kerb = mi, maxslip = ms,
            meanslip = ssum / math.max(1, sn), drifting = over / math.max(1, sn), vmax = vmax, hits = hits, lost = lost / math.max(1, sn), spin = spin / math.max(1, sn),
            hp = GetVehicleBodyHealth(v) - hp0, size = { hi.x - lo.x, hi.y - lo.y }, rows = table.concat(rows, ';') })
        ClearPedTasksImmediately(ped) DeleteEntity(v) _G.__drift_veh = nil
    end)
    return 'started'
end
-- is the tyre wall solid, and do the cones' kerbs stop a car: straight at the wall from the middle of the track at 12 m/s
_G.__drift_ram = function(car, x, y, head)
    _G.__drift_out = nil
    CreateThread(function()
        local h, ped = joaat(car), PlayerPedId() RequestModel(h) while not HasModelLoaded(h) do Wait(50) end
        SetEntityCoords(ped, x, y, 48.3, false, false, false, false) FreezeEntityPosition(ped, true) Wait(2500) FreezeEntityPosition(ped, false)
        local ok, gz = GetGroundZFor_3dCoord(x, y, 60.0, false)
        local v = CreateVehicle(h, x, y, (ok and gz or 47.2) + 0.6, head, false, false) SetVehicleOnGroundProperly(v) SetPedIntoVehicle(ped, v, -1)
        local lo, hi = GetModelDimensions(h) SetVehicleEngineOn(v, true, true, false) Wait(1000) SetVehicleForwardSpeed(v, 12.0)
        local t0, mo, mi, hit = GetGameTimer(), 9.0, 9.0, false
        while GetGameTimer() - t0 < 3500 do Wait(0) local o, s = clearance(v, lo, hi) mo, mi = math.min(mo, o), math.min(mi, s) hit = hit or HasEntityCollidedWithAnything(v)
            SetVehicleEngineOn(v, true, true, false) SetControlNormal(0, 71, 1.0) end
        local p = GetEntityCoords(v)
        _G.__drift_out = json.encode({ ram = car, into_wall = mo, into_island = mi, hit = hit, x = p.x, y = p.y, z = p.z }) ClearPedTasksImmediately(ped) DeleteEntity(v)
    end)
    return 'started'
end
-- the video's cameras on the driven car: 'sky' (the whole track from its east side), 'chase' (behind it), 'crane' (above the way in). secs: each one's turn
_G.__drift_cam = function(list, secs)
    _G.__camrun = (_G.__camrun or 0) + 1 local me = _G.__camrun
    CreateThread(function()
        local cam = CreateCamWithParams('DEFAULT_SCRIPTED_CAMERA', CX + 34.0, (YS + YN) / 2, 78.0, 0.0, 0.0, 0.0, 55.0, false, 0)
        SetCamActive(cam, true) RenderScriptCams(true, false, 0, true, true) DisplayRadar(false)
        local t0, look, pos = nil, nil, nil
        while _G.__camrun == me do
            Wait(0) HideHudAndRadarThisFrame()
            local v = _G.__drift_veh local ok = v and DoesEntityExist(v)
            if ok and not t0 then t0 = GetGameTimer() end
            local m = list[(t0 and math.floor((GetGameTimer() - t0) / 1000 / secs) or 0) % #list + 1]
            local c = ok and GetEntityCoords(v) or vector3(CX, (YS + YN) / 2, 47.2) if not ok then m = 'sky' t0 = nil end
            if m == 'sky' then
                pos = vector3(CX + 30.0, (YS + YN) / 2, 47.15 + 32.0) look = vector3(CX, (YS + YN) / 2, 47.2) SetCamFov(cam, 62.0)
            else
                local want
                if m == 'chase' and ok then
                    local u = GetEntityVelocity(v) local n = math.sqrt(u.x ^ 2 + u.y ^ 2) local d = n > 1.0 and vector3(u.x / n, u.y / n, 0.0) or GetEntityForwardVector(v)
                    want = c - d * 7.5 + vector3(0.0, 0.0, 3.0) SetCamFov(cam, 58.0)
                else want = vector3(CX - 17.0, (YS + YN) / 2, 47.15 + 8.5) SetCamFov(cam, 48.0) end
                local k = math.min(1.0, GetFrameTime() * 4.0)
                if not pos or #(pos - want) > 14.0 or m ~= 'chase' then pos = want else pos = pos + (want - pos) * k end
                look = (look and #(look - c) < 12.0) and look + (c - look) * math.min(1.0, GetFrameTime() * 8.0) or c
            end
            SetCamCoord(cam, pos.x, pos.y, pos.z) PointCamAtCoord(cam, look.x, look.y, look.z + 0.3)
        end
        RenderScriptCams(false, false, 0, true, true) DestroyCam(cam, false) DisplayRadar(true)
    end)
    return 'cam'
end
return 'DRIFT_RIG_LOADED'
