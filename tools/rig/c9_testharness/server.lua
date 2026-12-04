-- Local test harness. Only answers requests from this PC.
local B='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
local BI = {}; for i = 1, #B do BI[B:byte(i)] = i - 1 end
function b64dec(s)
    local out, n, acc, bits = {}, 0, 0, 0
    for i = 1, #s do
        local v = BI[s:byte(i)]
        if v then acc = (acc << 6) | v; bits = bits + 6
            if bits >= 8 then bits = bits - 8; n = n + 1; out[n] = string.char((acc >> bits) & 0xFF) end
        end
    end
    return table.concat(out)
end
local results = {}
local function json_ok(res, t) res.writeHead(200, {['Content-Type']='application/json'}); res.send(json.encode(t)) end
RegisterNetEvent('c9test:result', function(id, data) results[id] = {from = source, data = data} end)
SetHttpHandler(function(req, res)
    if req.address and not (req.address:find('^127%.0%.0%.1') or req.address:find('^%[::1%]')) then res.writeHead(403); res.send('local only'); return end
    local path = req.path
    if path == '/players' then
        local out = {}
        for _, p in ipairs(GetPlayers()) do
            local ped = GetPlayerPed(p); local c = GetEntityCoords(ped)
            local st = Player(p).state
            out[#out+1] = {id = tonumber(p), name = GetPlayerName(p), coords = {c.x, c.y, c.z}, loggedIn = st.isLoggedIn, license = (GetPlayerIdentifierByType(p, 'license2') or GetPlayerIdentifierByType(p, 'license')) and true or false}
        end
        return json_ok(res, out)
    end
    req.setDataHandler(function(body)
        local ok, d = pcall(json.decode, body ~= '' and body or '{}'); d = ok and d or {}
        if path == '/eval' then   -- run a Lua snippet on the server (local test only); returns its result or error
            local fn, e = load(d.code, 'c9test', 't', setmetatable({}, {__index = _G}))
            if not fn then return json_ok(res, {err = e}) end
            local r = table.pack(pcall(fn))
            if not r[1] then return json_ok(res, {err = tostring(r[2])}) end
            local okj, js = pcall(json.encode, {result = r[2], n = r.n - 1})
            return json_ok(res, okj and json.decode(js) or {result = tostring(r[2])})
        end
        if path == '/srv' then ExecuteCommand(d.cmd); return json_ok(res, {ok = true}) end
        if path == '/cl' then local id = tostring(math.random(1e9)); TriggerClientEvent('c9test:run', d.player, id, d); return json_ok(res, {id = id}) end
        if path == '/result' then return json_ok(res, results[d.id] or {pending = true}) end
        if path == '/shot' then
            local name = (d.name or ('shot_' .. os.time())) .. '.jpg'
            -- screenshot-basic may not write into another resource's folder: take the image as data and save it ourselves
            exports['screenshot-basic']:requestClientScreenshot(d.player, {encoding = 'jpg', quality = 0.8}, function(err, data)
                if err or not data then results['shot:' .. name] = {err = tostring(err)}; return end
                local b64 = data:gsub('^data:image/%w+;base64,', '')
                local bin = b64dec(b64)
                SaveResourceFile(GetCurrentResourceName(), 'shots/' .. name, bin, #bin)
                results['shot:' .. name] = {ok = true, bytes = #bin}
            end)
            return json_ok(res, {name = name})
        end
        res.writeHead(404); res.send('?')
    end)
end)
