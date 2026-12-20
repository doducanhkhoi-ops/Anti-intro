import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestLicenseAndHygiene(unittest.TestCase):
    def test_mit_license_present_and_valid(self):
        lic_path = ROOT / "LICENSE"
        self.assertTrue(lic_path.exists(), "LICENSE file missing")
        text = lic_path.read_text(encoding="utf-8")
        self.assertIn("MIT License", text)
        self.assertIn("Copyright (c) 2026 doducanhkhoi-ops", text)
        self.assertIn('THE SOFTWARE IS PROVIDED "AS IS"', text)

    def test_third_party_notices_present(self):
        notices = ROOT / "THIRD-PARTY-NOTICES.md"
        self.assertTrue(notices.exists(), "THIRD-PARTY-NOTICES.md missing")
        text = notices.read_text(encoding="utf-8")
        for term in ("WebView2", "Google Antigravity", "MIT License", "NumPy"):
            self.assertIn(term, text)

    def test_config_schema_valid(self):
        for rel in ("launcher/config.json", "config.example.json"):
            p = ROOT / rel
            self.assertTrue(p.exists(), f"Missing config: {rel}")
            cfg = json.loads(p.read_text(encoding="utf-8"))
            self.assertIsInstance(cfg["enabled"], bool)
            self.assertIsInstance(cfg["muted"], bool)
            self.assertIn(cfg["display"], ("primary", "secondary"))
            self.assertGreaterEqual(cfg["maxDurationMs"], 5000)

    def test_no_hardcoded_personal_paths_or_secrets(self):
        # Runtime & documentation files must remain 100% portable across any Windows machine
        scan_globs = [
            "*.ps1", "*.md", "*.json",
            "launcher/*.cs", "launcher/*.html", "launcher/*.ps1", "launcher/*.vbs",
            "scripts/*.py", "scripts/*.ps1", "scripts/*.mjs",
        ]
        secret_re = re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{35})")
        for pat in scan_globs:
            for f in ROOT.glob(pat):
                txt = f.read_text(encoding="utf-8", errors="ignore")
                self.assertNotIn("C:\\Users\\ASUS", txt, f"Hardcoded user path in {f.relative_to(ROOT)}")
                self.assertNotIn("Users/ASUS", txt, f"Hardcoded user path in {f.relative_to(ROOT)}")
                self.assertIsNone(secret_re.search(txt), f"Possible token leak in {f.relative_to(ROOT)}")

    def test_gitignore_present_and_no_scratch_junk(self):
        gi = ROOT / ".gitignore"
        self.assertTrue(gi.exists())
        for junk in ("_frames_export.mjpeg", "_palette.png"):
            self.assertFalse((ROOT / junk).exists(), f"Scratch artifact left behind: {junk}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
