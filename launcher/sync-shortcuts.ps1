<#
  Auto-syncs all GUI Antigravity shortcuts (Desktop, Start Menu, Taskbar Pinned)
  to the update-safe external intro wrapper WITHOUT touching any app binary, app.asar,
  or Antigravity CLI (agy.exe).
  Runs in ~0.15s on logon (0% continuous background CPU).
#>
param(
  [switch]$Quiet,
  [switch]$RegisterLogonTask
)
$ErrorActionPreference = 'SilentlyContinue'
$InstallDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackupDir  = Join-Path $InstallDir 'backup'
$MapPath    = Join-Path $InstallDir 'targets.json'
$ManifestPath = Join-Path $InstallDir 'shortcuts-manifest.json'
$SplashExe  = Join-Path $InstallDir 'AntigravitySplash.exe'
$VbsPath    = Join-Path $InstallDir 'launch.vbs'
$UseNative  = Test-Path $SplashExe

New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
$sh = New-Object -ComObject WScript.Shell

# Load existing targets map (preserve original exe + args even after shortcut is wrapped)
$targets = @{}
if (Test-Path $MapPath) {
  try {
    $raw = Get-Content $MapPath -Raw | ConvertFrom-Json
    foreach ($p in $raw.PSObject.Properties) {
      $targets[$p.Name] = @{ exe = [string]$p.Value.exe; args = [string]$p.Value.args; workDir = [string]$p.Value.workDir }
    }
  } catch {}
}

# Seed default Antigravity app entry if absent
$defaultExe = @(
  (Join-Path $env:LOCALAPPDATA 'Programs\antigravity\Antigravity.exe'),
  (Join-Path $env:LOCALAPPDATA 'Programs\Antigravity\Antigravity.exe')
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($defaultExe -and -not $targets.ContainsKey('default')) {
  $targets['default'] = @{
    exe = $defaultExe
    args = '--remote-debugging-port=0'
    workDir = (Split-Path -Parent $defaultExe)
  }
}

# Load shortcut backup manifest (maps safe backup filename -> original shortcut full path)
$manifest = @{}
if (Test-Path $ManifestPath) {
  try {
    $rawM = Get-Content $ManifestPath -Raw | ConvertFrom-Json
    foreach ($p in $rawM.PSObject.Properties) {
      $manifest[$p.Name] = [string]$p.Value
    }
  } catch {}
}

# Helper: stable short hash slug from path
function Get-Slug([string]$Text) {
  $sha = [System.Security.Cryptography.SHA256]::Create()
  $bytes = $sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($Text.ToLowerInvariant()))
  return 't_' + ([System.BitConverter]::ToString($bytes).Replace('-', '').Substring(0, 8).ToLowerInvariant())
}

# Candidate shortcut locations (user-writable; never touch CLI agy.exe or unrelated theme stubs)
$lnkPaths = @()
$scanDirs = @(
  "$env:USERPROFILE\Desktop",
  "$env:APPDATA\Microsoft\Windows\Start Menu\Programs",
  "$env:APPDATA\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar"
)
foreach ($d in $scanDirs) {
  if (Test-Path $d) {
    $lnkPaths += Get-ChildItem $d -Recurse -Filter '*Antigravity*.lnk' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
  }
}

$updated = 0
foreach ($lnkPath in ($lnkPaths | Select-Object -Unique)) {
  # Skip broken unrelated third-party theme shortcut (e.g. Liquid Glass missing .antigravity-theme)
  $lnk = $sh.CreateShortcut($lnkPath)
  $tPath = [string]$lnk.TargetPath
  $tArgs = [string]$lnk.Arguments

  $isNativeOurs = ($tPath -ieq $SplashExe)
  $isLegacyVbs  = ($tPath -match 'wscript\.exe$' -and $tArgs -match 'AntigravityIntro\\launch\.vbs')
  if ($isNativeOurs -or $isLegacyVbs) {
    $slug = 'default'
    if ($tArgs -match 'launch\.vbs"\s+(\S+)') { $slug = $Matches[1] }
    elseif ($isNativeOurs -and $tArgs -match '^(\S+)') { $slug = $Matches[1] }

    $desiredTarget = if ($UseNative) { $SplashExe } else { "$env:WINDIR\System32\wscript.exe" }
    $desiredArgs   = if ($UseNative) { $slug } else { "`"$VbsPath`" $slug" }
    if ($tPath -ine $desiredTarget -or $tArgs -ne $desiredArgs) {
      $lnk.TargetPath = $desiredTarget
      $lnk.Arguments = $desiredArgs
      $lnk.WorkingDirectory = $InstallDir
      if ($targets[$slug]) { $lnk.IconLocation = "$($targets[$slug].exe),0" }
      elseif ($targets['default']) { $lnk.IconLocation = "$($targets['default'].exe),0" }
      $lnk.Save()
      $updated++
      if (-not $Quiet) { Write-Host "Upgraded [$slug]: $lnkPath" }
    }
    continue
  }

  # Only wrap genuine Antigravity GUI executables (never CLI agy.exe, uninstallers, or broken theme stubs!)
  $isAgyGui = ($tPath -match 'Antigravity.*\.exe$' -and $tPath -notmatch 'Uninstall|elevate|agy\.exe$' -and (Test-Path $tPath))
  if (-not $isAgyGui) { continue }

  $bakKey = (Get-Slug $lnkPath) + '.lnk'
  $bakFile = Join-Path $BackupDir $bakKey
  if (-not (Test-Path $bakFile)) {
    Copy-Item $lnkPath $bakFile -Force
  }
  $manifest[$bakKey] = $lnkPath

  $slug = if ($tPath -ieq $defaultExe -and ($tArgs -eq '--remote-debugging-port=0' -or $tArgs -eq '')) {
    'default'
  } else {
    Get-Slug ($tPath + '|' + $tArgs)
  }
  $resolvedWorkDir = if ($lnk.WorkingDirectory -and (Test-Path $lnk.WorkingDirectory)) { $lnk.WorkingDirectory } else { Split-Path -Parent $tPath }
  $targets[$slug] = @{
    exe = $tPath
    args = $tArgs
    workDir = $resolvedWorkDir
  }

  $lnk.TargetPath = if ($UseNative) { $SplashExe } else { "$env:WINDIR\System32\wscript.exe" }
  $lnk.Arguments = if ($UseNative) { $slug } else { "`"$VbsPath`" $slug" }
  $lnk.WorkingDirectory = $InstallDir
  $lnk.IconLocation = "$tPath,0"
  $lnk.Description = 'Launch Google Antigravity with intro splash'
  $lnk.Save()
  $updated++
  if (-not $Quiet) { Write-Host "Wrapped GUI shortcut [$slug]: $lnkPath" }
}

# Save targets.json and shortcuts-manifest.json
$targets | ConvertTo-Json -Depth 4 | Set-Content $MapPath -Encoding UTF8
$manifest | ConvertTo-Json -Depth 2 | Set-Content $ManifestPath -Encoding UTF8

# Preserve custom Start Menu backup tracking (so uninstall removes Antigravity (Intro).lnk cleanly)
if ($RegisterLogonTask) {
  $taskName = 'AntigravityIntro-SyncShortcuts'
  $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$InstallDir\sync-shortcuts.ps1`" -Quiet"
  $trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Seconds 30)
  Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Description 'Re-links Antigravity GUI shortcuts to AntigravityIntro after auto-updates (0% background CPU).' -Force | Out-Null
  if (-not $Quiet) { Write-Host "Registered logon-only task: $taskName" }
}

if (-not $Quiet) { Write-Host "Sync complete. Updated $updated shortcut(s). Tracked targets: $($targets.Count)" }
