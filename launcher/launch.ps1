param(
  [string]$TargetId = 'default',
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$ForwardArgs
)

$ErrorActionPreference = 'SilentlyContinue'
$IntroDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SplashExe = Join-Path $IntroDir 'AntigravitySplash.exe'
if (Test-Path $SplashExe) {
  $passArgs = @($TargetId) + ($ForwardArgs | Where-Object { $_ })
  Start-Process -FilePath $SplashExe -ArgumentList $passArgs
  exit 0
}
$CfgPath  = Join-Path $IntroDir 'config.json'
$MapPath  = Join-Path $IntroDir 'targets.json'
$LogPath  = Join-Path $env:TEMP 'antigravity-intro-last.log'

function Write-IntroLog([string]$Msg) {
  try {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff') [$TargetId] $Msg" | Add-Content -Path $LogPath -Encoding UTF8
  } catch {}
}
# Keep log tiny (overwrite each run)
try { "" | Set-Content -Path $LogPath -Encoding UTF8 } catch {}

# Load config with safe defaults
$cfg = [PSCustomObject]@{
  enabled = $true
  muted = $false
  display = 'primary'
  maxDurationMs = 9500
  antigravityArgs = '--remote-debugging-port=0'
}
if (Test-Path $CfgPath) {
  try {
    $loaded = Get-Content $CfgPath -Raw | ConvertFrom-Json
    if ($null -ne $loaded.enabled) { $cfg.enabled = [bool]$loaded.enabled }
    if ($null -ne $loaded.muted) { $cfg.muted = [bool]$loaded.muted }
    if ($loaded.display) { $cfg.display = [string]$loaded.display }
    if ($loaded.maxDurationMs) { $cfg.maxDurationMs = [int]$loaded.maxDurationMs }
    if ($null -ne $loaded.antigravityArgs) { $cfg.antigravityArgs = [string]$loaded.antigravityArgs }
  } catch {}
}

# Resolve exact target executable & original args from targets.json
$AgyExe = $null
$DefaultArgs = $cfg.antigravityArgs
$WorkDir = $null
if (Test-Path $MapPath) {
  try {
    $map = Get-Content $MapPath -Raw | ConvertFrom-Json
    $prop = $map.PSObject.Properties[$TargetId]
    if (-not $prop) { $prop = $map.PSObject.Properties['default'] }
    if ($prop -and $prop.Value) {
      $AgyExe = [string]$prop.Value.exe
      if ($null -ne $prop.Value.args) { $DefaultArgs = [string]$prop.Value.args }
      if ($prop.Value.workDir) { $WorkDir = [string]$prop.Value.workDir }
    }
  } catch {}
}

if (-not $AgyExe -or -not (Test-Path $AgyExe)) {
  $candidates = @(
    (Join-Path $env:LOCALAPPDATA 'Programs\antigravity\Antigravity.exe'),
    (Join-Path $env:LOCALAPPDATA 'Programs\Antigravity\Antigravity.exe'),
    (Join-Path $env:LOCALAPPDATA 'Programs\Antigravity IDE\Antigravity IDE.exe')
  )
  $AgyExe = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $AgyExe) { Write-IntroLog 'ABORT: exe not found'; exit 0 }
if (-not $WorkDir -or -not (Test-Path $WorkDir)) { $WorkDir = Split-Path -Parent $AgyExe }

$argString = if ($ForwardArgs -and $ForwardArgs.Count -gt 0) {
  ($ForwardArgs | ForEach-Object { if ($_ -match '\s') { "`"$_`"" } else { $_ } }) -join ' '
} else {
  $DefaultArgs
}

function Start-TargetApp {
  $sp = @{ FilePath = $AgyExe; WorkingDirectory = $WorkDir }
  if ($argString) { $sp.ArgumentList = $argString }
  Start-Process @sp
}

# Check for a VISIBLY OPEN window (NOT merely a hidden tray/background Electron process!)
$normExe = [System.IO.Path]::GetFullPath($AgyExe).ToLowerInvariant()
$hasVisibleWindow = [bool](Get-Process -ErrorAction SilentlyContinue | Where-Object {
  try {
    $_.MainWindowHandle -ne [IntPtr]::Zero -and
    $_.Path -and
    ([System.IO.Path]::GetFullPath($_.Path).ToLowerInvariant() -eq $normExe)
  } catch { $false }
})

Write-IntroLog "exe=$AgyExe enabled=$($cfg.enabled) hasVisibleWindow=$hasVisibleWindow"

if ($hasVisibleWindow -or -not $cfg.enabled) {
  Write-IntroLog 'SKIP_SPLASH -> focus/forward target app'
  Start-TargetApp
  exit 0
}

# Pure-vector splash.html (infinite sharpness, self-closes after 5.0s -> 0 CPU / 0 RAM while working!)
$splashHtml = Join-Path $IntroDir 'splash.html'
$browserExe = @(
  'C:\Program Files\Google\Chrome\Application\chrome.exe',
  'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
  'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
  'C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe'
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if ((Test-Path $splashHtml) -and $browserExe) {
  Add-Type -AssemblyName System.Windows.Forms
  $screens = [System.Windows.Forms.Screen]::AllScreens
  $target = if ($cfg.display -eq 'secondary') {
    ($screens | Where-Object { -not $_.Primary } | Select-Object -First 1)
  } else {
    ($screens | Where-Object { $_.Primary } | Select-Object -First 1)
  }
  if (-not $target) { $target = $screens[0] }
  $b = $target.Bounds

  $mutedFlag = if ($cfg.muted) { '1' } else { '0' }
  $fileUri = ([System.Uri]$splashHtml).AbsoluteUri + "?muted=$mutedFlag&maxMs=$($cfg.maxDurationMs)"
  $profileDir = Join-Path $env:TEMP 'antigravity-intro-profile'

  $browserArgs = @(
    "--user-data-dir=`"$profileDir`"",
    "--app=`"$fileUri`"",
    '--no-first-run',
    '--no-default-browser-check',
    '--disable-extensions',
    '--disable-sync',
    '--disable-features=Translate,TranslateUI',
    '--autoplay-policy=no-user-gesture-required',
    "--window-position=$($b.X),$($b.Y)",
    "--window-size=$($b.Width),$($b.Height)",
    '--start-fullscreen'
  ) -join ' '

  Write-IntroLog "PLAY_SPLASH browser=$browserExe bounds=$($b.X),$($b.Y) $($b.Width)x$($b.Height)"
  $spProc = Start-Process -FilePath $browserExe -ArgumentList $browserArgs -PassThru
  Start-Sleep -Milliseconds 260
  Start-TargetApp

  Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class SplashTop {
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmd);
}
"@ -ErrorAction SilentlyContinue
  for ($i = 0; $i -lt 25; $i++) {
    $w = Get-Process chrome,msedge,brave -ErrorAction SilentlyContinue | Where-Object {
      $_.MainWindowTitle -eq 'Antigravity Intro' -and $_.MainWindowHandle -ne [IntPtr]::Zero
    } | Select-Object -First 1
    if ($w) {
      [SplashTop]::ShowWindow($w.MainWindowHandle, 9) | Out-Null
      [SplashTop]::SetWindowPos($w.MainWindowHandle, [IntPtr](-1), $b.X, $b.Y, $b.Width, $b.Height, 0x0040) | Out-Null
      [SplashTop]::SetForegroundWindow($w.MainWindowHandle) | Out-Null
      Write-IntroLog "TOPMOST_OK hwnd=$($w.MainWindowHandle) pid=$($w.Id)"
      break
    }
    Start-Sleep -Milliseconds 110
  }
  exit 0
}

Write-IntroLog 'FALLBACK: missing splash or browser'
Start-TargetApp
