#!/bin/bash
# Waits for the test server, connects client 1 then client 2 (-cl2), returns when both are in.
H=http://127.0.0.1:30120/c9_testharness; S="C:/Users/anton/Documents/Codex/2026-10-10/our-goal-is-to-build-machine/outputs/MLO-Workshop/server"; cd /c/C9Test/logs
sleep 25; for i in $(seq 1 45); do grep -q "c9_stores\] ready" server.log && break; sleep 4; done; sleep 25
# login-chars.sh stops c9_multichar + rcore_clothing to skip character select. A client that JOINS while c9_multichar is stopped
# never gets spawned (GTA's first-load bridge camera with "Awaiting scripts"), so start both before anyone connects.
curl -s -m 10 -X POST $H/srv -d '{"cmd":"ensure rcore_clothing"}' >/dev/null; curl -s -m 10 -X POST $H/srv -d '{"cmd":"ensure c9_multichar"}' >/dev/null; sleep 3
# clients left running from before a restart sit on a "Timed out" dialog: its Reconnect button is at 747,661
tasklist | grep -q FiveM_b3258_GTAProcess && { powershell -NoProfile -ExecutionPolicy Bypass -File C:/C9Test/clickwin.ps1 -Proc FiveM_b3258_GTAProcess -X 747 -Y 661; sleep 20; curl -s -m 3 $H/players | grep -q '"id"' || (cd /c/C9Test && node menuconnect.mjs); }   # dialog -> Reconnect; plain main menu -> connect through the menu page
tasklist | grep -q FiveM_b3258_GTAProcess || powershell -NoProfile -ExecutionPolicy Bypass -File "$S/Connect-Localhost.ps1" | tail -1
for i in $(seq 1 50); do n=$(curl -s -m 3 $H/players | grep -o '"id"' | wc -l); [ "$n" -ge 1 ] && break; sleep 5; done; sleep 30
taskkill //F //IM FiveM_cl2_b3258_GTAProcess.exe >/dev/null 2>&1; sleep 6   # client 2 has no debugger port: a clean relaunch is the reliable way back in
powershell -NoProfile -Command "Start-Process explorer.exe -ArgumentList '\"$S/Connect Localhost cl2.lnk\"'.Replace('/','\')"
for i in $(seq 1 60); do n=$(curl -s -m 3 $H/players | grep -o '"id"' | wc -l); [ "$n" -ge 2 ] && break; sleep 5; done; sleep 45; echo "players=$n"
