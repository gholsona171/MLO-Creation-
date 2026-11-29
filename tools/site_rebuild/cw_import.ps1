# cw_import.ps1: CodeWalker XML -> binaries (every <name>.ydr.xml in -Xml -> <name>.ydr in -Out), then each loaded back:
# "<name>.ydr <bytes> bytes, geometries <n>"   (powerline.py's spans; no embedded textures)
param([string]$Xml, [string]$Out)
$ErrorActionPreference = 'Stop'
$cw = 'C:\Users\anton\Documents\Codex\2026-10-10\our-goal-is-to-build-machine\outputs\MLO-Workshop\tools\CodeWalker'
[void][Reflection.Assembly]::LoadFrom("$cw\CodeWalker.Core.dll")
New-Item -ItemType Directory -Force $Out | Out-Null
foreach ($f in Get-ChildItem $Xml -Filter *.ydr.xml) {
  $doc = New-Object System.Xml.XmlDocument; $doc.Load($f.FullName); $name = $f.Name -replace '\.ydr\.xml$', ''
  $bytes = ([CodeWalker.GameFiles.XmlYdr]::GetYdr($doc, (Join-Path $Xml $name))).Save(); $p = Join-Path $Out "$name.ydr"; [IO.File]::WriteAllBytes($p, $bytes)
  $c = New-Object CodeWalker.GameFiles.YdrFile; $c.Load($bytes)
  "{0}.ydr {1} bytes, geometries {2}" -f $name, $bytes.Length, (($c.Drawable.DrawableModels.High | % { $_.Geometries.Count } | Measure-Object -Sum).Sum)
}
