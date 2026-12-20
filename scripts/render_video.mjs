// Deterministic 1920x1080 @ 60fps MP4 + optimized README GIF + hero banner exporter
// Uses Playwright's local chrome-headless-shell + ffmpeg (override via CHROME_PATH / FFMPEG_PATH env vars)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const OUT_MP4 = path.join(ROOT, 'assets', 'anti-intro-1080p.mp4');
const OUT_GIF = path.join(ROOT, 'assets', 'preview.gif');
const OUT_BANNER = path.join(ROOT, 'assets', 'banner.png');
const WAV_PATH = path.join(ROOT, 'assets', 'intro-sfx-v9.wav');

function findPlaywrightBinary(prefix, subPath) {
  const base = path.join(process.env.LOCALAPPDATA || '', 'ms-playwright');
  if (!fs.existsSync(base)) return '';
  const dirs = fs.readdirSync(base).filter(d => d.startsWith(prefix)).sort().reverse();
  for (const d of dirs) {
    const p = path.join(base, d, subPath);
    if (fs.existsSync(p)) return p;
  }
  return '';
}

const CHROME = process.env.CHROME_PATH ||
  findPlaywrightBinary('chromium_headless_shell-', path.join('chrome-headless-shell-win64', 'chrome-headless-shell.exe'));
const FFMPEG = process.env.FFMPEG_PATH ||
  findPlaywrightBinary('ffmpeg-', 'ffmpeg-win64.exe');

const W = 1920, H = 1080, FPS = 60, DUR = 6.80, PEAK_T = 4.82;
const TOTAL_FRAMES = Math.round(FPS * DUR); // 408 frames (matches 6.80s v9 Obsidian Luxury WAV)
const BANNER_FRAME = Math.round(FPS * 3.15); // Peak luminous monolith arch hold

function startServer() {
  return new Promise(resolve => {
    const srv = http.createServer((req, res) => {
      const f = path.join(ROOT, 'launcher', 'splash.html');
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      fs.createReadStream(f).pipe(res);
    });
    srv.listen(0, '127.0.0.1', () => resolve(srv));
  });
}

function waitJson(url, retries = 45) {
  return new Promise((res, rej) => {
    let n = 0;
    const tick = async () => {
      try { const r = await fetch(url); if (r.ok) return res(await r.json()); } catch {}
      if (++n >= retries) return rej(new Error('CDP timeout'));
      setTimeout(tick, 150);
    };
    tick();
  });
}

class CDP {
  constructor(ws) {
    this.ws = ws; this.id = 0; this.pending = new Map();
    ws.addEventListener('message', ev => {
      const m = JSON.parse(String(ev.data));
      if (m.id && this.pending.has(m.id)) {
        const { resolve, reject } = this.pending.get(m.id);
        this.pending.delete(m.id);
        m.error ? reject(new Error(JSON.stringify(m.error))) : resolve(m.result);
      }
    });
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() { this.ws.close(); }
}

function runFfmpeg(args) {
  return new Promise((resolve, reject) => {
    const ff = spawn(FFMPEG, args, { stdio: ['ignore', 'ignore', 'pipe'] });
    let err = '';
    ff.stderr.on('data', d => { err += d.toString(); });
    ff.on('exit', c => c === 0 ? resolve() : reject(new Error(`ffmpeg exited ${c}: ${err.slice(-900)}`)));
  });
}

async function main() {
  if (!fs.existsSync(CHROME)) throw new Error(`Chrome headless missing: ${CHROME}`);
  if (!fs.existsSync(FFMPEG)) throw new Error(`FFmpeg missing: ${FFMPEG}`);
  if (!fs.existsSync(WAV_PATH)) throw new Error(`Audio missing: ${WAV_PATH}`);

  const srv = await startServer();
  const port = srv.address().port;
  const dbgPort = 9455 + Math.floor(Math.random() * 350);

  const chrome = spawn(CHROME, [
    '--headless', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage',
    `--window-size=${W},${H}`,
    `--remote-debugging-port=${dbgPort}`,
    `http://127.0.0.1:${port}/?render=1`,
  ], { stdio: 'ignore' });

  let cdp = null;
  const mjpegPath = path.join(ROOT, '_frames_export.mjpeg');
  const palettePath = path.join(ROOT, '_palette.png');

  try {
    const targets = await waitJson(`http://127.0.0.1:${dbgPort}/json/list`);
    const page = targets.find(t => t.type === 'page') || targets[0];
    const ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((res, rej) => { ws.addEventListener('open', res, { once: true }); ws.addEventListener('error', rej, { once: true }); });
    cdp = new CDP(ws);
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    await cdp.send('Runtime.evaluate', { expression: 'window.dispatchEvent(new Event("resize"))' });

    for (let i = 0; i < 60; i++) {
      const r = await cdp.send('Runtime.evaluate', { expression: 'Boolean(window.__READY__)', returnByValue: true });
      if (r.result?.value) break;
      await new Promise(z => setTimeout(z, 80));
    }

    const outStream = fs.createWriteStream(mjpegPath);
    const t0 = Date.now();

    for (let i = 0; i < TOTAL_FRAMES; i++) {
      const t = i / FPS;
      if (t <= PEAK_T) {
        await cdp.send('Runtime.evaluate', { expression: `window.renderFrame(${t.toFixed(6)})` });
      } else {
        // Replicate splash.html white pearl veil dissolve onto clean #0D0E12 finish
        const expr = `(() => {
          const c = document.getElementById('c');
          const ctx = c.getContext('2d');
          const p = Math.max(0, Math.min(1, (${t.toFixed(6)} - ${PEAK_T}) / 1.05));
          const veilA = Math.pow(1 - p, 2.15);
          ctx.setTransform(1, 0, 0, 1, 0, 0);
          ctx.fillStyle = '#0D0E12';
          ctx.fillRect(0, 0, c.width, c.height);
          if (veilA > 0.004) {
            ctx.fillStyle = 'rgba(248,251,255,' + veilA + ')';
            ctx.fillRect(0, 0, c.width, c.height);
          }
        })()`;
        await cdp.send('Runtime.evaluate', { expression: expr });
      }

      if (i === BANNER_FRAME) {
        const png = await cdp.send('Page.captureScreenshot', { format: 'png' });
        fs.writeFileSync(OUT_BANNER, Buffer.from(png.data, 'base64'));
      }

      const shot = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 96 });
      const buf = Buffer.from(shot.data, 'base64');
      if (!outStream.write(buf)) await new Promise(res => outStream.once('drain', res));
      if (i % 90 === 0 || i === TOTAL_FRAMES - 1) {
        console.log(`frame ${i + 1}/${TOTAL_FRAMES} (${t.toFixed(2)}s)`);
      }
    }
    await new Promise((res, rej) => { outStream.end(res); outStream.on('error', rej); });

    console.log('Muxing 1080p60 H.264 MP4 + v9 Obsidian Luxury stereo audio...');
    await runFfmpeg([
      '-y',
      '-f', 'image2pipe', '-vcodec', 'mjpeg', '-framerate', String(FPS), '-i', mjpegPath,
      '-i', WAV_PATH,
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p',
      '-c:a', 'aac', '-b:a', '320k', '-ar', '48000',
      '-movflags', '+faststart', '-shortest',
      OUT_MP4,
    ]);

    console.log('Encoding optimized README preview GIF (640x360 @ 20fps)...');
    await runFfmpeg([
      '-y', '-t', '5.80', '-i', OUT_MP4,
      '-vf', 'fps=20,scale=640:-1:flags=lanczos,palettegen=stats_mode=diff',
      palettePath,
    ]);
    await runFfmpeg([
      '-y', '-t', '5.80', '-i', OUT_MP4, '-i', palettePath,
      '-lavfi', 'fps=20,scale=640:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3',
      '-loop', '0',
      OUT_GIF,
    ]);

    console.log(`DONE: MP4=${(fs.statSync(OUT_MP4).size / 1024).toFixed(0)}KB, GIF=${(fs.statSync(OUT_GIF).size / 1024).toFixed(0)}KB, BANNER=${(fs.statSync(OUT_BANNER).size / 1024).toFixed(0)}KB (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
  } finally {
    fs.rmSync(mjpegPath, { force: true });
    fs.rmSync(palettePath, { force: true });
    if (cdp) try { cdp.close(); } catch {}
    try { chrome.kill(); } catch {}
    srv.close();
  }
}

main().catch(e => { console.error(e); process.exit(1); });
