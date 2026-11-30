# prop_extract.ps1 (read-only on the game): named props' .ydr as files Blender can import (RSC7 header kept) into ..\vanilla\props, plus
# what each one is made of: archetype texture dictionary, LOD vertex / index counts, shaders and their textures (embedded or not).
# Usage: -Names prop_a,prop_b
param([string[]]$Names)
$ErrorActionPreference = 'Stop'
$M = Split-Path $PSScriptRoot -Parent; $Out = Join-Path $M 'vanilla\props'; New-Item -ItemType Directory -Force $Out | Out-Null
$gta = 'C:\Program Files (x86)\Steam\steamapps\common\Grand Theft Auto V'
$cw = 'C:\Users\anton\Documents\Codex\2026-10-10\our-goal-is-to-build-machine\outputs\MLO-Workshop\tools\CodeWalker'
[void][Reflection.Assembly]::LoadFrom("$cw\CodeWalker.Core.dll")
[CodeWalker.GameFiles.GTA5Keys]::LoadFromPath($gta, $false, $null)
$rpf = New-Object CodeWalker.GameFiles.RpfManager
$rpf.Init($gta, $false, [Action[string]]{ param($s) }, [Action[string]]{ param($s) }, $false, $true)
$want = @{}; $Names | % { $want["$_.ydr"] = $null }
foreach ($f in $rpf.AllRpfs) { if (-not $f.AllEntries) { continue }
  foreach ($e in $f.AllEntries) { if ($want.ContainsKey($e.NameLower)) { $want[$e.NameLower] = $e } } }   # the last one wins (updates come last)
$arch = Get-Content (Join-Path $PSScriptRoot 'arch_ytyp.json') -Raw | ConvertFrom-Json
foreach ($n in $Names) {
  $e = $want["$n.ydr"]; if (-not $e) { "MISSING $n"; continue }
  $raw = $e.File.ExtractFile($e); $y = New-Object CodeWalker.GameFiles.YdrFile; $y.Load($raw, $e)
  [IO.File]::WriteAllBytes((Join-Path $Out "$n.ydr"), [CodeWalker.GameFiles.ResourceBuilder]::AddResourceHeader($e, [CodeWalker.GameFiles.ResourceBuilder]::Compress($raw)))
  $ytf = $arch.$n.path; $txd = ''
  if ($ytf) { $te = $rpf.GetEntry($ytf); if ($te) { $yt = New-Object CodeWalker.GameFiles.YtypFile; $yt.Load($te.File.ExtractFile($te), $te); $a = $yt.AllArchetypes | ? { $_.Name -eq $n } | Select -First 1; if ($a) { $txd = $a.TextureDict.ToString() } } }
  "$n  <- $($e.Path)  txd $txd"
  foreach ($l in 'High', 'Med', 'Low', 'VLow') { $ms = $y.Drawable.DrawableModels.$l; if ($ms) { $v = 0; $i = 0; $ms | % { $_.Geometries | % { $v += $_.VerticesCount; $i += $_.IndicesCount } }; "  $l verts $v tris $($i / 3) dist $($y.Drawable."LodDist$l")" } }
  foreach ($s in $y.Drawable.ShaderGroup.Shaders.data_items) { $t = @(); foreach ($p in $s.ParametersList.Parameters) { if ($p.Data -is [CodeWalker.GameFiles.TextureBase]) { $t += $p.Data.Name + $(if ($p.Data -is [CodeWalker.GameFiles.Texture]) { '(emb)' } else { '' }) } }; "  $($s.FileName) : $($t -join ', ')" }
  "  bound: $($y.Drawable.Bound -ne $null)"
}
