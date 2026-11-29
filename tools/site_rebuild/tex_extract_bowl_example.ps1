# tex_extract.ps1 (read-only on the game): Rockstar's textures by name, saved as .dds (their own compression, byte for byte) into
# ..\tex\vanilla (wiped first). Each name is looked up in the texture dictionaries of the country / shared texture packs
# (paths matching $Where); the largest copy wins. A name written name@dict.ytd is taken from that dictionary only, wherever it is
# (the lot's blacktop and parking paint live in city map dictionaries); name@model.ydr takes it from that model's own embedded
# dictionary (the road end's asphalt + gutter live inside ch2_roadsb_42.ydr). Writes ..\tex\vanilla\index.tsv (name, size, format, path).
# Usage: powershell -File tex_extract.ps1 -Names "a,b@c.ytd,..."
param([string]$Names, [string]$Where = '_hills\\country_0|gtxd|\\textures\\|cdimages')
$ErrorActionPreference = 'Stop'
$M = Split-Path $PSScriptRoot -Parent; $Out = Join-Path $M 'tex\vanilla'
if (Test-Path -LiteralPath $Out) { Remove-Item -LiteralPath $Out -Recurse -Force }; New-Item -ItemType Directory -Force $Out | Out-Null
. (Join-Path $PSScriptRoot 'game_files.ps1')                      # Rockstar's files as the server's game build has them
$want = @{}; $from = @{}
foreach ($n in ($Names -split ',')) { $n = $n.Trim().ToLower(); if (-not $n) { continue }
  $k, $d = $n -split '@', 2; $want[$k] = $null; if ($d) { $from[$k] = $d } }
$dicts = @{}; foreach ($d in $from.Values) { $dicts[$d] = $true }
foreach ($f in $GameRpfs) { if (-not $f.AllEntries) { continue }
  foreach ($e in $f.AllEntries) { $en = $e.Name.ToLower()
    if ($en.EndsWith('.ydr')) {                                     # a model's own embedded textures (name@model.ydr only)
      if (-not $dicts[$en]) { continue }
      try { $y = New-Object CodeWalker.GameFiles.YdrFile; $y.Load($e.File.ExtractFile($e), $e) } catch { continue }
      $td = $y.Drawable.ShaderGroup.TextureDictionary }
    elseif ($en.EndsWith('.ytd') -and ($dicts[$en] -or $e.Path -match $Where)) {
      try { $y = New-Object CodeWalker.GameFiles.YtdFile; $y.Load($e.File.ExtractFile($e), $e) } catch { continue }
      $td = $y.TextureDict }
    else { continue }
    if (-not $td -or -not $td.Textures) { continue }
    foreach ($t in $td.Textures.data_items) { $k = $t.Name.ToLower()
      if ($from.ContainsKey($k) -and $from[$k] -ne $en) { continue }
      if (-not $from.ContainsKey($k) -and $e.Path -notmatch $Where) { continue }
      if ($want.ContainsKey($k) -and (-not $want[$k] -or $want[$k][0].Width -lt $t.Width)) { $want[$k] = @($t, $e.Path) } } } }
$rows = @()
foreach ($k in $want.Keys) { if (-not $want[$k]) { throw "texture $k not found" }
  $t = $want[$k][0]; [IO.File]::WriteAllBytes((Join-Path $Out "$k.dds"), [CodeWalker.Utils.DDSIO]::GetDDSFile($t))
  $rows += "$k`t$($t.Width)x$($t.Height)`t$($t.Format)`t$($want[$k][1])" }
[IO.File]::WriteAllLines((Join-Path $Out 'index.tsv'), [string[]]$rows)
"TEX_EXTRACT_PASS $($rows.Count) textures"; $rows
