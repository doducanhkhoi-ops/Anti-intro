$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot

Write-Host '=== 1/2 Running Python Audio, Asset & License/Hygiene Suite ===' -ForegroundColor Cyan
python -m unittest discover -s (Join-Path $Root 'tests') -p 'test_*.py' -v
if ($LASTEXITCODE -ne 0) { throw "Python test suite failed with exit code $LASTEXITCODE" }

Write-Host ''
Write-Host '=== 2/2 Running Pester Launcher, Compile & Sandbox Installer Suite ===' -ForegroundColor Cyan
Import-Module Pester
$pesterVer = (Get-Module Pester).Version.Major
if ($pesterVer -ge 5) {
  $res = Invoke-Pester -Path (Join-Path $Root 'tests\Launcher.Tests.ps1') -PassThru
  if ($res.FailedCount -gt 0) { throw "Pester reported $($res.FailedCount) failure(s)" }
} else {
  $res = Invoke-Pester -Script (Join-Path $Root 'tests\Launcher.Tests.ps1') -PassThru
  if ($res.FailedCount -gt 0) { throw "Pester reported $($res.FailedCount) failure(s)" }
}

Write-Host ''
Write-Host 'ALL ANTI-INTRO TESTS & LICENSE CHECKS PASSED.' -ForegroundColor Green
