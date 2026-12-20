<#
  Update-safe installer for Antigravity Intro.
  Deploys to %LOCALAPPDATA%\AntigravityIntro\ (100% outside Programs\Antigravity\).
  Never modifies Antigravity.exe or app.asar. Backs up original shortcuts before updating.
  Run ONLY after approving the preview video.
#>
param(
  [switch]$UpdateDesktopShortcut,
  [switch]$CreateCustomStartMenuShortcut = $true,
  [switch]$Muted
)
$ErrorActionPreference = 'Stop'
$SrcRoot    = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallDir = Join-Path $env:LOCALAPPDATA 'AntigravityIntro'
$BackupDir  = Join-Path $InstallDir 'backup'
$AgyExe     = Join-Path $env:LOCALAPPDATA 'Programs\Antigravity\Antigravity.exe'

if (-not (Test-Path $AgyExe)) { throw "Antigravity.exe not found at $AgyExe" }
$AudioSrc   = Join-Path $SrcRoot 'assets\intro-sfx-v9.wav'
if (-not (Test-Path $AudioSrc)) { $AudioSrc = Join-Path $SrcRoot 'assets\intro-sfx-v9-preview.wav' }

New-Item -ItemType Directory -Force -Path $InstallDir, $BackupDir | Out-Null
Copy-Item (Join-Path $SrcRoot 'launcher\splash.html') $InstallDir -Force
Copy-Item (Join-Path $SrcRoot 'launcher\launch.ps1')  $InstallDir -Force
Copy-Item (Join-Path $SrcRoot 'launcher\launch.vbs')  $InstallDir -Force
Copy-Item (Join-Path $SrcRoot 'launcher\sync-shortcuts.ps1') $InstallDir -Force
Copy-Item (Join-Path $SrcRoot 'uninstall.ps1') $InstallDir -Force
if (Test-Path (Join-Path $SrcRoot 'launcher\AntigravitySplash.cs')) {
  Copy-Item (Join-Path $SrcRoot 'launcher\AntigravitySplash.cs') $InstallDir -Force
}
if (Test-Path (Join-Path $SrcRoot 'launcher\AntigravitySplash.exe')) {
  Copy-Item (Join-Path $SrcRoot 'launcher\AntigravitySplash.exe') $InstallDir -Force
}
if (Test-Path $AudioSrc) { Copy-Item $AudioSrc (Join-Path $InstallDir 'intro-sfx-v9.wav') -Force }

$cfgPath = Join-Path $InstallDir 'config.json'
if (-not (Test-Path $cfgPath)) {
  Copy-Item (Join-Path $SrcRoot 'launcher\config.json') $cfgPath -Force
}
if ($Muted) {
  $cfg = Get-Content $cfgPath -Raw | ConvertFrom-Json
  $cfg.muted = $true
  $cfg | ConvertTo-Json | Set-Content $cfgPath -Encoding UTF8
}

$sh = New-Object -ComObject WScript.Shell
$vbsPath = Join-Path $InstallDir 'launch.vbs'

function Set-IntroShortcut([string]$LnkPath, [string]$BackupName) {
  if ((Test-Path $LnkPath) -and -not (Test-Path (Join-Path $BackupDir $BackupName))) {
    Copy-Item $LnkPath (Join-Path $BackupDir $BackupName) -Force
  }
  $lnk = $sh.CreateShortcut($LnkPath)
  $lnk.TargetPath = "$env:WINDIR\System32\wscript.exe"
  $lnk.Arguments = "`"$vbsPath`""
  $lnk.WorkingDirectory = $InstallDir
  $lnk.IconLocation = "$AgyExe,0"
  $lnk.Description = 'Launch Google Antigravity with intro splash'
  $lnk.Save()
  Write-Host "Configured shortcut: $LnkPath"
}

if ($CreateCustomStartMenuShortcut) {
  $customMenu = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Antigravity (Intro).lnk'
  Set-IntroShortcut $customMenu 'StartMenu_AntigravityIntro.lnk'
}

if ($UpdateDesktopShortcut) {
  $desk = Join-Path $env:USERPROFILE 'Desktop\Antigravity.lnk'
  Set-IntroShortcut $desk 'Desktop_Antigravity.lnk'
}

Write-Host "Installed cleanly to: $InstallDir"
Write-Host "Note: Antigravity auto-updates NEVER touch $InstallDir."
