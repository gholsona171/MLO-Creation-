#!/bin/bash
# Full restart: server, both clients, both characters. Run in the background (takes several minutes).
cd /c/C9Test
powershell -NoProfile -ExecutionPolicy Bypass -File C:/C9Test/Stop-C9Test.ps1 2>&1 | tail -1
sleep 5
powershell -NoProfile -Command "Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','C:\C9Test\Start-C9Test.ps1' -WindowStyle Hidden"
./connect-both.sh; ./login-chars.sh; ./t.sh players | cut -c1-300
