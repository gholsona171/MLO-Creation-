#!/bin/bash
# rec.sh start <name> [cl2] | stop  -- records the FiveM window of client 1 (or 2) to C:\C9Test\videos\venues-1.6.0\<name>.mp4
D=/c/C9Test/videos/${RECDIR:-venues-1.7.0}; mkdir -p $D
FF=$(ls -d /c/Users/anton/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin | head -1)/ffmpeg.exe
case "$1" in
 start) pn=FiveM_b3258_GTAProcess; [ "$3" = cl2 ] && pn=FiveM_cl2_b3258_GTAProcess; h=$(powershell -NoProfile -Command "(Get-Process $pn | ? MainWindowHandle -ne 0 | Select -First 1).MainWindowHandle.ToInt64()" | tr -d '')
   "$FF" -hide_banner -loglevel error -y -f gdigrab -framerate 30 -i hwnd=$h -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p -f matroska "$D/$2.mkv" </dev/null >"$D/$2.log" 2>&1 &
   echo "$! $2" > "$D/.rec-${3:-cl1}.pid"; echo "recording $2 (pid $!)";;
 stop) for f in $D/.rec-*.pid; do [ -f "$f" ] || continue; read p n < $f; powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='ffmpeg.exe'\" | ? { \$_.CommandLine -like '*$n.mkv*' } | % { Stop-Process -Id \$_.ProcessId -Force }"; rm -f $f; sleep 2; "$FF" -hide_banner -loglevel error -y -i "$D/$n.mkv" -c copy "$D/$n.mp4" && rm -f "$D/$n.mkv" "$D/$n.log"; done; ls -la $D/*.mp4 | tail -3;;
esac
