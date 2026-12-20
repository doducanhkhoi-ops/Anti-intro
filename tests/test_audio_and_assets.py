import json
import math
import re
import unittest
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent


class TestAudioAndAssets(unittest.TestCase):
    def test_v9_wav_format_and_mastering(self):
        wav_path = ROOT / "assets" / "intro-sfx-v9.wav"
        self.assertTrue(wav_path.exists(), f"Missing master WAV: {wav_path}")

        with wave.open(str(wav_path), "rb") as wf:
            ch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            frames = wf.getnframes()
            raw = wf.readframes(frames)

        self.assertEqual(ch, 2, "Expected stereo WAV")
        self.assertEqual(sw, 2, "Expected 16-bit PCM WAV")
        self.assertEqual(sr, 48000, "Expected 48kHz sample rate")
        dur = frames / sr
        self.assertAlmostEqual(dur, 6.80, places=2, msg="Expected 6.80s Obsidian Luxury duration")

        pcm = np.frombuffer(raw, dtype=np.int16).reshape(-1, 2).astype(np.float64) / 32767.0
        peak = float(np.max(np.abs(pcm)))
        dc_offset = float(np.max(np.abs(np.mean(pcm, axis=0))))
        rms_db = 20.0 * math.log10(max(math.sqrt(float(np.mean(pcm ** 2))), 1e-9))
        corr = float(np.corrcoef(pcm[:, 0], pcm[:, 1])[0, 1])

        self.assertLessEqual(peak, 0.75, "Headroom exceeded safe -2.5 dBFS ceiling")
        self.assertGreaterEqual(peak, 0.50, "Peak unexpectedly quiet")
        self.assertLess(dc_offset, 1e-3, "DC offset detected")
        self.assertGreater(corr, 0.10, "Negative phase correlation risk")
        self.assertLess(rms_db, -14.0)
        self.assertGreater(rms_db, -28.0)

        # Tail decay sanity check (last 80ms must settle cleanly near silence)
        tail_rms_db = 20.0 * math.log10(max(math.sqrt(float(np.mean(pcm[-int(0.08 * sr):] ** 2))), 1e-9))
        self.assertLess(tail_rms_db, -55.0, "Reverb tail does not decay smoothly to silence")

    def test_vector_geometry_and_splash_sync(self):
        vec_path = ROOT / "assets" / "antigravity-vector.json"
        svg_path = ROOT / "assets" / "antigravity-mark.svg"
        html_path = ROOT / "launcher" / "splash.html"
        cs_path = ROOT / "launcher" / "AntigravitySplash.cs"

        self.assertTrue(vec_path.exists())
        self.assertTrue(svg_path.exists())
        self.assertTrue(html_path.exists())
        self.assertTrue(cs_path.exists())

        vec = json.loads(vec_path.read_text(encoding="utf-8"))
        for key in ("closed", "outer", "inner"):
            self.assertIn(key, vec)
            self.assertGreaterEqual(len(vec[key]), 50)

        html = html_path.read_text(encoding="utf-8")
        self.assertIn('src="intro-sfx-v9.wav"', html)
        self.assertIn("window.renderFrame = renderFrame;", html)
        self.assertIn("window.__READY__ = true;", html)

        cs = cs_path.read_text(encoding="utf-8")
        self.assertIn('"intro-sfx-v9.wav"', cs)
        self.assertNotIn('WaveOutPlayer.Load("")', cs)

    def test_exported_media_artifacts_present_and_valid(self):
        mp4 = ROOT / "assets" / "anti-intro-1080p.mp4"
        gif = ROOT / "assets" / "preview.gif"
        banner = ROOT / "assets" / "banner.png"

        for p in (mp4, gif, banner):
            self.assertTrue(p.exists(), f"Missing exported media asset: {p}")
            self.assertGreater(p.stat().st_size, 10_000, f"Asset suspiciously small: {p}")

        self.assertEqual(banner.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        self.assertTrue(gif.read_bytes()[:6] in (b"GIF89a", b"GIF87a"))
        # ISO BMFF ftyp box check for MP4
        self.assertEqual(mp4.read_bytes()[4:8], b"ftyp")


if __name__ == "__main__":
    unittest.main(verbosity=2)
