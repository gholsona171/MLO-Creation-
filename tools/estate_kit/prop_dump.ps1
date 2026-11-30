# prop_dump.ps1 (read-only): every base archetype of the game build (b3258, game_files.ps1): name -> ytyp, bounds, physics dictionary, flags,
# newest copy wins. Interior shells and city models are left out by size (> 12 m). -> survey\props_b3258.json
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'game_files.ps1')
$out = @{}; $rk = @{}
foreach ($f in $GameRpfs) { if (-not $f.AllEntries) { continue }
  foreach ($e in $f.AllEntries) { if ($e.Name -notmatch '\.ytyp$') { continue }
    try { $t = New-Object CodeWalker.GameFiles.YtypFile; $t.Load($e.File.ExtractFile($e), $e) } catch { continue }
    if (-not $t.AllArchetypes) { continue }
    $r = Rank $e.Path
    foreach ($a in $t.AllArchetypes) { $b = $a._BaseArchetypeDef; $n = "$($a.Name)".ToLower(); if ($a.Type -ne 0 -and "$($a.Type)" -notmatch 'Base') { continue }
      if (($b.bbMax.X - $b.bbMin.X) -gt 12 -or ($b.bbMax.Y - $b.bbMin.Y) -gt 12) { continue }
      if ($rk.ContainsKey($n) -and $rk[$n] -gt $r) { continue }
      $rk[$n] = $r
      $out[$n] = @([Math]::Round($b.bbMin.X,3),[Math]::Round($b.bbMin.Y,3),[Math]::Round($b.bbMin.Z,3),[Math]::Round($b.bbMax.X,3),[Math]::Round($b.bbMax.Y,3),[Math]::Round($b.bbMax.Z,3),[IO.Path]::GetFileNameWithoutExtension($e.Name),[int]($b.physicsDictionary.Hash -ne 0),[long]$b.flags,"$($b.assetType)") } } }
$out | ConvertTo-Json -Depth 3 -Compress | Set-Content (Join-Path (Split-Path $PSScriptRoot -Parent) 'survey\props_b3258.json') -Encoding utf8
"PROP_DUMP_PASS $($out.Count)"
