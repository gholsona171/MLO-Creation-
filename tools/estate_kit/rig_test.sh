#!/bin/bash
# rig_test.sh: one turn on the test rig: deploy the resource, restart, log in (real clicks), take the shots, clean up.
# Run through the queue:  bash /c/C9Test/rig_lock.sh run vineyard "<what>" -- bash tools/rig_test.sh [views file]
cd "$(dirname "$0")"; ROOT=$(cd .. && pwd); OUT=$ROOT/shots/${TAG:-r1}; mkdir -p "$OUT"; VIEWS=${1:-$ROOT/tools/rig_views.txt}
powershell -NoProfile -Command 'Get-Process FiveM* -EA SilentlyContinue | Stop-Process -Force; robocopy "C:\Users\anton\Documents\Codex\gable_estate\resource\vineyard_compound" "C:\C9Test\live\resources\[localtest]\vineyard_compound" /MIR /NFL /NDL /NJH /NJS /NP | Out-Null; "robocopy $LASTEXITCODE"; & C:\C9Test\Stop-C9Test.ps1 *>$null; & C:\C9Test\Start-C9Test.ps1 2>&1 | Select-Object -Last 1'
sleep 15; for i in $(seq 1 60); do grep -aq "c9_stores\] ready" /c/C9Test/logs/server.log && { echo READY; break; }; sleep 4; done
cd /c/C9Test; bash t.sh srv 'ExecuteCommand("ensure rcore_clothing") ExecuteCommand("ensure c9_multichar") ExecuteCommand("ensure vineyard_compound") return GetResourceState("vineyard_compound")'
grep -a -i "vineyard\|vc_" /c/C9Test/logs/server.log | tail -8
powershell -NoProfile -File "C:/Users/anton/Documents/Codex/2026-10-10/our-goal-is-to-build-machine/outputs/MLO-Workshop/server/Connect-Localhost.ps1" | tail -1
for i in $(seq 1 50); do bash t.sh players | grep -q '"id"' && break; sleep 5; done; sleep 60                            # joined; then Play until the character is really in
for i in 1 2 3 4 5; do bash t.sh players | grep -q '"loggedIn":true' && break; powershell -NoProfile -File C:/C9Test/clickwin.ps1 -Proc FiveM_b3258_GTAProcess -X 231 -Y 1030; sleep 25; done; sleep 15
ID=$(bash t.sh srv 'return table.concat(GetPlayers(),",")' | grep -o '"result":"[0-9]*' | grep -o '[0-9]*$'); echo "PLAYER $ID"; [ -n "$ID" ] || { bash gshot.sh "$OUT/_login.png"; exit 1; }
bash t.sh srv 'GlobalState.currentTime = {hour = 13, minute = 0} GlobalState.freezeTime = true return "ok"' >/dev/null
P=$ID bash /c/Users/anton/Documents/Codex/blockboyz_truckclub/tools/bbheal.sh | tail -1 | cut -c1-80
cam() { # name cx cy cz lx ly lz fov hour inside(1 = the ped stands at the camera, so the room loads)
  local dz=30.0; [ "${10}" = 1 ] && dz=-1.0
  bash t.sh cl $ID "local p=PlayerPedId() FreezeEntityPosition(p,true) SetEntityVisible(p,false) SetEntityCoordsNoOffset(p,$2,$3,$4+$dz,false,false,false) if _G.__tccam then DestroyCam(_G.__tccam,false) end local c=CreateCamWithParams('DEFAULT_SCRIPTED_CAMERA',$2,$3,$4,0.0,0.0,0.0,${8:-60}+0.0,false,0) PointCamAtCoord(c,$5,$6,$7) SetCamActive(c,true) RenderScriptCams(true,false,0,true,true) _G.__tccam=c SetFocusPosAndVel($2,$3,$4,0.0,0.0,0.0) NetworkOverrideClockTime(${9:-13},0,0) TriggerEvent('chat:clear') DisplayHud(false) DisplayRadar(false) return 'ok'" 15 | grep -o '"result":"[^"]*"' | tr '\n' ' '
  sleep ${WAIT:-7}; bash gshot.sh "$OUT/$1.png" >/dev/null; echo "$1 int=$(bash t.sh cl $ID "return GetInteriorFromEntity(PlayerPedId())..' room '..GetRoomKeyFromEntity(PlayerPedId())" 10 | grep -o '"result":"[^"]*"')"; }
first=1
while read -r l; do [ -z "$l" ] || [ "${l:0:1}" = "#" ] && continue
  set -- $l; [ $first = 1 ] && { WAIT=25 cam "$@" >/dev/null </dev/null; first=0; }; cam "$@" </dev/null; done < "$VIEWS"
[ -x "$ROOT/tools/rig_probe.sh" ] && ID=$ID OUT=$OUT bash "$ROOT/tools/rig_probe.sh"
bash t.sh cl $ID "RenderScriptCams(false,false,0,true,true) if _G.__tccam then DestroyCam(_G.__tccam,false) _G.__tccam=nil end local p=PlayerPedId() FreezeEntityPosition(p,false) SetEntityVisible(p,true) DisplayHud(true) DisplayRadar(true) ClearFocus() return 'ok'" 15 | grep -o '"result":"[^"]*"'; bash t.sh srv 'GlobalState.freezeTime = false return "ok"' >/dev/null; echo RIG_TEST_DONE
