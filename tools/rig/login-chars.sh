#!/bin/bash
# Logs the two existing test characters in (client 1 = Test One, client 2 = Test Two) and clocks the Owner on duty.
cd /c/C9Test
# client ids grow on every reconnect (1/2, then 3/4 ...): take the two lowest connected ids, in join order
read P1 P2 <<< "$(./t.sh players | grep -o '"id":[0-9]*' | cut -d: -f2 | sort -n | head -2 | xargs)"
i=0
for cid in GO559V13 H368A0LL; do i=$((i+1)); p=$P1; [ $i = 2 ] && p=$P2; ./t.sh cl $p "if LocalPlayer.state.isLoggedIn then return 'already' end lib.callback.await('qbx_core:server:loadCharacter', false, '$cid') pcall(lib.hideContext) pcall(lib.closeInputDialog) TriggerEvent('qbx_core:client:spawnNoApartments') return 'loaded'" 30 | grep -o '"result":"[a-z]*"'; done
sleep 8; ./t.sh srv "SetPlayerRoutingBucket('$P1', 0) SetPlayerRoutingBucket('$P2', 0) local o = {} for _, p in ipairs({$P1, $P2}) do local pl = exports.qbx_core:GetPlayer(p) o[#o+1] = { p, pl and pl.PlayerData.charinfo.lastname, pl and pl.PlayerData.job.name, exports.c9_arrival:IsHeld(p) } end return o"
node nui.mjs 13172 C9_Admin "return await CA.rpc('duty.set',{on:true})" | cut -c1-120
./t.sh con "stop rcore_clothing" >/dev/null   # its character creator stays open over the game for characters with no saved outfit
