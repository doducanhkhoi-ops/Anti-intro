$Root = Split-Path -Parent $PSScriptRoot

Describe 'Anti-intro Launcher & Installer Verification' {
  It 'ships valid MIT LICENSE and THIRD-PARTY-NOTICES.md' {
    $lic = Join-Path $Root 'LICENSE'
    $tp  = Join-Path $Root 'THIRD-PARTY-NOTICES.md'
    $lic | Should Exist
    $tp  | Should Exist
    (Get-Content $lic -Raw) | Should Match 'MIT License'
    (Get-Content $lic -Raw) | Should Match 'Permission is hereby granted, free of charge'
    (Get-Content $tp -Raw)  | Should Match 'Edge WebView2'
  }

  It 'parses all PowerShell scripts with zero syntax errors' {
    $scripts = Get-ChildItem $Root -Recurse -Filter '*.ps1'
    $scripts.Count | Should BeGreaterThan 4
    foreach ($s in $scripts) {
      $tokens = $null
      $errors = $null
      [System.Management.Automation.Language.Parser]::ParseFile($s.FullName, [ref]$tokens, [ref]$errors) | Out-Null
      $errors.Count | Should Be 0
    }
  }

  It 'compiles AntigravitySplash.cs cleanly to a temporary binary via csc.exe' {
    $tmpExe = Join-Path $env:TEMP ("AntigravitySplash-test-" + [guid]::NewGuid().ToString('N').Substring(0,8) + '.exe')
    try {
      & (Join-Path $Root 'scripts\build_exe.ps1') -OutExe $tmpExe | Out-Null
      $LASTEXITCODE | Should Be 0
      $tmpExe | Should Exist
      (Get-Item $tmpExe).Length | Should BeGreaterThan 15000
    } finally {
      if (Test-Path $tmpExe) { Remove-Item $tmpExe -Force -ErrorAction SilentlyContinue }
    }
  }

  It 'executes sandboxed install and full uninstall rollback without mutating real system' {
    $sandbox = Join-Path $env:TEMP ("anti-intro-sandbox-" + [guid]::NewGuid().ToString('N').Substring(0,8))
    $localApp = Join-Path $sandbox 'LocalApp'
    $appData  = Join-Path $sandbox 'RoamingApp'
    $userProf = Join-Path $sandbox 'UserProf'
    $fakeExe  = Join-Path $localApp 'Programs\antigravity\Antigravity.exe'

    New-Item -ItemType Directory -Force -Path (Split-Path $fakeExe), "$userProf\Desktop", "$appData\Microsoft\Windows\Start Menu\Programs", "$appData\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar" | Out-Null
    'mock-exe' | Set-Content $fakeExe -Encoding ASCII

    # Create mock original desktop shortcut
    $sh = New-Object -ComObject WScript.Shell
    $deskLnk = "$userProf\Desktop\Antigravity.lnk"
    $s = $sh.CreateShortcut($deskLnk)
    $s.TargetPath = $fakeExe
    $s.Arguments = '--remote-debugging-port=0'
    $s.WorkingDirectory = Split-Path $fakeExe
    $s.Save()

    $origLocal = $env:LOCALAPPDATA
    $origApp   = $env:APPDATA
    $origProf  = $env:USERPROFILE
    try {
      $env:LOCALAPPDATA = $localApp
      $env:APPDATA      = $appData
      $env:USERPROFILE  = $userProf

      & (Join-Path $Root 'install.ps1') -AntigravityExe $fakeExe -SkipLogonTask -Display secondary -Muted | Out-Null

      $installDir = Join-Path $localApp 'AntigravityIntro'
      (Join-Path $installDir 'AntigravitySplash.exe') | Should Exist
      (Join-Path $installDir 'intro-sfx-v9.wav') | Should Exist
      (Join-Path $installDir 'splash.html') | Should Exist

      $cfg = Get-Content (Join-Path $installDir 'config.json') -Raw | ConvertFrom-Json
      $cfg.display | Should Be 'secondary'
      $cfg.muted | Should Be $true

      $wrapped = $sh.CreateShortcut($deskLnk)
      $wrapped.TargetPath | Should Match 'AntigravitySplash\.exe$'

      & (Join-Path $installDir 'uninstall.ps1') -RemoveFiles -SkipScheduledTask | Out-Null
      $restored = $sh.CreateShortcut($deskLnk)
      $restored.TargetPath | Should Be $fakeExe
      $installDir | Should Not Exist
    } finally {
      $env:LOCALAPPDATA = $origLocal
      $env:APPDATA      = $origApp
      $env:USERPROFILE  = $origProf
      if (Test-Path $sandbox) { Remove-Item $sandbox -Recurse -Force -ErrorAction SilentlyContinue }
    }
  }
}
