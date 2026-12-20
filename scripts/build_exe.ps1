<#
.SYNOPSIS
  Compiles launcher/AntigravitySplash.cs into launcher/AntigravitySplash.exe
  using Windows built-in .NET Framework 4 csc.exe (zero Visual Studio SDK required).
#>
[CmdletBinding()]
param(
  [string]$SourcePath = (Join-Path (Split-Path -Parent $PSScriptRoot) 'launcher\AntigravitySplash.cs'),
  [string]$OutExe     = (Join-Path (Split-Path -Parent $PSScriptRoot) 'launcher\AntigravitySplash.exe')
)

$ErrorActionPreference = 'Stop'

$cscCandidates = @(
  "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe",
  "$env:WINDIR\Microsoft.NET\Framework\v4.0.30319\csc.exe"
)
$csc = $cscCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $csc) { throw 'Windows .NET Framework 4.x csc.exe not found.' }
if (-not (Test-Path $SourcePath)) { throw "Source file not found: $SourcePath" }

$outDir = Split-Path -Parent $OutExe
if ($outDir -and -not (Test-Path $outDir)) { New-Item -ItemType Directory -Force -Path $outDir | Out-Null }

Write-Host "Compiling $SourcePath -> $OutExe"
& $csc /nologo /target:winexe /optimize+ `
  /out:"$OutExe" `
  /r:System.Drawing.dll `
  /r:System.Windows.Forms.dll `
  /r:System.Web.Extensions.dll `
  "$SourcePath"

if ($LASTEXITCODE -ne 0) { throw "csc.exe exited with code $LASTEXITCODE" }
$hash = (Get-FileHash $OutExe -Algorithm SHA256).Hash
Write-Host "Build succeeded: $OutExe (SHA256=$hash)"
