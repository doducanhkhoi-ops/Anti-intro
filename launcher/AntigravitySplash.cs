using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

namespace AntigravityIntro {
    static class Program {
        // ---- Win32 P/Invoke ----
        [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr dpiContext);
        [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
        [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndAfter, int X, int Y, int cx, int cy, uint uFlags);
        [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr hWnd);
        [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr hWnd, int nCmd);
        [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hWnd);
        [DllImport("user32.dll")] static extern bool IsIconic(IntPtr hWnd);
        [DllImport("user32.dll")] static extern int GetWindowTextLength(IntPtr hWnd);
        [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
        [DllImport("user32.dll")] static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);
        [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr hWnd, int nIndex);
        [DllImport("user32.dll")] static extern int SetWindowLong(IntPtr hWnd, int nIndex, int dwNewLong);
        [DllImport("user32.dll")] static extern bool SetLayeredWindowAttributes(IntPtr hwnd, uint crKey, byte bAlpha, uint dwFlags);
        [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern IntPtr LoadLibrary(string lpFileName);
        [DllImport("kernel32.dll", CharSet = CharSet.Ansi)] static extern IntPtr GetProcAddress(IntPtr hModule, string procName);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern bool SetDllDirectory(string lpPathName);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern bool QueryFullProcessImageName(IntPtr hProcess, uint dwFlags, StringBuilder lpExeName, ref int lpdwSize);
        [DllImport("ole32.dll")] static extern void CoTaskMemFree(IntPtr ptr);

        delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);

        static readonly IntPtr HWND_TOPMOST = new IntPtr(-1);
        const uint SWP_NOSIZE = 0x0001, SWP_NOMOVE = 0x0002, SWP_NOACTIVATE = 0x0010, SWP_SHOWWINDOW = 0x0040;
        const int GWL_EXSTYLE = -20;
        const int WS_EX_TRANSPARENT = 0x00000020;
        const int WS_EX_TOOLWINDOW = 0x00000080;
        const int WS_EX_LAYERED = 0x00080000;
        const int WS_EX_NOACTIVATE = 0x08000000;
        const uint LWA_ALPHA = 0x02;

        [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
        [StructLayout(LayoutKind.Sequential)] public struct WvColor { public byte A, R, G, B; }

        // ---- Direct winmm WaveOut PCM player (0ms startup jitter, smooth volume fade) ----
        class WaveOutPlayer : IDisposable {
            [StructLayout(LayoutKind.Sequential)]
            struct WAVEFORMATEX {
                public ushort wFormatTag, nChannels;
                public uint nSamplesPerSec, nAvgBytesPerSec;
                public ushort nBlockAlign, wBitsPerSample, cbSize;
            }
            [StructLayout(LayoutKind.Sequential)]
            struct WAVEHDR {
                public IntPtr lpData;
                public uint dwBufferLength, dwBytesRecorded;
                public IntPtr dwUser;
                public uint dwFlags, dwLoops;
                public IntPtr lpNext, reserved;
            }
            [DllImport("winmm.dll")] static extern int waveOutOpen(out IntPtr phwo, int uDeviceID, ref WAVEFORMATEX pwfx, IntPtr dwCallback, IntPtr dwInstance, uint fdwOpen);
            [DllImport("winmm.dll")] static extern int waveOutPrepareHeader(IntPtr hwo, ref WAVEHDR pwh, int cbwh);
            [DllImport("winmm.dll")] static extern int waveOutWrite(IntPtr hwo, ref WAVEHDR pwh, int cbwh);
            [DllImport("winmm.dll")] static extern int waveOutUnprepareHeader(IntPtr hwo, ref WAVEHDR pwh, int cbwh);
            [DllImport("winmm.dll")] static extern int waveOutReset(IntPtr hwo);
            [DllImport("winmm.dll")] static extern int waveOutClose(IntPtr hwo);
            [DllImport("winmm.dll")] static extern int waveOutSetVolume(IntPtr hwo, uint dwVolume);

            IntPtr _hwo = IntPtr.Zero;
            WAVEHDR _hdr;
            GCHandle _pcmPin;
            bool _prepared;
            public int DurationMs { get; private set; }
            public bool IsPlaying { get; private set; }

            public bool Load(string wavPath) {
                try {
                    if (!File.Exists(wavPath)) return false;
                    byte[] raw = File.ReadAllBytes(wavPath);
                    if (raw.Length < 44 || Encoding.ASCII.GetString(raw, 0, 4) != "RIFF" || Encoding.ASCII.GetString(raw, 8, 4) != "WAVE") return false;
                    WAVEFORMATEX fmt = new WAVEFORMATEX();
                    int pos = 12, dataOff = -1, dataLen = 0;
                    while (pos + 8 <= raw.Length) {
                        string cid = Encoding.ASCII.GetString(raw, pos, 4);
                        int csz = BitConverter.ToInt32(raw, pos + 4);
                        pos += 8;
                        if (pos + csz > raw.Length) break;
                        if (cid == "fmt " && csz >= 16) {
                            fmt.wFormatTag = BitConverter.ToUInt16(raw, pos);
                            fmt.nChannels = BitConverter.ToUInt16(raw, pos + 2);
                            fmt.nSamplesPerSec = BitConverter.ToUInt32(raw, pos + 4);
                            fmt.nAvgBytesPerSec = BitConverter.ToUInt32(raw, pos + 8);
                            fmt.nBlockAlign = BitConverter.ToUInt16(raw, pos + 12);
                            fmt.wBitsPerSample = BitConverter.ToUInt16(raw, pos + 14);
                        } else if (cid == "data") {
                            dataOff = pos; dataLen = csz;
                            break;
                        }
                        pos += csz + (csz & 1);
                    }
                    if (dataOff < 0 || dataLen <= 0 || fmt.nAvgBytesPerSec == 0) return false;
                    byte[] pcm = new byte[dataLen];
                    Buffer.BlockCopy(raw, dataOff, pcm, 0, dataLen);
                    DurationMs = (int)((double)dataLen * 1000.0 / fmt.nAvgBytesPerSec);
                    if (waveOutOpen(out _hwo, -1, ref fmt, IntPtr.Zero, IntPtr.Zero, 0) != 0) return false;
                    _pcmPin = GCHandle.Alloc(pcm, GCHandleType.Pinned);
                    _hdr = new WAVEHDR { lpData = _pcmPin.AddrOfPinnedObject(), dwBufferLength = (uint)pcm.Length };
                    if (waveOutPrepareHeader(_hwo, ref _hdr, Marshal.SizeOf(typeof(WAVEHDR))) != 0) return false;
                    _prepared = true;
                    SetVolume(0.92);
                    return true;
                } catch { return false; }
            }

            public void Play() {
                if (_hwo == IntPtr.Zero || !_prepared) return;
                if (waveOutWrite(_hwo, ref _hdr, Marshal.SizeOf(typeof(WAVEHDR))) == 0) IsPlaying = true;
            }

            public void SetVolume(double vol01) {
                if (_hwo == IntPtr.Zero) return;
                double v = Math.Max(0.0, Math.Min(1.0, vol01));
                uint ch = (uint)Math.Round(v * 0xFFFF);
                waveOutSetVolume(_hwo, ch | (ch << 16));
            }

            public void Dispose() {
                IsPlaying = false;
                if (_hwo != IntPtr.Zero) {
                    try { waveOutReset(_hwo); } catch {}
                    if (_prepared) { try { waveOutUnprepareHeader(_hwo, ref _hdr, Marshal.SizeOf(typeof(WAVEHDR))); } catch {} _prepared = false; }
                    try { waveOutClose(_hwo); } catch {}
                    _hwo = IntPtr.Zero;
                }
                if (_pcmPin.IsAllocated) _pcmPin.Free();
            }
        }

        // ---- Embedded Edge WebView2 COM bindings (vtable-verified) ----
        [UnmanagedFunctionPointer(CallingConvention.StdCall, CharSet = CharSet.Unicode)]
        delegate int CreateEnvInternalDel([MarshalAs(UnmanagedType.Bool)] bool checkReg, int runtimeType, string userDataFolder, IntPtr envOptions, IntPtr handler);
        [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int PutBoolDel(IntPtr pThis, [MarshalAs(UnmanagedType.Bool)] bool val);
        [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int PutBoundsDel(IntPtr pThis, ref RECT rect);
        [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int GetPtrDel(IntPtr pThis, out IntPtr ptr);
        [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int CloseWvDel(IntPtr pThis);
        [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int PutColorDel(IntPtr pThis, WvColor bgra);
        [UnmanagedFunctionPointer(CallingConvention.StdCall, CharSet = CharSet.Unicode)] delegate int NavigateDel(IntPtr pThis, string uri);
        [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int AddEventDel(IntPtr pThis, IntPtr handler, out long token);
        [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int GetStrDel(IntPtr pThis, out IntPtr wstr);

        [ComImport, Guid("B96D755E-0319-4E92-A296-23436F46A1FC"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface ICoreWebView2Environment { [PreserveSig] int CreateCoreWebView2Controller(IntPtr parentWindow, IntPtr handler); }
        [ComImport, Guid("4E8A3389-C9D8-4BD2-B6B5-124FEE6CC14D"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface ICreateEnvHandler { [PreserveSig] int Invoke(int hr, [MarshalAs(UnmanagedType.Interface)] ICoreWebView2Environment env); }
        [ComImport, Guid("6C4819F3-C9B7-4260-8127-C9F5BDE7F68C"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface ICreateCtrlHandler { [PreserveSig] int Invoke(int hr, IntPtr ctrl); }
        [ComImport, Guid("57213F19-00E6-49FA-8E07-898EA01ECBD2"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IWebMsgHandler { [PreserveSig] int Invoke(IntPtr sender, IntPtr args); }

        class EnvHandler : ICreateEnvHandler { public Action<int, ICoreWebView2Environment> Cb; public int Invoke(int hr, ICoreWebView2Environment e) { Cb(hr, e); return 0; } }
        class CtrlHandler : ICreateCtrlHandler { public Action<int, IntPtr> Cb; public int Invoke(int hr, IntPtr c) { Cb(hr, c); return 0; } }
        class MsgHandler : IWebMsgHandler {
            public Action<string> Cb;
            public int Invoke(IntPtr sender, IntPtr args) {
                IntPtr pw;
                int hr = Slot<GetStrDel>(args, 5)(args, out pw);
                string s = (hr == 0 && pw != IntPtr.Zero) ? Marshal.PtrToStringUni(pw) : null;
                if (pw != IntPtr.Zero) CoTaskMemFree(pw);
                Cb(s);
                return 0;
            }
        }

        static T Slot<T>(IntPtr comPtr, int index) {
            IntPtr vtbl = Marshal.ReadIntPtr(comPtr);
            return Marshal.GetDelegateForFunctionPointer<T>(Marshal.ReadIntPtr(vtbl, index * IntPtr.Size));
        }

        static string FindEmbeddedWebViewDll() {
            string[] keys = {
                @"HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
                @"HKEY_CURRENT_USER\Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
                @"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
            };
            string baseDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), @"Microsoft\EdgeWebView\Application");
            foreach (var k in keys) {
                try {
                    var pv = Registry.GetValue(k, "pv", null) as string;
                    if (!string.IsNullOrEmpty(pv)) {
                        string dll = Path.Combine(baseDir, pv, @"EBWebView\x64\EmbeddedBrowserWebView.dll");
                        if (File.Exists(dll)) return dll;
                    }
                } catch {}
            }
            try {
                if (Directory.Exists(baseDir)) {
                    var dirs = Directory.GetDirectories(baseDir);
                    Array.Sort(dirs, StringComparer.OrdinalIgnoreCase);
                    for (int i = dirs.Length - 1; i >= 0; i--) {
                        string dll = Path.Combine(dirs[i], @"EBWebView\x64\EmbeddedBrowserWebView.dll");
                        if (File.Exists(dll)) return dll;
                    }
                }
            } catch {}
            return null;
        }

        // ---- Borderless Layered Native Form (no taskbar icon, DWM hardware alpha) ----
        class OverlayForm : Form {
            readonly bool _startClickThrough;
            public double SparkBreath { get; set; }
            public OverlayForm(Rectangle bounds, Color back, bool clickThrough) {
                _startClickThrough = clickThrough;
                AutoScaleMode = AutoScaleMode.None;
                DoubleBuffered = true;
                FormBorderStyle = FormBorderStyle.None;
                StartPosition = FormStartPosition.Manual;
                Bounds = bounds;
                BackColor = back;
                ShowInTaskbar = false;
                TopMost = true;
                KeyPreview = true;
            }
            protected override void OnPaint(PaintEventArgs e) {
                base.OnPaint(e);
                if (SparkBreath <= 0.01) return;
                float cx = ClientSize.Width * 0.5f, cy = ClientSize.Height * 0.5f;
                float r = 28f;
                using (var path = new GraphicsPath()) {
                    path.AddEllipse(cx - r, cy - r, r * 2f, r * 2f);
                    using (var pgb = new PathGradientBrush(path)) {
                        int a = Math.Max(0, Math.Min(255, (int)(SparkBreath * 145)));
                        pgb.CenterColor = Color.FromArgb(a, 185, 226, 255);
                        pgb.SurroundColors = new[] { Color.FromArgb(0, 74, 158, 255) };
                        e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                        e.Graphics.FillEllipse(pgb, cx - r, cy - r, r * 2f, r * 2f);
                    }
                }
                int ca = Math.Max(0, Math.Min(255, (int)(SparkBreath * 220)));
                using (var b = new SolidBrush(Color.FromArgb(ca, 240, 248, 255))) {
                    e.Graphics.FillEllipse(b, cx - 1.6f, cy - 1.6f, 3.2f, 3.2f);
                }
            }
            protected override bool ShowWithoutActivation { get { return _startClickThrough; } }
            protected override CreateParams CreateParams {
                get {
                    var cp = base.CreateParams;
                    cp.ExStyle |= WS_EX_TOOLWINDOW | WS_EX_LAYERED;
                    if (_startClickThrough) cp.ExStyle |= WS_EX_TRANSPARENT | WS_EX_NOACTIVATE;
                    return cp;
                }
            }
            public void SetAlpha(byte alpha) {
                if (!IsDisposed && IsHandleCreated) SetLayeredWindowAttributes(Handle, 0, alpha, LWA_ALPHA);
            }
            public void StripLayeredForGpuChild() {
                if (!IsDisposed && IsHandleCreated) {
                    int ex = GetWindowLong(Handle, GWL_EXSTYLE);
                    SetWindowLong(Handle, GWL_EXSTYLE, ex & ~WS_EX_LAYERED);
                }
            }
        }

        // ---- Process & Window Helpers ----
        static string GetProcessPathSafe(Process p) {
            try {
                var sb = new StringBuilder(1024);
                int sz = sb.Capacity;
                if (QueryFullProcessImageName(p.Handle, 0, sb, ref sz)) return Path.GetFullPath(sb.ToString()).ToLowerInvariant();
            } catch {}
            return null;
        }

        static IntPtr FindVisibleTargetWindow(string normExe) {
            var pids = new HashSet<uint>();
            foreach (var p in Process.GetProcesses()) {
                try {
                    string exe = GetProcessPathSafe(p);
                    if (exe == normExe) pids.Add((uint)p.Id);
                } catch {} finally { p.Dispose(); }
            }
            if (pids.Count == 0) return IntPtr.Zero;

            IntPtr found = IntPtr.Zero;
            EnumWindows((h, lp) => {
                uint pid;
                GetWindowThreadProcessId(h, out pid);
                if (!pids.Contains(pid)) return true;
                if (!IsWindowVisible(h)) return true;
                if (GetWindowTextLength(h) <= 0) return true;
                RECT r;
                if (IsIconic(h) || (GetWindowRect(h, out r) && (r.Right - r.Left) >= 320 && (r.Bottom - r.Top) >= 200)) {
                    found = h;
                    return false;
                }
                return true;
            }, IntPtr.Zero);
            return found;
        }

        static void LaunchTarget(string exe, string args, string workDir) {
            try {
                var psi = new ProcessStartInfo {
                    FileName = exe,
                    Arguments = args ?? "",
                    WorkingDirectory = !string.IsNullOrEmpty(workDir) && Directory.Exists(workDir) ? workDir : Path.GetDirectoryName(exe),
                    UseShellExecute = true
                };
                Process.Start(psi);
            } catch {}
        }

        static string _logPath = Path.Combine(Path.GetTempPath(), "antigravity-intro-last.log");
        static void Log(string msg) {
            try { File.AppendAllText(_logPath, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff") + " " + msg + Environment.NewLine, Encoding.UTF8); } catch {}
        }

        [STAThread]
        static void Main(string[] cli) {
            try { if (!SetProcessDpiAwarenessContext(new IntPtr(-4))) SetProcessDPIAware(); } catch { try { SetProcessDPIAware(); } catch {} }

            string introDir = AppDomain.CurrentDomain.BaseDirectory;
            string targetId = (cli != null && cli.Length >= 1 && !string.IsNullOrEmpty(cli[0])) ? cli[0] : "default";
            string forwardArgs = null;
            if (cli != null && cli.Length > 1) {
                var list = new List<string>();
                for (int i = 1; i < cli.Length; i++) list.Add(cli[i].Contains(" ") ? "\"" + cli[i] + "\"" : cli[i]);
                forwardArgs = string.Join(" ", list);
            }

            // Read config.json & targets.json
            bool enabled = true, muted = false;
            string display = "primary", defaultArgs = "--remote-debugging-port=0";
            int maxDurationMs = 8500;
            var js = new JavaScriptSerializer();
            try {
                string cfgFile = Path.Combine(introDir, "config.json");
                if (File.Exists(cfgFile)) {
                    var cfg = js.Deserialize<Dictionary<string, object>>(File.ReadAllText(cfgFile, Encoding.UTF8));
                    if (cfg != null) {
                        if (cfg.ContainsKey("enabled")) enabled = Convert.ToBoolean(cfg["enabled"]);
                        if (cfg.ContainsKey("muted")) muted = Convert.ToBoolean(cfg["muted"]);
                        if (cfg.ContainsKey("display")) display = Convert.ToString(cfg["display"]);
                        if (cfg.ContainsKey("maxDurationMs")) maxDurationMs = Convert.ToInt32(cfg["maxDurationMs"]);
                        if (cfg.ContainsKey("antigravityArgs")) defaultArgs = Convert.ToString(cfg["antigravityArgs"]);
                    }
                }
            } catch {}

            string agyExe = null, workDir = null;
            try {
                string mapFile = Path.Combine(introDir, "targets.json");
                if (File.Exists(mapFile)) {
                    var map = js.Deserialize<Dictionary<string, object>>(File.ReadAllText(mapFile, Encoding.UTF8));
                    object entryObj = null;
                    if (map != null && !map.TryGetValue(targetId, out entryObj)) map.TryGetValue("default", out entryObj);
                    var entry = entryObj as Dictionary<string, object>;
                    if (entry != null) {
                        if (entry.ContainsKey("exe")) agyExe = Convert.ToString(entry["exe"]);
                        if (entry.ContainsKey("args")) defaultArgs = Convert.ToString(entry["args"]);
                        if (entry.ContainsKey("workDir")) workDir = Convert.ToString(entry["workDir"]);
                    }
                }
            } catch {}

            if (string.IsNullOrEmpty(agyExe) || !File.Exists(agyExe)) {
                string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                string[] cands = {
                    Path.Combine(local, @"Programs\antigravity\Antigravity.exe"),
                    Path.Combine(local, @"Programs\Antigravity\Antigravity.exe"),
                    Path.Combine(local, @"Programs\Antigravity IDE\Antigravity IDE.exe")
                };
                foreach (var c in cands) { if (File.Exists(c)) { agyExe = c; break; } }
            }
            if (string.IsNullOrEmpty(agyExe) || !File.Exists(agyExe)) { Log("ABORT: exe not found"); return; }
            if (string.IsNullOrEmpty(workDir) || !Directory.Exists(workDir)) workDir = Path.GetDirectoryName(agyExe);

            string launchArgs = !string.IsNullOrEmpty(forwardArgs) ? forwardArgs : defaultArgs;
            string normExe = Path.GetFullPath(agyExe).ToLowerInvariant();
            bool hasVisible = FindVisibleTargetWindow(normExe) != IntPtr.Zero;

            if (hasVisible || !enabled) {
                try { File.WriteAllText(_logPath, "", Encoding.UTF8); } catch {}
                Log(string.Format("[{0}] exe={1} enabled={2} hasVisibleWindow={3}", targetId, agyExe, enabled, hasVisible));
                Log("SKIP_SPLASH -> focus/forward target app");
                LaunchTarget(agyExe, launchArgs, workDir);
                return;
            }

            // Prevent stacked splashes on rapid double-click (never clobber primary log or spawn duplicate IDE)
            bool createdNew;
            using (var mtx = new Mutex(true, @"Local\AntigravityIntroSplashLock", out createdNew)) {
                if (!createdNew) {
                    Log("ALREADY_ACTIVE -> ignore duplicate click");
                    if (!string.IsNullOrEmpty(forwardArgs)) LaunchTarget(agyExe, launchArgs, workDir);
                    return;
                }
                try { File.WriteAllText(_logPath, "", Encoding.UTF8); } catch {}
                Log(string.Format("[{0}] exe={1} enabled={2} hasVisibleWindow={3}", targetId, agyExe, enabled, hasVisible));

                string splashHtml = Path.Combine(introDir, "splash.html");
                string wavPath = Path.Combine(introDir, "intro-sfx-v9.wav");
                if (!File.Exists(wavPath)) wavPath = Path.Combine(introDir, "intro-sfx.wav");
                if (!File.Exists(wavPath)) wavPath = Path.Combine(introDir, "intro-sfx-v5.wav");
                if (!File.Exists(wavPath)) wavPath = Path.Combine(introDir, "intro-sfx-v4.wav");
                string wvDll = FindEmbeddedWebViewDll();

                if (!File.Exists(splashHtml) || string.IsNullOrEmpty(wvDll)) {
                    Log("FALLBACK: missing splash.html or EmbeddedBrowserWebView.dll -> launch direct");
                    LaunchTarget(agyExe, launchArgs, workDir);
                    return;
                }

                Screen targetScreen = null;
                foreach (var sc in Screen.AllScreens) {
                    if (display == "secondary" && !sc.Primary) { targetScreen = sc; break; }
                    if (display != "secondary" && sc.Primary) { targetScreen = sc; break; }
                }
                if (targetScreen == null) targetScreen = Screen.PrimaryScreen;
                Rectangle bounds = targetScreen.Bounds;

                Application.EnableVisualStyles();
                var splashForm = new OverlayForm(bounds, Color.Black, false);
                splashForm.Show();
                splashForm.SetAlpha(0);
                SetWindowPos(splashForm.Handle, HWND_TOPMOST, bounds.X, bounds.Y, bounds.Width, bounds.Height, SWP_NOACTIVATE | SWP_SHOWWINDOW);

                // Spawn target app immediately underneath while screen dims & WebView2 warms up
                bool targetLaunched = true;
                LaunchTarget(agyExe, launchArgs, workDir);
                Log("SPAWN_TARGET_UNDERNEATH at 0ms");

                // Audio setup
                var audio = new WaveOutPlayer();
                bool audioLoaded = !muted && audio.Load(wavPath);
                var audioSw = new Stopwatch();
                var bootSw = Stopwatch.StartNew();

                // Keep references alive through full lifetime
                IntPtr wvCtrl = IntPtr.Zero, wvCore = IntPtr.Zero;
                EnvHandler envH = null;
                CtrlHandler ctrlH = null;
                MsgHandler msgH = null;
                bool transitioning = false;
                bool sparkActive = true;
                OverlayForm fadeForm = null;

                System.Windows.Forms.Timer zWatchTimer = new System.Windows.Forms.Timer { Interval = 45 };
                System.Windows.Forms.Timer fadeInTimer = new System.Windows.Forms.Timer { Interval = 12 };
                System.Windows.Forms.Timer sparkTimer = new System.Windows.Forms.Timer { Interval = 24 };
                System.Windows.Forms.Timer safetyTimer = new System.Windows.Forms.Timer { Interval = Math.Max(9500, maxDurationMs + 2500) };

                sparkTimer.Tick += (ss, se) => {
                    if (!sparkActive || transitioning || splashForm.IsDisposed) { sparkTimer.Stop(); return; }
                    double s = bootSw.ElapsedMilliseconds / 1000.0;
                    double env = Math.Min(1.0, Math.Max(0.0, (s - 0.10) / 0.45));
                    splashForm.SparkBreath = env * (0.55 + 0.45 * Math.Sin(s * 3.8));
                    splashForm.Invalidate();
                };
                sparkTimer.Start();

                Action releaseWebView = () => {
                    sparkActive = false; sparkTimer.Stop();
                    zWatchTimer.Stop();
                    if (wvCtrl != IntPtr.Zero) {
                        try { Slot<CloseWvDel>(wvCtrl, 24)(wvCtrl); } catch {}
                        try { Marshal.Release(wvCtrl); } catch {}
                        wvCtrl = IntPtr.Zero;
                    }
                    if (wvCore != IntPtr.Zero) { try { Marshal.Release(wvCore); } catch {} wvCore = IntPtr.Zero; }
                    if (!splashForm.IsDisposed) { splashForm.Hide(); splashForm.Dispose(); }
                };

                Action startAudioFadeOutAndExit = () => {
                    // Smooth 320ms volume fade if audio was cut early; otherwise let dreamy v5 tail finish cleanly!
                    long remainingMs = audioLoaded && audio.IsPlaying ? Math.Max(0, audio.DurationMs - audioSw.ElapsedMilliseconds) : 0;
                    if (remainingMs <= 50) {
                        audio.Dispose();
                        Log("EXIT_CLEAN totalMs=" + bootSw.ElapsedMilliseconds);
                        Application.ExitThread();
                        return;
                    }
                    var tailTimer = new System.Windows.Forms.Timer { Interval = 30 };
                    tailTimer.Tick += (ts, te) => {
                        if (!audio.IsPlaying || audioSw.ElapsedMilliseconds >= audio.DurationMs + 60) {
                            tailTimer.Stop(); tailTimer.Dispose();
                            audio.Dispose();
                            Log("EXIT_CLEAN totalMs=" + bootSw.ElapsedMilliseconds);
                            Application.ExitThread();
                        }
                    };
                    tailTimer.Start();
                };

                Action<bool> beginDissolve = (bool earlySkip) => {
                    if (transitioning) return;
                    transitioning = true;
                    safetyTimer.Stop();
                    zWatchTimer.Stop();

                    // Click-through & non-activating FROM BIRTH -> Show() + SetAlpha(255) commits solid opaque #F8FBFF immediately (0ms dip, zero double-flash!)
                    Color veilColor = earlySkip ? Color.Black : Color.FromArgb(248, 251, 255);
                    fadeForm = new OverlayForm(bounds, veilColor, true);
                    fadeForm.Show();
                    fadeForm.SetAlpha(255);
                    SetWindowPos(fadeForm.Handle, HWND_TOPMOST, bounds.X, bounds.Y, bounds.Width, bounds.Height, SWP_NOACTIVATE | SWP_SHOWWINDOW);
                    fadeForm.Refresh();

                    // Hold WebView2 (#F8FBFF) for ~35ms (2 DWM frames) behind fadeForm so DWM never drops a frame while tearing down WebView2!
                    var handoffTimer = new System.Windows.Forms.Timer { Interval = 35 };
                    handoffTimer.Tick += (hs, he) => {
                        handoffTimer.Stop(); handoffTimer.Dispose();
                        releaseWebView();
                    };
                    handoffTimer.Start();

                    if (!targetLaunched) { targetLaunched = true; LaunchTarget(agyExe, launchArgs, workDir); }

                    var waitSw = Stopwatch.StartNew();
                    int waitMaxMs = earlySkip ? 300 : 2600;
                    var readyPoll = new System.Windows.Forms.Timer { Interval = 35 };
                    bool windowSeen = false;
                    long seenAt = 0;

                    readyPoll.Tick += (rs, re) => {
                        IntPtr agyHwnd = FindVisibleTargetWindow(normExe);
                        if (!windowSeen && agyHwnd != IntPtr.Zero) {
                            windowSeen = true;
                            seenAt = waitSw.ElapsedMilliseconds;
                            Log("ANTIGRAVITY_READY_UNDER_VEIL at +" + bootSw.ElapsedMilliseconds + "ms hwnd=" + agyHwnd);
                        }
                        // Hold steady luminous veil briefly while Antigravity finishes painting underneath, then dissolve smoothly once!
                        bool okToReveal = earlySkip || (waitSw.ElapsedMilliseconds >= 160 && windowSeen && (waitSw.ElapsedMilliseconds - seenAt >= 200)) || waitSw.ElapsedMilliseconds >= waitMaxMs;
                        if (!okToReveal) return;

                        readyPoll.Stop(); readyPoll.Dispose();

                        if (agyHwnd != IntPtr.Zero) {
                            if (IsIconic(agyHwnd)) ShowWindow(agyHwnd, 9);
                            SetForegroundWindow(agyHwnd);
                            SetWindowPos(fadeForm.Handle, HWND_TOPMOST, bounds.X, bounds.Y, bounds.Width, bounds.Height, SWP_NOACTIVATE);
                        }

                        // Animate white veil -> crystal clear ("trang xong ro dan lai") + smooth audio fade if skipped!
                        int fadeMs = earlySkip ? 320 : 1020;
                        var dissSw = Stopwatch.StartNew();
                        var dissTimer = new System.Windows.Forms.Timer { Interval = 8 };
                        dissTimer.Tick += (ds, de) => {
                            double p = Math.Min(1.0, (double)dissSw.ElapsedMilliseconds / fadeMs);
                            // Perceptual gamma ease: bright pearl-white gently breathes away to reveal real IDE cleanly!
                            double curve = Math.Pow(1.0 - p, 2.15);
                            byte a = (byte)Math.Max(0, Math.Min(255, (int)Math.Round(255.0 * curve)));
                            fadeForm.SetAlpha(a);
                            if (earlySkip && audioLoaded) audio.SetVolume(0.92 * (1.0 - p));

                            if (p >= 1.0) {
                                dissTimer.Stop(); dissTimer.Dispose();
                                fadeForm.Hide(); fadeForm.Dispose();
                                if (earlySkip) {
                                    audio.Dispose();
                                    Log("EXIT_SKIP totalMs=" + bootSw.ElapsedMilliseconds);
                                    Application.ExitThread();
                                } else {
                                    startAudioFadeOutAndExit();
                                }
                            }
                        };
                        dissTimer.Start();
                    };
                    readyPoll.Start();
                };

                // Allow Esc / Space on host Form too
                splashForm.KeyDown += (s, e) => {
                    if (e.KeyCode == Keys.Escape || e.KeyCode == Keys.Space || e.KeyCode == Keys.Enter) beginDissolve(true);
                    else if (e.KeyCode == Keys.M && audioLoaded) { muted = !muted; audio.SetVolume(muted ? 0.0 : 0.92); }
                };

                // Smoothly dip desktop -> #000000 (120ms), launch Antigravity quietly underneath, and load WebView2
                var dipSw = Stopwatch.StartNew();
                bool webViewInitialized = false;
                fadeInTimer.Tick += (fs, fe) => {
                    double p = Math.Min(1.0, (double)dipSw.ElapsedMilliseconds / 120.0);
                    splashForm.SetAlpha((byte)Math.Round(255.0 * p));
                    if (p >= 1.0) {
                        fadeInTimer.Stop(); fadeInTimer.Dispose();
                        splashForm.StripLayeredForGpuChild();
                    }
                };
                fadeInTimer.Start();

                // Keep SplashForm gently on top while Antigravity initializes underneath
                zWatchTimer.Tick += (zs, ze) => {
                    if (transitioning || splashForm.IsDisposed) return;
                    SetWindowPos(splashForm.Handle, HWND_TOPMOST, bounds.X, bounds.Y, bounds.Width, bounds.Height, SWP_NOACTIVATE);
                };
                zWatchTimer.Start();

                safetyTimer.Tick += (ss, se) => {
                    safetyTimer.Stop();
                    Log("SAFETY_TIMEOUT -> beginDissolve");
                    beginDissolve(false);
                };
                safetyTimer.Start();

                // Initialize WebView2
                SetDllDirectory(Path.GetDirectoryName(wvDll));
                IntPtr hWv = LoadLibrary(wvDll);
                IntPtr pCreateEnv = hWv != IntPtr.Zero ? GetProcAddress(hWv, "CreateWebViewEnvironmentWithOptionsInternal") : IntPtr.Zero;
                if (pCreateEnv == IntPtr.Zero) {
                    Log("FALLBACK: CreateWebViewEnvironmentWithOptionsInternal missing");
                    LaunchTarget(agyExe, launchArgs, workDir);
                    splashForm.Close();
                    return;
                }

                string userData = Path.Combine(Path.GetTempPath(), "antigravity-intro-wv2");
                Directory.CreateDirectory(userData);

                msgH = new MsgHandler {
                    Cb = msg => {
                        splashForm.BeginInvoke((Action)(() => {
                            if (msg == "STARTED") {
                                sparkActive = false; sparkTimer.Stop(); splashForm.SparkBreath = 0;
                                Log("WV2_STARTED at " + bootSw.ElapsedMilliseconds + "ms");
                                try { SetForegroundWindow(splashForm.Handle); } catch {}
                                safetyTimer.Stop();
                                safetyTimer.Interval = 5600;
                                safetyTimer.Start();
                                if (audioLoaded && !muted) { audio.Play(); audioSw.Restart(); }
                            } else if (msg == "PEAK_WHITE") {
                                Log("WV2_PEAK_WHITE at " + bootSw.ElapsedMilliseconds + "ms");
                                beginDissolve(false);
                            } else if (msg == "SKIP") {
                                Log("WV2_SKIP at " + bootSw.ElapsedMilliseconds + "ms");
                                beginDissolve(true);
                            } else if (msg == "TOGGLE_MUTE" && audioLoaded) {
                                muted = !muted; audio.SetVolume(muted ? 0.0 : 0.92);
                            }
                        }));
                    }
                };
                IntPtr pMsgH = Marshal.GetComInterfaceForObject(msgH, typeof(IWebMsgHandler));

                ctrlH = new CtrlHandler {
                    Cb = (hr, ctrl) => {
                        if (hr != 0 || ctrl == IntPtr.Zero || transitioning || splashForm.IsDisposed) {
                            Log("CTRL_FAIL hr=" + hr);
                            splashForm.BeginInvoke((Action)(() => beginDissolve(true)));
                            return;
                        }
                        wvCtrl = ctrl; Marshal.AddRef(wvCtrl);
                        Slot<PutBoolDel>(ctrl, 4)(ctrl, true);
                        RECT cr = new RECT { Left = 0, Top = 0, Right = bounds.Width, Bottom = bounds.Height };
                        Slot<PutBoundsDel>(ctrl, 6)(ctrl, ref cr);

                        IntPtr ctrl2;
                        Guid iidCtrl2 = new Guid("C979903E-D4CA-4228-92EB-47EE3FA96EAB");
                        if (Marshal.QueryInterface(ctrl, ref iidCtrl2, out ctrl2) == 0 && ctrl2 != IntPtr.Zero) {
                            Slot<PutColorDel>(ctrl2, 27)(ctrl2, new WvColor { A = 255, R = 0, G = 0, B = 0 });
                            Marshal.Release(ctrl2);
                        }

                        if (Slot<GetPtrDel>(ctrl, 25)(ctrl, out wvCore) == 0 && wvCore != IntPtr.Zero) {
                            IntPtr settings;
                            if (Slot<GetPtrDel>(wvCore, 3)(wvCore, out settings) == 0 && settings != IntPtr.Zero) {
                                Slot<PutBoolDel>(settings, 10)(settings, false); // IsStatusBarEnabled
                                Slot<PutBoolDel>(settings, 12)(settings, false); // AreDevToolsEnabled
                                Slot<PutBoolDel>(settings, 14)(settings, false); // AreDefaultContextMenusEnabled
                                Slot<PutBoolDel>(settings, 18)(settings, false); // IsZoomControlEnabled
                                Slot<PutBoolDel>(settings, 20)(settings, false); // IsBuiltInErrorPageEnabled
                                Marshal.Release(settings);
                            }
                            long tok;
                            Slot<AddEventDel>(wvCore, 34)(wvCore, pMsgH, out tok);
                            string uri = new Uri(splashHtml).AbsoluteUri + "?startup=1&extAudio=1&muted=" + (muted ? "1" : "0") + "&maxMs=" + maxDurationMs;
                            Slot<NavigateDel>(wvCore, 5)(wvCore, uri);
                            webViewInitialized = true;
                            Log("WV2_NAVIGATED at " + bootSw.ElapsedMilliseconds + "ms");
                        }
                    }
                };
                IntPtr pCtrlH = Marshal.GetComInterfaceForObject(ctrlH, typeof(ICreateCtrlHandler));

                envH = new EnvHandler {
                    Cb = (hr, env) => {
                        if (hr != 0 || env == null || transitioning || splashForm.IsDisposed) {
                            Log("ENV_FAIL hr=" + hr);
                            splashForm.BeginInvoke((Action)(() => beginDissolve(true)));
                            return;
                        }
                        env.CreateCoreWebView2Controller(splashForm.Handle, pCtrlH);
                    }
                };
                IntPtr pEnvH = Marshal.GetComInterfaceForObject(envH, typeof(ICreateEnvHandler));

                var createEnv = Marshal.GetDelegateForFunctionPointer<CreateEnvInternalDel>(pCreateEnv);
                int hrEnv = createEnv(true, 0, userData, IntPtr.Zero, pEnvH);
                if (hrEnv != 0) {
                    Log("CREATE_ENV_FAIL hr=" + hrEnv);
                    LaunchTarget(agyExe, launchArgs, workDir);
                    splashForm.Close();
                    return;
                }

                Application.Run();
                GC.KeepAlive(msgH); GC.KeepAlive(ctrlH); GC.KeepAlive(envH); GC.KeepAlive(webViewInitialized);
            }
        }
    }
}
