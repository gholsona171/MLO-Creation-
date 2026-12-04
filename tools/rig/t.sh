#!/bin/bash
# t.sh srv '<lua>' | cl <player> '<lua>' | cmd <player> '<command>' | con '<console command>' | shot <player> <name> | players
H=http://127.0.0.1:30120/c9_testharness
touch /c/C9Test/rig.activity   # (rig_queue.py: the rig is in use)
# JSON through node (Python 3.13 / py vanished from this PC on Nov 5 2026; node is the dependable runtime here)
j() { node -e 'const a=process.argv.slice(1),o={};for(let i=0;i<a.length;i+=2)o[a[i]]=a[i]==="player"?Number(a[i+1]):a[i+1];console.log(JSON.stringify(o))' "$@"; }
case "$1" in
 srv) curl -s -m 20 -X POST $H/eval -d "$(j code "$2")";;
 con) curl -s -m 10 -X POST $H/srv -d "$(j cmd "$2")";;
 cl|cmd) k=eval; f=code; [ "$1" = cmd ] && k=cmd && f=cmd; id=$(curl -s -m 10 -X POST $H/cl -d "$(j player "$2" kind $k $f "$3")" | node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>console.log(JSON.parse(s).id))'); for i in $(seq 1 ${4:-20}); do r=$(curl -s -m 5 -X POST $H/result -d "{\"id\":\"$id\"}"); echo "$r" | grep -q '"pending"' || break; sleep 1; done; echo "$r";;
 shot) curl -s -m 10 -X POST $H/shot -d "$(j player "$2" name "$3")";;
 players) curl -s -m 5 $H/players;;
esac; echo
