param(
  [switch]$Loop,
  [switch]$OnPrimary,
  [switch]$StayOpen
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$LauncherDir = Join-Path $Root 'launcher'
$SplashHtml  = Join-Path $LauncherDir 'splash.html'
$AudioSrc    = Join-Path $Root 'assets\intro-sfx-v9.wav'
if (-not (Test-Path $AudioSrc)) { $AudioSrc = Join-Path $Root 'assets\intro-sfx-v9-preview.wav' }

if (Test-Path $AudioSrc) {
  Copy-Item $AudioSrc (Join-Path $LauncherDir 'intro-sfx-v9.wav') -Force
}

Add-Type -AssemblyName System.Windows.Forms
$screens = [System.Windows.Forms.Screen]::AllScreens
if ($OnPrimary) {
  $target = $screens | Where-Object { $_.Primary } | Select-Object -First 1
  $b = $target.Bounds
  $winW = 980; $winH = 580
  $winX = $b.X + [int](($b.Width - $winW) / 2)
  $winY = $b.Y + [int](($b.Height - $winH) / 2)
} else {
  $target = $screens | Where-Object { -not $_.Primary } | Select-Object -First 1
  if (-not $target) {
    Write-Warning 'Secondary display (A12) not detected; falling back to primary.'
    $target = $screens | Where-Object { $_.Primary } | Select-Object -First 1
  }
  $b = $target.Bounds
  $winX = $b.X; $winY = $b.Y; $winW = $b.Width; $winH = $b.Height
}
Write-Host "Target screen: $($target.DeviceName) Window=($winX, $winY, ${winW}x${winH})"

# Close any stale preview window first so only one plays cleanly
Get-Process chrome,msedge,brave -ErrorAction SilentlyContinue | Where-Object {
  $_.MainWindowTitle -eq 'Antigravity Intro'
} | ForEach-Object { Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue }

$browserExe = @(
  'C:\Program Files\Google\Chrome\Application\chrome.exe',
  'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
  'C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe'
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $browserExe) { throw 'No Chromium browser found for preview.' }

$profileDir = Join-Path $env:TEMP 'agy-intro-chrome-preview'
$loopParam = if ($Loop) { '&loop=1' } else { '' }
$uri = ([System.Uri]$SplashHtml).AbsoluteUri + "?preview=1&muted=0$loopParam"

$args = @(
  "--user-data-dir=`"$profileDir`"",
  "--app=`"$uri`"",
  '--new-window',
  '--no-first-run',
  '--no-default-browser-check',
  '--disable-extensions',
  '--disable-features=Translate,TranslateUI',
  '--autoplay-policy=no-user-gesture-required',
  "--window-position=$winX,$winY",
  "--window-size=$winW,$winH"
) -join ' '

$proc = Start-Process -FilePath $browserExe -ArgumentList $args -PassThru
Start-Sleep -Milliseconds 1200

Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class WinPos {
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmd);
}
"@

$hwnd = [IntPtr]::Zero
for ($i = 0; $i -lt 25; $i++) {
  $win = Get-Process chrome,msedge,brave -ErrorAction SilentlyContinue | Where-Object {
    $_.MainWindowTitle -eq 'Antigravity Intro' -and $_.MainWindowHandle -ne [IntPtr]::Zero
  } | Select-Object -First 1
  if ($win) { $hwnd = $win.MainWindowHandle; break }
  Start-Sleep -Milliseconds 200
}
if ($hwnd -ne [IntPtr]::Zero) {
  [WinPos]::ShowWindow($hwnd, 9) | Out-Null
  $z = if ($OnPrimary) { [IntPtr](-2) } else { [IntPtr](-1) }
  [WinPos]::SetWindowPos($hwnd, $z, $winX, $winY, $winW, $winH, 0x0040) | Out-Null
  [WinPos]::SetForegroundWindow($hwnd) | Out-Null
  Write-Host "Preview window READY: HWND=$hwnd PID=$($proc.Id) at ($winX,$winY ${winW}x${winH})."
} else {
  Write-Warning 'Launched browser, could not locate HWND by title yet.'
}

if ($StayOpen) {
  $proc.WaitForExit()
}
