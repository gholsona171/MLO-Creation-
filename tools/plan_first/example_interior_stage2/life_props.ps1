# life_props.ps1 (read-only on the game): the Rockstar props the club is dressed with, as the server's build (b3258, game_files.ps1) has them:
# every model named in ..\concepts_life\props.txt -> ..\vanilla\life\<model>.ydr|.yft (full RSC7, for Sollumz) with every texture its shaders
# name as .dds next to it (embedded, else the archetype's texture dictionary and its parents), so the drawings show the real objects.
# Run: powershell -File life_props.ps1      -> LIFE_PROPS n of m, plus the textures not found (index.tsv)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'game_files.ps1')
$M = Split-Path $PSScriptRoot -Parent; $Out = Join-Path $M 'vanilla\life'
if (Test-Path -LiteralPath $Out) { Remove-Item -LiteralPath $Out -Recurse -Force }; New-Item -ItemType Directory -Force $Out | Out-Null
$want = @{}; Get-Content (Join-Path $M 'concepts_life\props.txt') | ForEach-Object { $n = $_.Trim().ToLower(); if ($n) { $want[$n] = $true } }
$mod = @{}; $ytd = @{}; $ytyps = New-Object System.Collections.Generic.List[object]; $gtx = New-Object System.Collections.Generic.List[object]
foreach ($f in $GameRpfs) { if (-not $f.AllEntries) { continue }
  foreach ($e in $f.AllEntries) { $k = $e.Name.ToLower(); $b = [IO.Path]::GetFileNameWithoutExtension($k)
    if ($k.EndsWith('.ydr') -or $k.EndsWith('.yft')) { if ($want[$b] -and (-not $mod.ContainsKey($b) -or (Rank $mod[$b].Path) -le (Rank $e.Path))) { $mod[$b] = $e } }
    elseif ($k.EndsWith('.ytd')) { if (-not $ytd.ContainsKey($b) -or (Rank $ytd[$b].Path) -le (Rank $e.Path)) { $ytd[$b] = $e } }
    elseif ($k.EndsWith('.ytyp')) { $ytyps.Add($e) }
    elseif ($k -match '^gtxd\.(ymt|meta)$') { $gtx.Add($e) } } }
$hash = @{}; foreach ($b in $ytd.Keys) { $hash[[CodeWalker.GameFiles.JenkHash]::GenHash($b)] = $b }
$txd = @{}; $tr = @{}
foreach ($e in $ytyps) { try { $t = New-Object CodeWalker.GameFiles.YtypFile; $t.Load($e.File.ExtractFile($e), $e) } catch { continue }
  if (-not $t.AllArchetypes) { continue }
  foreach ($a in $t.AllArchetypes) { $n = "$($a.Name)".ToLower(); if (-not $want[$n]) { continue }
    if ($tr.ContainsKey($n) -and $tr[$n] -gt (Rank $e.Path)) { continue }
    $tr[$n] = Rank $e.Path; $txd[$n] = $hash[[uint32]$a._BaseArchetypeDef.textureDictionary.Hash] } }
$par = @{}
foreach ($e in $gtx) { try { $g = New-Object CodeWalker.GameFiles.GtxdFile; $g.Load($e.File.ExtractFile($e), $e); if ($g.TxdRelationships) { foreach ($k in $g.TxdRelationships.Keys) { $par[$k.ToLower()] = $g.TxdRelationships[$k].ToLower() } } } catch { } }
$cache = @{}
function Dict($n) { if (-not $cache.ContainsKey($n)) { $h = @{}; if ($ytd.ContainsKey($n)) { try { $y = New-Object CodeWalker.GameFiles.YtdFile; $y.Load($ytd[$n].File.ExtractFile($ytd[$n]), $ytd[$n]); foreach ($t in $y.TextureDict.Textures.data_items) { $h["$($t.Name)".ToLower()] = $t } } catch { } }; $cache[$n] = $h }; return $cache[$n] }
$rows = New-Object System.Collections.Generic.List[string]; $n = 0
foreach ($b in ($want.Keys | Sort-Object)) {
  if (-not $mod.ContainsKey($b)) { $rows.Add("missing`t$b"); continue }
  $e = $mod[$b]
  try {
    if ($e.Name.ToLower().EndsWith('.yft')) { $y = New-Object CodeWalker.GameFiles.YftFile; $y.Load($e.File.ExtractFile($e), $e); $d = $y.Fragment.Drawable }
    else { $y = New-Object CodeWalker.GameFiles.YdrFile; $y.Load($e.File.ExtractFile($e), $e); $d = $y.Drawable }
    [IO.File]::WriteAllBytes((Join-Path $Out $e.Name.ToLower()), $y.Save())
    $emb = @{}; if ($d.ShaderGroup.TextureDictionary -and $d.ShaderGroup.TextureDictionary.Textures) { foreach ($t in $d.ShaderGroup.TextureDictionary.Textures.data_items) { $emb["$($t.Name)".ToLower()] = $t } }
    $miss = @(); $got = 0; $seen = @{}
    foreach ($s in $d.ShaderGroup.Shaders.data_items) { foreach ($p in $s.ParametersList.Parameters) { if (-not ($p.Data -is [CodeWalker.GameFiles.TextureBase])) { continue }
      $tn = "$($p.Data.Name)".ToLower(); if (-not $tn -or $seen[$tn]) { continue }; $seen[$tn] = $true
      $t = $emb[$tn]; $q = $txd[$b]; $g = 0
      while (-not $t -and $q -and $g -lt 6) { $t = (Dict $q)[$tn]; $q = $par[$q]; $g++ }
      if (-not $t) { $miss += $tn; continue }
      $td = Join-Path $Out 'tex'; New-Item -ItemType Directory -Force $td | Out-Null
      $fp = Join-Path $td "$tn.dds"; if (-not (Test-Path -LiteralPath $fp)) { [IO.File]::WriteAllBytes($fp, [CodeWalker.Utils.DDSIO]::GetDDSFile($t)) }; $got++ } }
    $n++; $rows.Add("ok`t$b`t$($e.Path)`t$($txd[$b])`t$got`t$($miss -join ',')")
  } catch { $rows.Add("error`t$b`t$($_.Exception.Message)") } }
[IO.File]::WriteAllLines((Join-Path $Out 'index.tsv'), $rows)
"LIFE_PROPS $n of $($want.Count)"; $rows | Where-Object { $_ -notmatch '^ok' -or $_ -match "`t[^`t]+$" -and $_ -notmatch "`t$" } | ForEach-Object { $_ }
