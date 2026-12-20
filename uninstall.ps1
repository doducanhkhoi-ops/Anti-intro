<#
  1-click full rollback for Antigravity Intro.
  Removes the logon-only sync task and restores EVERY backed-up shortcut (Desktop, Start Menu, Taskbar).
#>
param(
  [switch]$RemoveFiles,
  [switch]$SkipScheduledTask
)
$ErrorActionPreference = 'SilentlyContinue'
$InstallDir   = Join-Path $env:LOCALAPPDATA 'AntigravityIntro'
$BackupDir    = Join-Path $InstallDir 'backup'
$ManifestPath = Join-Path $InstallDir 'shortcuts-manifest.json'

# 1. Remove logon-only Scheduled Task
if (-not $SkipScheduledTask) {
  Unregister-ScheduledTask -TaskName 'AntigravityIntro-SyncShortcuts' -Confirm:$false -ErrorAction SilentlyContinue
}

# 2. Restore every shortcut recorded in shortcuts-manifest.json
if (Test-Path $ManifestPath) {
  $m = Get-Content $ManifestPath -Raw | ConvertFrom-Json
  foreach ($p in $m.PSObject.Properties) {
    $bakFile = Join-Path $BackupDir $p.Name
    $origPath = [string]$p.Value
    if ((Test-Path $bakFile) -and $origPath) {
      Copy-Item $bakFile $origPath -Force
      Write-Host "Restored: $origPath"
    }
  }
}

# Fallback legacy backup name
$deskBak = Join-Path $BackupDir 'Desktop_Antigravity.lnk'
if (Test-Path $deskBak) {
  Copy-Item $deskBak (Join-Path $env:USERPROFILE 'Desktop\Antigravity.lnk') -Force
  Write-Host 'Restored: Desktop\Antigravity.lnk'
}

# 3. Remove custom Start Menu shortcut
$customMenu = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Antigravity (Intro).lnk'
if (Test-Path $customMenu) {
  Remove-Item $customMenu -Force
  Write-Host 'Removed: Start Menu\Programs\Antigravity (Intro).lnk'
}

if ($RemoveFiles -and (Test-Path $InstallDir)) {
  Remove-Item $InstallDir -Recurse -Force
  Write-Host "Removed $InstallDir"
} else {
  Write-Host "Kept files in $InstallDir (pass -RemoveFiles to delete)."
}
