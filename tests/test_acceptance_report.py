"""Offline generator and real-browser regressions for the portable report."""
import hashlib
from base64 import b64encode
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from playwright.sync_api import sync_playwright, expect

SKILL = Path(__file__).resolve().parents[1] / "skills" / "acceptance-testing"
EXAMPLE = SKILL / "assets" / "example"
sys.path.insert(0, str(SKILL / "scripts"))
import report


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "review.md"
        shutil.copyfile(EXAMPLE / "after.png", self.root / "screen.png")

    def render(self, markdown):
        self.source.write_text(markdown, encoding="utf-8", newline="\n")
        return report.render(self.source)

    def test_gallery_identity_and_html_escaping(self):
        page = self.render('# A <tag> & B\n\n<script>alert(1)</script>\n\n[Image & label](screen.png)\n')
        self.assertIn('data-report="' + digest(self.source) + '"', page)
        self.assertIn('data-sha="' + digest(self.root / "screen.png") + '"', page)
        self.assertIn("A &lt;tag&gt; &amp; B", page)
        self.assertIn("Image &amp; label", page)
        self.assertNotIn("<script>alert(1)</script>", page)
        script = re.search(r"<script>(.*?)</script>", page, re.S).group(1)
        script_hash = b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + script_hash + "'", page)

    def test_bad_screenshot_paths(self):
        for href in ("../screen.png", "%2e%2e/screen.png", "/screen.png",
                     "screen.png?x=1", "screen.png#x", "C:/screen.png",
                     "https://example.invalid/screen.png", "missing.png"):
            with self.subTest(href=href):
                with self.assertRaises((ValueError, OSError)):
                    self.render(f"![Capture]({href})")

    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as outside:
            foreign = Path(outside) / "foreign.png"
            shutil.copyfile(self.root / "screen.png", foreign)
            try:
                (self.root / "link.png").symlink_to(foreign)
            except OSError as exc:
                self.skipTest(f"Symlink creation unavailable: {exc}")
            with self.assertRaises(ValueError):
                self.render("[Capture](link.png)")

    def test_cli_and_no_overwrite(self):
        self.render("[Capture](screen.png)")
        cmd = [sys.executable, str(SKILL / "scripts" / "report.py"), str(self.source)]
        first = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        target = self.source.with_suffix(".html")
        original = target.read_bytes()
        second = subprocess.run(cmd, capture_output=True, text=True)
        self.assertNotEqual(second.returncode, 0)
        self.assertEqual(target.read_bytes(), original)
        outside = subprocess.run(cmd + ["-o", "../outside.html"], capture_output=True)
        self.assertNotEqual(outside.returncode, 0)

    def test_prebuilt_example_is_current(self):
        self.assertEqual(report.render(EXAMPLE / "review.md"),
                         (EXAMPLE / "review.html").read_text(encoding="utf-8"))


class BrowserTests(unittest.TestCase):
    def test_original_pixels_reload_and_json_export(self):
        # Use a clean browser context; never touch a user's saved review.
        with sync_playwright() as pw:
            channel = os.environ.get("REPORT_BROWSER_CHANNEL")
            browser = pw.chromium.launch(**({"channel": channel} if channel else {}))
            context = browser.new_context(viewport={"width": 1000, "height": 750},
                                          accept_downloads=True, offline=True)
            page = context.new_page()
            page.goto((EXAMPLE / "review.html").as_uri())
            expect(page.locator("a.image")).to_have_count(2)
            page.locator("a.image").first.click()
            img = page.locator("#rv-image")
            expect(img).to_be_visible()
            expect(page.locator("#rv-size")).to_contain_text("800 × 450")

            def coordinates(fx, fy):
                # Pointer events use integer client coordinates. Derive the
                # expected original pixel from the actual rendered bounds.
                box = img.bounding_box()
                x = int(box["x"] + box["width"] * fx)
                y = int(box["y"] + box["height"] * fy)
                return (x, y, math.floor((x - box["x"]) * 800 / box["width"]),
                        math.floor((y - box["y"]) * 450 / box["height"]))

            def note(message):
                page.locator("#rv-text").fill(message)
                page.locator("#rv-done").click()

            x, y, px, py = coordinates(.25, .30)
            page.mouse.click(x, y)
            note("Point at fit")
            page.locator("#rv-zoom").click()
            expect(page.locator("#rv-zoom")).to_have_text("Fit")
            # Zoom may scroll the stage; choose endpoints within its visible
            # central region, including a reverse drag.
            stage = page.locator(".stage").bounding_box()
            box = img.bounding_box()
            left = max(stage["x"] + 20, box["x"] + 5)
            right = min(stage["x"] + stage["width"] - 20, box["x"] + box["width"] - 5)
            top = max(stage["y"] + 20, box["y"] + 5)
            bottom = min(stage["y"] + stage["height"] - 20, box["y"] + box["height"] - 5)
            a = coordinates((right - box["x"] - 20) / box["width"],
                            (bottom - box["y"] - 20) / box["height"])
            b = coordinates((left - box["x"] + 20) / box["width"],
                            (top - box["y"] + 20) / box["height"])
            page.mouse.move(a[0], a[1])
            page.mouse.down()
            page.mouse.move(b[0], b[1], steps=5)
            page.mouse.up()
            note("Reverse box at 100%")
            page.locator("#rv-next").click()
            expect(page.locator("#rv-position")).to_have_text("2 / 2")
            expect(img).to_be_visible()
            img.focus()
            img.press("Enter")
            page.locator("#rv-text").press("Alt+ArrowRight")
            note("Keyboard point")
            page.reload()
            expect(page.locator("#rv-all")).to_have_text("All notes (3)")
            page.locator(".review .export").click()
            with page.expect_download() as event:
                page.locator("#rv-download").click()
            payload = json.loads(event.value.path().read_text(encoding="utf-8"))
            self.assertEqual(payload["format"], "acceptance-notes/v1")
            self.assertEqual(payload["markdownSha256"], digest(EXAMPLE / "review.md"))
            point, region, key = payload["notes"]
            self.assertEqual([n["id"] for n in payload["notes"]], [1, 2, 3])
            self.assertEqual((point["x"], point["y"], point["type"]), (px, py, "point"))
            self.assertEqual((region["x"], region["y"], region["boxWidth"], region["boxHeight"], region["type"]),
                             (min(a[2], b[2]), min(a[3], b[3]), abs(a[2]-b[2])+1, abs(a[3]-b[3])+1, "box"))
            self.assertEqual((key["x"], key["y"], key["type"]), (401, 225, "point"))
            self.assertEqual([n["note"] for n in payload["notes"]],
                             ["Point at fit", "Reverse box at 100%", "Keyboard point"])
            for n, filename in zip(payload["notes"], ("before.png", "before.png", "after.png")):
                self.assertEqual(n["screenshot"], filename)
                self.assertEqual(n["sha256"], digest(EXAMPLE / filename))
                self.assertEqual((n["width"], n["height"]), (800, 450))
            browser.close()


if __name__ == "__main__":
    unittest.main()
