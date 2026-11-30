#!/bin/bash
# rig_probe.sh: called by rig_test.sh on its turn (ID, OUT): the walk test of rig_walk.lua
cd /c/C9Test; T=/c/Users/anton/Documents/Codex/gable_estate/tools
while read -r l; do bash t.sh cl $ID "$l" 20 </dev/null | cut -c1-100; done < $T/rig_walk.lua
for i in $(seq 1 70); do sleep 6; bash t.sh cl $ID "return tostring(_G.__walkdone)" 10 | grep -q '"result":"true"' && break; done
bash t.sh cl $ID "return table.concat(_G.__walk,'\n')" 15 | sed 's/\n/\n/g'; bash gshot.sh "$OUT/walk_end.png" >/dev/null
