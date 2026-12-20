<div align="center">

<img src="./assets/banner.png" alt="Anti-intro Banner" width="880" />

# Anti - intro

**Update-safe, native Windows startup splash video & Obsidian Luxury sonic intro for Google Antigravity.**

[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%2F%2011%20x64-0A66C2?style=flat-square)](https://github.com/doducanhkhoi-ops/Anti-intro)
[![Render Engine](https://img.shields.io/badge/render-Pure%20Vector%2060--144Hz-6366F1?style=flat-square)](#architecture)
[![Audio](https://img.shields.io/badge/audio-v9%20Obsidian%20Luxury%2048kHz-111827?style=flat-square)](#visual--sonic-timeline)
[![CI](https://github.com/doducanhkhoi-ops/Anti-intro/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/doducanhkhoi-ops/Anti-intro/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-MIT-10B981?style=flat-square)](./LICENSE)

[Watch 1080p60 Video (with Sound)](./assets/anti-intro-1080p.mp4) · [Full Installation Guide](#-installation) · [Configuration](#-configuration) · [Run Tests](#-testing--verification) · [Uninstall](#-uninstall--rollback)

</div>

---

## Preview

> Animated preview below (`640x360`). For full **1920x1080 @ 60fps** crystal vector clarity with the **48kHz stereo `v9 — Obsidian Luxury` (`6.80s`)** soundtrack, download or play **[`assets/anti-intro-1080p.mp4`](./assets/anti-intro-1080p.mp4)**.

<p align="center">
  <img src="./assets/preview.gif" alt="Anti-intro motion sequence preview" width="820" />
</p>

---

## Highlights

- **Infinite-Sharpness Pure Vector Rendering (`60–144Hz`):** Hardware-accelerated HTML5 Canvas + exact cubic-Bezier contour geometry (`72`-node arch path), scaled crisply at any monitor DPI without video compression blocking.
- **Native Embedded Host (`AntigravitySplash.exe`):** Uses Windows layered Win32 windowing + installed Evergreen **Edge WebView2** — **never** launches external browser chrome, address bars, *Press Esc* toast banners, or translation prompts.
- **`v9 — Obsidian Luxury` Audio (`6.80s`, 48kHz Stereo PCM):** Linear-headroom (`0.65` peak, `-20.7 dBFS` RMS, zero fuzz clipping) polyphonic CS-80 monolith, bowed Chladni titanium sweep, reversed glass reverb pulls, and a `3.2s` cinema hall dissolve played directly via Win32 `winmm.dll` (`WaveOutPlayer`).
- **Seamless Daylight Handoff:** At `4.82s`, the logo rushes straight toward the viewport and blooms into pearl-white `#F8FBFF`, holds cleanly until Antigravity finishes painting underneath, becomes click-through (`WS_EX_TRANSPARENT`), and dissolves `100% -> 0%` smoothly while the audio tail decays to silence.
- **100% Update-Safe & Non-Invasive:** Installs strictly inside `%LOCALAPPDATA%\AntigravityIntro\`. **Never modifies** `Antigravity.exe`, `app.asar`, or the `agy` CLI. A `0%`-CPU logon-only task keeps GUI shortcuts synced after Antigravity auto-updates.
- **Instant Focus Guard:** When Antigravity already has a visible window open, the splash skips in `~4ms` and focuses the active app directly.

---

## Visual & Sonic Timeline

| Window | Visual Choreography (`splash.html`) | `v9 Obsidian Luxury` Audio (`intro-sfx-v9.wav`) |
| :--- | :--- | :--- |
| **`0.04s – 1.05s`** | Horizon ignition flare (`0.38s` peak) emerges from `#000000` | Soft brushed silk-glass horizon breath + `D2` (`73.42Hz`) analog weight |
| **`0.46s – 2.25s`** | Twin orbital comets lock at `2.9 rad/s` and tighten (`1.05–1.85s`) | Bowed Chladni titanium partials sweeping stereo with whisper Shepard lift |
| **`1.18s – 2.18s`** | Pure vector arch draw-on converges at apex (`2.18s`) | Reversed crystal glass pull locks into tactile anodized magnetic latch (`2.18s`) |
| **`2.18s – 3.48s`** | Zero-G ghost echoes (`2.16–2.31s`) + floating luminous monolith | Wide CS-80 sus2 pad (`D2 / A2 / E3`) + `F3` dark-Lydian tension |
| **`3.48s – 3.84s`** | Anticipation recoil (`1.00 -> 0.93x`) | Weaponized reverse crystal suction + `48ms` gravity vacuum pocket |
| **`3.84s – 4.82s`** | Straight-at-camera hyper-dive (`diveT^3.2`) + SAO rings -> `#F8FBFF` | Chest sub-gravity release (`78 -> 36.7Hz`) + bright `Dmaj9` crystal wash |
| **`4.82s – 6.80s`** | Native `OverlayForm` dissolves pearl-white veil onto live IDE | Smooth `3.2s` cinema hall reverb decay into complete silence |

---

## Architecture

```mermaid
flowchart LR
    Shortcut["Desktop / Start Menu / Taskbar .lnk"] --> Host["AntigravitySplash.exe (Win32)"]
    Host -->|"Window already open"| Focus["Focus Antigravity.exe (~4ms)"]
    Host -->|"Cold start"| Parallel["Spawn Antigravity.exe underneath"]
    Host --> WV2["Embedded Edge WebView2 (splash.html)"]
    Host --> Audio["winmm.dll WaveOutPlayer (intro-sfx-v9.wav)"]
    WV2 -->|"4.82s PEAK_WHITE"| Veil["Click-through #F8FBFF Overlay"]
    Veil -->|"Wait IDE paint + 1.02s gamma dissolve"| Tail["Wait audio tail (~6.80s) & exit"]
```

---

## Installation

### Prerequisites
- **Windows 10 / 11** (`x64`)
- **Google Antigravity** desktop app installed
- **Microsoft Edge WebView2 Runtime** (preinstalled on modern Windows 10/11; launcher safely falls back to direct IDE launch if absent)

### Method 1: Full 1-Click Installer (Recommended)

Clone or download this repository, then run `install.ps1` in PowerShell:

```powershell
git clone https://github.com/doducanhkhoi-ops/Anti-intro.git
cd Anti-intro
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

What `install.ps1` does automatically:
1. Verifies `Antigravity.exe` and checks the Evergreen Edge WebView2 Runtime.
2. Deploys the isolated runtime payload into `%LOCALAPPDATA%\AntigravityIntro\`.
3. Backs up your original shortcuts into `backup\` + `shortcuts-manifest.json`.
4. Wraps your Desktop, Start Menu, and Pinned Taskbar Antigravity `.lnk` shortcuts (`launch.vbs` / `AntigravitySplash.exe`) without touching `Antigravity.exe`, `app.asar`, or `agy` CLI.
5. Registers a zero-background-CPU logon task (`AntigravityIntro-SyncShortcuts`) to preserve integration across Antigravity updates.

#### Installer Flags

```powershell
# Compile AntigravitySplash.exe locally from C# source instead of using prebuilt binary
powershell -ExecutionPolicy Bypass -File .\install.ps1 -BuildFromSource

# Play the intro on a secondary monitor (e.g., USB display) with audio muted
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Display secondary -Muted

# Specify a custom Antigravity.exe path and skip logon task registration
powershell -ExecutionPolicy Bypass -File .\install.ps1 -AntigravityExe "D:\Apps\Antigravity\Antigravity.exe" -SkipLogonTask
```

### Method 2: Preview Loop (Without Modifying Shortcuts)

Test the pure-vector animation and `v9 Obsidian Luxury` audio cleanly in a standalone kiosk window:

```powershell
# Play on secondary monitor (A12 / USB display) fullscreen
powershell -ExecutionPolicy Bypass -File .\play-on-a12.ps1 -Loop

# Play in a centered window on primary screen
powershell -ExecutionPolicy Bypass -File .\play-on-a12.ps1 -Loop -OnPrimary
```

Controls during preview: `F` fullscreen · `M` mute/unmute · `Space` replay · `Esc` close.

### Method 3: Build & Export From Source (Developers)

Requires Python 3.10+ (`numpy`) for audio synthesis, .NET Framework 4 `csc.exe` (built into Windows) for C#, and Node 18+ + Playwright Chromium/FFmpeg for video export:

```powershell
# 1. Recompile AntigravitySplash.exe cleanly from launcher/AntigravitySplash.cs
.\scripts\build_exe.ps1

# 2. Regenerate assets/intro-sfx-v9.wav from DSP script (requires numpy)
python .\scripts\build_audio_v9.py

# 3. Export 1920x1080@60fps MP4, README preview GIF, and hero banner
node .\scripts\render_video.mjs
```

---

## Configuration

Edit `%LOCALAPPDATA%\AntigravityIntro\config.json` (see [`config.example.json`](./config.example.json)):

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `enabled` | `boolean` | `true` | Set `false` to bypass splash instantaneously while keeping installation intact |
| `muted` | `boolean` | `false` | Set `true` to silence `intro-sfx-v9.wav` |
| `display` | `string` | `"primary"` | `"primary"` or `"secondary"` monitor playback |
| `maxDurationMs` | `number` | `9500` | Safety failsafe ceiling (`ms`) ensuring clean IDE reveal |
| `antigravityArgs` | `string` | `"--remote-debugging-port=0"` | Default CLI flags forwarded to `Antigravity.exe` |

Shortcuts while splash plays: `Esc`, `Space`, `Enter`, or Mouse Click skips immediately (`320ms` fade); `M` toggles mute.

---

## Testing & Verification

Every push to `main` is verified automatically on `windows-latest` via **[GitHub Actions CI](https://github.com/doducanhkhoi-ops/Anti-intro/actions/workflows/ci.yml)**. You can run the full verification suite locally with one command:

```powershell
powershell -ExecutionPolicy Bypass -File .\tests\run_all_tests.ps1
```

### Verified Test Matrix (`12 / 12` Passing)

| Suite | Check | What It Verifies | Status |
| :--- | :--- | :--- | :---: |
| **[`test_audio_and_assets.py`](./tests/test_audio_and_assets.py)** | `test_v9_wav_format_and_mastering` | `48kHz`, `16-bit`, stereo PCM, `6.80s`, `<= 0.75` peak headroom, zero DC offset, silent tail | Passed |
| **[`test_audio_and_assets.py`](./tests/test_audio_and_assets.py)** | `test_vector_geometry_and_splash_sync` | `72`-node arch geometry parity across `logo-geometry.json`, `logo.svg`, `splash.html`, and `AntigravitySplash.cs` | Passed |
| **[`test_audio_and_assets.py`](./tests/test_audio_and_assets.py)** | `test_exported_media_artifacts_present_and_valid` | Valid binary headers & non-empty payloads for `anti-intro-1080p.mp4`, `preview.gif`, and `banner.png` | Passed |
| **[`test_license_and_hygiene.py`](./tests/test_license_and_hygiene.py)** | `test_mit_license_present_and_valid` | Valid `MIT License` copyright & permission grant | Passed |
| **[`test_license_and_hygiene.py`](./tests/test_license_and_hygiene.py)** | `test_third_party_notices_present` | Edge WebView2, Google Antigravity, and dev-tool attributions | Passed |
| **[`test_license_and_hygiene.py`](./tests/test_license_and_hygiene.py)** | `test_config_schema_valid` | `config.example.json` & `launcher/config.json` defaults (`enabled`, `display`, `maxDurationMs`) | Passed |
| **[`test_license_and_hygiene.py`](./tests/test_license_and_hygiene.py)** | `test_gitignore_present_and_no_scratch_junk` | Clean repo tree with no temporary/scratch artifacts tracked | Passed |
| **[`test_license_and_hygiene.py`](./tests/test_license_and_hygiene.py)** | `test_no_hardcoded_personal_paths_or_secrets` | Zero leaked tokens, credentials, or machine-specific paths | Passed |
| **[`Launcher.Tests.ps1`](./tests/Launcher.Tests.ps1)** | `ships valid MIT LICENSE and THIRD-PARTY-NOTICES.md` | Pester check for license & third-party compliance files | Passed |
| **[`Launcher.Tests.ps1`](./tests/Launcher.Tests.ps1)** | `parses all PowerShell scripts with zero syntax errors` | PowerShell AST parser validation across every `.ps1` script | Passed |
| **[`Launcher.Tests.ps1`](./tests/Launcher.Tests.ps1)** | `compiles AntigravitySplash.cs cleanly to a temporary binary via csc.exe` | Fresh `.NET 4` `csc.exe` build from `launcher/AntigravitySplash.cs` | Passed |
| **[`Launcher.Tests.ps1`](./tests/Launcher.Tests.ps1)** | `executes sandboxed install and full uninstall rollback without mutating real system` | Full sandbox `install.ps1` -> `.lnk` wrap -> `uninstall.ps1 -RemoveFiles` rollback | Passed |

---

## Uninstall & Rollback

Restore all original Antigravity shortcuts, remove the logon sync task, and optionally delete `%LOCALAPPDATA%\AntigravityIntro\` in one command:

```powershell
powershell -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\AntigravityIntro\uninstall.ps1" -RemoveFiles
```

---

## License & Attributions

- Released under the **[MIT License](./LICENSE)** © 2026 [doducanhkhoi-ops](https://github.com/doducanhkhoi-ops).
- See **[`THIRD-PARTY-NOTICES.md`](./THIRD-PARTY-NOTICES.md)** for Windows Edge WebView2 system runtime details, optional dev-tool licenses, and Google Antigravity brand attribution.
