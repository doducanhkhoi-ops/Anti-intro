# Third-Party Notices & Attributions

`Anti-intro` is distributed under the **MIT License** (see [`LICENSE`](./LICENSE)).
The project relies on system-installed Windows components and optional developer build tools rather than redistributing proprietary runtimes inside this repository.

## 1. Runtime Interfaces (System-Provided on Windows)

- **Microsoft Edge WebView2 Runtime (`EmbeddedBrowserWebView.dll`)**
  - Located dynamically at runtime from the host machine's Evergreen WebView2 installation via Windows Registry (`HKLM`/`HKCU` EdgeUpdate keys).
  - Copyright © Microsoft Corporation. Governed by Microsoft Edge WebView2 Runtime terms on the user's system; **no Microsoft runtime DLLs are bundled or redistributed in this repository**.
- **Windows .NET Framework 4.x & Win32 / `winmm.dll`**
  - Built against standard Windows `System.Windows.Forms`, `System.Drawing`, `System.Web.Extensions`, and Win32 GDI/Audio (`winmm.dll`) system APIs.

## 2. Brand & Product Disclaimer

- **Google Antigravity** and its brand marks belong to **Google LLC**.
- `Anti-intro` is an independent community customization and non-invasive external launcher splash experience. It **does not modify, patch, repackage, or distribute** `Antigravity.exe`, `app.asar`, or the Antigravity CLI (`agy`).

## 3. Optional Build & Verification Tooling (Development Only)

Used only locally or in CI to regenerate assets/video or run automated tests (not required at runtime):

- **NumPy** (BSD-3-Clause License) — DSP audio synthesis in [`scripts/build_audio_v9.py`](./scripts/build_audio_v9.py) & audio QA tests.
- **Pillow** (HPND License) — Optional logo contour extraction in [`scripts/build_logo_assets.py`](./scripts/build_logo_assets.py).
- **Playwright Chromium Headless Shell & FFmpeg** — Deterministic 1080p60 video/GIF export in [`scripts/render_video.mjs`](./scripts/render_video.mjs) (FFmpeg binaries follow LGPL/GPL per upstream Playwright build; only used during media export).
- **Pester** (Apache-2.0 License) — PowerShell test framework used in [`tests/Launcher.Tests.ps1`](./tests/Launcher.Tests.ps1).
