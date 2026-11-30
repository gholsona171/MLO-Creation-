#!/bin/bash
# bld_all.sh [names]: the four buildings in parallel, then the coplanar sweep
cd "$(dirname "$0")"; mkdir -p ../logs; PY=/c/Users/anton/AppData/Local/Programs/Python/Python313/python
BL="/c/Users/anton/Documents/Codex/2026-10-10/our-goal-is-to-build-machine/outputs/MLO-Workshop/tools/blender-4.5.14-windows-x64/blender.exe"
W="${*:-house works barn gate}"; for b in house works barn gate; do $PY plan_$b.py | grep -q PASS || { echo "PLAN_FAIL $b"; $PY plan_$b.py; exit 1; }; done
$PY furnish.py || exit 1
for b in $W; do "$BL" -b --python build_bld.py -- $b > ../logs/bld_$b.log 2>&1 & done; wait
for b in $W; do grep -hE "BLD_PASS|Error|line [0-9]+, in" ../logs/bld_$b.log | tail -6 | cut -c1-400; done
for b in $W; do powershell -NoProfile -ExecutionPolicy Bypass -File ../../MLO-Creation/tools/texture_budget/tex_slim.ps1 -Mode shrink -Dir "$(cygpath -w ../site/bld/$b)" -BudgetMiB 14 -Compress BC7 | tail -4; done
$PY ../../MLO-Creation/tools/texture_budget/rsc_size.py ../site/bld | sort -k2 -n -r | head -5
$PY bld_sweep.py
