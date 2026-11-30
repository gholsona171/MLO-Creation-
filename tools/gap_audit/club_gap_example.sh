#!/bin/bash
# The light-gap audit of every room (club_gap.py), four at once; CLUB_GAP_PASS only when all four passed.
# Usage: bash club_gap.sh              the gate
#        bash club_gap.sh --prove      the planted faults (each must be caught): CLUB_GAP_PROVEN
cd "$(dirname "$0")"; L=../site/gap; mkdir -p $L
B="/c/Users/anton/Documents/Codex/2026-10-10/our-goal-is-to-build-machine/outputs/MLO-Workshop/tools/blender-4.5.14-windows-x64/blender.exe"
if [ "$1" = --prove ]; then
  P=("lobby 1" "poolroom,lobby,mens,womens 2" "lobby,poolroom,meeting 3" "landing,meeting,office,presoffice 4" "lobby 5" "lobby 6")
  for ((i = 0; i < ${#P[@]}; i += 3)); do for p in "${P[@]:i:3}"; do set -- $p; "$B" -b --python club_gap.py -- --room $1 --plant $2 > $L/plant$2.log 2>&1 & done; wait; done
  ok=0; for n in 1 2 3 4 5 6; do grep -q CLUB_GAP_FAIL $L/plant$n.log && ok=$((ok + 1)) || echo "NOT CAUGHT: plant $n"; done
  [ $ok = 6 ] && echo "CLUB_GAP_PROVEN 6 of 6" || { echo "CLUB_GAP_NOT_PROVEN $ok of 6"; exit 1; }; exit 0
fi
R=(hall poolroom,meeting lobby,landing mens,womens,office,presoffice); n=0
for r in "${R[@]}"; do "$B" -b --python club_gap.py -- --room $r > $L/room$n.log 2>&1 & n=$((n + 1)); done; wait
grep -hE "^CG|^CLUB_GAP_FAIL|Traceback" $L/room?.log
[ $(grep -l "^CLUB_GAP_PASS" $L/room?.log | wc -l) = 4 ] && echo "CLUB_GAP_PASS $(grep -ho '"rays": [0-9]*' $L/room?.log | awk '{s += $2} END {print s}') rays" || { echo CLUB_GAP_GATE_FAIL; exit 1; }
