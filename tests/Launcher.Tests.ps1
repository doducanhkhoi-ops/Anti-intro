Describe 'Anti-intro Launcher & Installer Verification' {
  BeforeAll {
    $script:Root = Split-Path -Parent $PSScriptRoot
    function script:Assert-True([bool]$Condition, [string]$Message) {
      if (-not $Condition) { throw "Assertion failed: $Message" }
    }
  }

  It 'ships valid MIT LICENSE and THIRD-PARTY-NOTICES.md' {
    $lic = Join-Path $script:Root 'LICENSE'
    $tp  = Join-Path $script:Root 'THIRD-PARTY-NOTICES.md'
    Assert-True (Test-Path $lic) "Missing LICENSE at $lic"
    Assert-True (Test-Path $tp) "Missing THIRD-PARTY-NOTICES.md at $tp"
    $licText = Get-Content $lic -Raw
    $tpText  = Get-Content $tp -Raw
    Assert-True ($licText -match 'MIT License') 'LICENSE missing MIT License header'
    Assert-True ($licText -match 'Permission is hereby granted, free of charge') 'LICENSE missing MIT permission clause'
    Assert-True ($tpText -match 'Edge WebView2') 'THIRD-PARTY-NOTICES.md missing Edge WebView2 notice'
  }

  It 'parses all PowerShell scripts with zero syntax errors' {
    $scripts = Get-ChildItem $script:Root -Recurse -Filter '*.ps1'
    Assert-True ($scripts.Count -gt 4) "Expected >4 .ps1 files, found $($scripts.Count)"
    foreach ($s in $scripts) {
      $tokens = $null
      $errors = $null
      [System.Management.Automation.Language.Parser]::ParseFile($s.FullName, [ref]$tokens, [ref]$errors) | Out-Null
      Assert-True ($errors.Count -eq 0) "Syntax error in $($s.FullName): $($errors -join '; ')"
    }
  }

  It 'compiles AntigravitySplash.cs cleanly to a temporary binary via csc.exe' {
    $tmpExe = Join-Path $env:TEMP ("AntigravitySplash-test-" + [guid]::NewGuid().ToString('N').Substring(0,8) + '.exe')
    try {
      & (Join-Path $script:Root 'scripts\build_exe.ps1') -OutExe $tmpExe | Out-Null
      Assert-True ($LASTEXITCODE -eq 0) "build_exe.ps1 exited with $LASTEXITCODE"
      Assert-True (Test-Path $tmpExe) "Compiled binary missing at $tmpExe"
      $len = (Get-Item $tmpExe).Length
      Assert-True ($len -gt 15000) "Compiled binary too small ($len bytes)"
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

      & (Join-Path $script:Root 'install.ps1') -AntigravityExe $fakeExe -SkipLogonTask -Display secondary -Muted | Out-Null

      $installDir = Join-Path $localApp 'AntigravityIntro'
      Assert-True (Test-Path (Join-Path $installDir 'AntigravitySplash.exe')) 'AntigravitySplash.exe not deployed'
      Assert-True (Test-Path (Join-Path $installDir 'intro-sfx-v9.wav')) 'intro-sfx-v9.wav not deployed'
      Assert-True (Test-Path (Join-Path $installDir 'splash.html')) 'splash.html not deployed'

      $cfg = Get-Content (Join-Path $installDir 'config.json') -Raw | ConvertFrom-Json
      Assert-True ($cfg.display -eq 'secondary') "Expected display=secondary, got $($cfg.display)"
      Assert-True ($cfg.muted -eq $true) "Expected muted=true, got $($cfg.muted)"

      $wrapped = $sh.CreateShortcut($deskLnk)
      Assert-True ($wrapped.TargetPath -match 'AntigravitySplash\.exe$') "Shortcut not wrapped: $($wrapped.TargetPath)"

      & (Join-Path $installDir 'uninstall.ps1') -RemoveFiles -SkipScheduledTask | Out-Null
      $restored = $sh.CreateShortcut($deskLnk)
      Assert-True (Test-Path $restored.TargetPath) "Restored shortcut target missing: $($restored.TargetPath)"
      Assert-True ((Split-Path -Leaf $restored.TargetPath) -eq 'Antigravity.exe') "Shortcut not restored to Antigravity.exe: $($restored.TargetPath)"
      Assert-True ((Get-Content $restored.TargetPath -Raw).Trim() -eq 'mock-exe') "Restored shortcut target mismatch: $($restored.TargetPath)"
      Assert-True (-not (Test-Path $installDir)) "Install dir not removed: $installDir"
    } finally {
      $env:LOCALAPPDATA = $origLocal
      $env:APPDATA      = $origApp
      $env:USERPROFILE  = $origProf
      if (Test-Path $sandbox) { Remove-Item $sandbox -Recurse -Force -ErrorAction SilentlyContinue }
    }
  }
}
