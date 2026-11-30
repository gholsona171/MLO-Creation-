#!/bin/bash
# rig_fly.sh <probe|run|both> : one rig turn for the fly-through: deploy + restart + log in (rig_test.sh with no views), then campath. Through the queue, like rig_test.sh.
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/.." && pwd); M=${1:-both}; : > "$ROOT/review/fly/noviews.txt"
bash "$HERE/rig_test.sh" "${VIEWS:-$ROOT/review/fly/noviews.txt}"
cd /c/C9Test; ID=$(bash t.sh srv 'return table.concat(GetPlayers(),",")' | grep -o '"result":"[0-9]*' | grep -o '[0-9]*$'); [ -n "$ID" ] || exit 1
bash t.sh srv 'GlobalState.freezeTime = true return "ok"' >/dev/null
export CL=$ID OPENS=$ROOT/review/fly/opens.json; C=/c/Users/anton/Documents/Codex/MLO-Creation/tools/campath/campath.sh; TR=$(cygpath -w "$ROOT/review/fly/estate.track.json")
[ "${ROLL:-0}" = 1 ] && bash "$HERE/rig_roll.sh" $ID "$ROOT/shots/${TAG:-r1}"
[ "$M" != run ] && bash $C "$TR" probe
[ "$M" != probe ] && bash $C "$TR" run "$(cygpath -m "$ROOT/review/fly/${NAME:-estate}.mp4")"
bash t.sh cl $ID "FreezeEntityPosition(PlayerPedId(),false) SetEntityCoords(PlayerPedId(),-1896.0,2035.0,141.0,false,false,false,false) return 'ok'" 10 >/dev/null; bash t.sh srv 'GlobalState.freezeTime = false return "ok"' >/dev/null; echo RIG_FLY_DONE
