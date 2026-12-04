#!/bin/bash
# gshot.sh <out.png> [cl2] - one frame of a FiveM window through ffmpeg gdigrab (no Add-Type)
FF=$(ls -d /c/Users/anton/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin | head -1)/ffmpeg.exe
pn=FiveM_b3258_GTAProcess; [ "$2" = cl2 ] && pn=FiveM_cl2_b3258_GTAProcess; h=$(powershell -NoProfile -Command "(Get-Process $pn | ? MainWindowHandle -ne 0 | Select -First 1).MainWindowHandle.ToInt64()" | tr -d '')
"$FF" -hide_banner -loglevel error -y -f gdigrab -i hwnd=$h -frames:v 1 "$1" </dev/null && echo "$1"
