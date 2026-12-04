# Starts the local Cloud Nine test server (C:\C9Test\live) with the safe local config. Never the VPS.
# Since Nov 1 2026 it runs under txAdmin (portal http://127.0.0.1:40120, localhost only). txAdmin's profile is
# C:\C9Test\txData\default\config.json (data path C:\C9Test\live, cfg server.local.cfg, onesync on, autostart), so the
# server comes up on its own exactly as before. Everything FXServer prints still lands in C:\C9Test\logs\server.log.
# The pre-txAdmin script is kept as C:\C9Test\rebuild\Start-C9Test.plain.ps1.bak.
$rt='C:\Users\anton\Documents\Codex\2026-10-10\our-goal-is-to-build-machine\outputs\MLO-Workshop\server\runtime\FXServer.exe'
$db='C:\C9Test\db'
if(-not (Get-Process mariadbd -ErrorAction SilentlyContinue)){ Start-Process "$db\mariadb-11.4.4-winx64\bin\mariadbd.exe" -ArgumentList "--defaults-file=$db\my.ini",'--console' -WindowStyle Hidden -RedirectStandardError "$db\mariadbd.log"; Start-Sleep 5 }
$log='C:\C9Test\logs'; New-Item -ItemType Directory -Force $log | Out-Null
$env:TXHOST_DATA_PATH='C:\C9Test\txData'
$env:TXHOST_TXA_PORT='40120'
$env:TXHOST_INTERFACE='127.0.0.1'
$p=Start-Process $rt -WorkingDirectory 'C:\C9Test\live' -WindowStyle Hidden -RedirectStandardOutput "$log\server.log" -RedirectStandardError "$log\server.err.log" -PassThru
$p.Id | Set-Content "$log\server.pid"; "started txAdmin + FXServer pid $($p.Id) (portal http://127.0.0.1:40120)"
