-- kinds: cmd (ExecuteCommand), tp (teleport), event (TriggerEvent), state (report position / login / nui focus)
RegisterNetEvent('c9test:run', function(id, d)
    local out = {ok = true}
    if d.kind == 'cmd' then ExecuteCommand(d.cmd)
    elseif d.kind == 'tp' then local ped = PlayerPedId(); SetEntityCoordsNoOffset(ped, d.x + 0.0, d.y + 0.0, d.z + 0.0, false, false, false); if d.h then SetEntityHeading(ped, d.h + 0.0) end
    elseif d.kind == 'event' then TriggerEvent(d.name, table.unpack(d.args or {}))
    elseif d.kind == 'sevent' then TriggerServerEvent(d.name, table.unpack(d.args or {}))
    end
    if d.kind == 'eval' then
        local fn, e = load(d.code, 'c9test', 't', setmetatable({}, {__index = _G}))
        if not fn then out.err = e else local r = table.pack(pcall(fn)); if r[1] then out.result = r[2] else out.err = tostring(r[2]) end end
    end
    local ped = PlayerPedId(); local c = GetEntityCoords(ped)
    out.coords = {c.x, c.y, c.z}; out.heading = GetEntityHeading(ped); out.nuiFocus = IsNuiFocused(); out.loggedIn = LocalPlayer.state.isLoggedIn
    out.health = GetEntityHealth(ped); out.inVehicle = IsPedInAnyVehicle(ped, false); out.screenFadedOut = IsScreenFadedOut()
    TriggerServerEvent('c9test:result', id, out)
end)
