<#
.SYNOPSIS
  Full 1-click, update-safe installer for Anti-intro (Antigravity Startup Splash).
.DESCRIPTION
  Deploys pure-vector Edge WebView2 splash host + v9 Obsidian Luxury 48kHz audio
  into %LOCALAPPDATA%\AntigravityIntro\ without touching Antigravity.exe, app.asar,
  or the agy CLI. Automatically wraps GUI shortcuts and optionally registers a
  0%-CPU logon sync task so Antigravity updates never remove your splash intro.
.PARAMETER Display
  Monitor target: 'primary' (default) or 'secondary'.
.PARAMETER Muted
  Disable startup audio in config.json.
.PARAMETER BuildFromSource
  Recompile AntigravitySplash.exe locally from launcher\AntigravitySplash.cs using csc.exe.
.PARAMETER SkipLogonTask
  Do not register the AntigravityIntro-SyncShortcuts logon task.
.PARAMETER AntigravityExe
  Optional explicit path to Antigravity.exe if installed in a non-standard directory.
#>
[CmdletBinding()]
param(
  [ValidateSet('primary', 'secondary')]
  [string]$Display = 'primary',
  [switch]$Muted,
  [switch]$BuildFromSource,
  [switch]$SkipLogonTask,
  [string]$AntigravityExe
)

$ErrorActionPreference = 'Stop'
$SrcRoot    = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallDir = Join-Path $env:LOCALAPPDATA 'AntigravityIntro'
$BackupDir  = Join-Path $InstallDir 'backup'

# 1. Verify Antigravity GUI executable exists
if (-not $AntigravityExe) {
  $candidates = @(
    (Join-Path $env:LOCALAPPDATA 'Programs\antigravity\Antigravity.exe'),
    (Join-Path $env:LOCALAPPDATA 'Programs\Antigravity\Antigravity.exe'),
    (Join-Path $env:LOCALAPPDATA 'Programs\Antigravity IDE\Antigravity IDE.exe')
  )
  $AntigravityExe = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $AntigravityExe -or -not (Test-Path $AntigravityExe)) {
  throw 'Google Antigravity executable was not found. Pass -AntigravityExe "<path>" to specify it manually.'
}

# 2. Verify Edge WebView2 Evergreen Runtime is present (warns clearly if absent, fallback still launches IDE)
$wvKeys = @(
  'HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}',
  'HKCU:\Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}',
  'HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
)
$hasWv2 = [bool]($wvKeys | Where-Object { Test-Path $_ } | Select-Object -First 1)
if (-not $hasWv2) {
  Write-Warning 'Edge WebView2 Runtime registry entry not detected; launcher will auto-fallback to direct IDE launch if EmbeddedBrowserWebView.dll is missing.'
}

# 3. Optional source compilation (or compile if AntigravitySplash.exe is missing)
$exePath = Join-Path $SrcRoot 'launcher\AntigravitySplash.exe'
if ($BuildFromSource -or -not (Test-Path $exePath)) {
  & (Join-Path $SrcRoot 'scripts\build_exe.ps1') -OutExe $exePath
}

# 4. Deploy isolated runtime payload to %LOCALAPPDATA%\AntigravityIntro\
New-Item -ItemType Directory -Force -Path $InstallDir, $BackupDir | Out-Null

$runtimeFiles = @(
  @{ Src = 'launcher\AntigravitySplash.cs';  Dst = 'AntigravitySplash.cs' },
  @{ Src = 'launcher\AntigravitySplash.exe'; Dst = 'AntigravitySplash.exe' },
  @{ Src = 'launcher\splash.html';           Dst = 'splash.html' },
  @{ Src = 'assets\intro-sfx-v9.wav';        Dst = 'intro-sfx-v9.wav' },
  @{ Src = 'launcher\launch.ps1';            Dst = 'launch.ps1' },
  @{ Src = 'launcher\launch.vbs';            Dst = 'launch.vbs' },
  @{ Src = 'launcher\sync-shortcuts.ps1';    Dst = 'sync-shortcuts.ps1' },
  @{ Src = 'uninstall.ps1';                  Dst = 'uninstall.ps1' },
  @{ Src = 'README.md';                      Dst = 'README.md' },
  @{ Src = 'LICENSE';                        Dst = 'LICENSE' }
)
foreach ($item in $runtimeFiles) {
  $srcFile = Join-Path $SrcRoot $item.Src
  if (Test-Path $srcFile) {
    Copy-Item $srcFile (Join-Path $InstallDir $item.Dst) -Force
  }
}

# 5. Initialize or update config.json safely
$cfgPath = Join-Path $InstallDir 'config.json'
if (-not (Test-Path $cfgPath)) {
  Copy-Item (Join-Path $SrcRoot 'launcher\config.json') $cfgPath -Force
}
$cfg = Get-Content $cfgPath -Raw | ConvertFrom-Json
$cfg.display = $Display
if ($PSBoundParameters.ContainsKey('Muted')) { $cfg.muted = [bool]$Muted }
$cfg | ConvertTo-Json | Set-Content $cfgPath -Encoding UTF8

# 6. Ensure default target points to resolved Antigravity.exe in targets.json
$mapPath = Join-Path $InstallDir 'targets.json'
$targets = @{}
if (Test-Path $mapPath) {
  try {
    $rawMap = Get-Content $mapPath -Raw | ConvertFrom-Json
    foreach ($p in $rawMap.PSObject.Properties) {
      $targets[$p.Name] = @{ exe = [string]$p.Value.exe; args = [string]$p.Value.args; workDir = [string]$p.Value.workDir }
    }
  } catch {}
}
$targets['default'] = @{
  exe     = $AntigravityExe
  args    = $cfg.antigravityArgs
  workDir = (Split-Path -Parent $AntigravityExe)
}
$targets | ConvertTo-Json -Depth 4 | Set-Content $mapPath -Encoding UTF8

# 7. Sync Desktop / Start Menu / Taskbar shortcuts & optional logon auto-sync task
$syncArgs = @{ Quiet = $false }
if (-not $SkipLogonTask) { $syncArgs['RegisterLogonTask'] = $true }
& (Join-Path $InstallDir 'sync-shortcuts.ps1') @syncArgs

Write-Host ''
Write-Host "Anti-intro installed cleanly to: $InstallDir" -ForegroundColor Green
Write-Host "Audio: v9 Obsidian Luxury (6.80s, 48kHz Stereo) | Display: $Display | Muted: $($cfg.muted)"
Write-Host "To uninstall cleanly: powershell -ExecutionPolicy Bypass -File `"$InstallDir\uninstall.ps1`" -RemoveFiles"
