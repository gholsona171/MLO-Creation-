#!/bin/bash
# bbcam.sh <name> cx cy cz lx ly lz [fov] - scripted camera still on the rig (player 3) into shots/bb_fix
cd /c/C9Test; mkdir -p shots/bb_fix; n=$1; shift; set -- $n $(printf "%.2f " "$@"); fov=${8:-60.0}
bash t.sh cl ${PID:-4} "local p=PlayerPedId() FreezeEntityPosition(p,true) SetEntityVisible(p,false) SetEntityCoords(p,$2,$3,$4+30.0,false,false,false,false) if _G.__tccam then DestroyCam(_G.__tccam,false) end local c=CreateCamWithParams('DEFAULT_SCRIPTED_CAMERA',$2,$3,$4,0.0,0.0,0.0,$fov+0.0,false,0) PointCamAtCoord(c,$5,$6,$7) SetCamActive(c,true) RenderScriptCams(true,false,0,true,true) _G.__tccam=c SetFocusPosAndVel($2,$3,$4,0.0,0.0,0.0) NetworkOverrideClockTime(${HR:-13},0,0) TriggerEvent('chat:clear') DisplayHud(false) DisplayRadar(false) return 'ok'" 15 | tail -c 300
sleep ${WAIT:-6}; bash gshot.sh shots/bb_fix/$1.png
