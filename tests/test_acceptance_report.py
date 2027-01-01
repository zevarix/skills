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
import time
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

    def test_guides_require_matching_report_pixels(self):
        self.render("[Capture](screen.png)")
        guides = self.root / "guides.json"
        item = dict(screenshot="screen.png", sha256=digest(self.root / "screen.png"),
                    width=800, height=450, marks=[[799, 449], [0, 0, 800, 450]],
                    question='Which <b>action</b> "here" & why?')

        def build(value):
            guides.write_text(json.dumps(value), encoding="utf-8")
            return report.render(self.source, guides)

        html = build([item])
        self.assertIn("Which &lt;b&gt;action&lt;/b&gt;", html)
        self.assertIn('data-report="' + digest(self.source) + '"', html)
        self.assertNotIn("<b>action</b>", html)
        for invalid in ({}, [None], [item, item], [{}], [dict(item, unknown=1)]):
            with self.assertRaises(ValueError):
                build(invalid)
        for edit in [dict(screenshot=name) for name in ("../screen.png", "other.png", None)] + [
                dict(width=799), dict(height=True), dict(sha256="0"*64), dict(question=" ")] + [
                dict(marks=marks) for marks in ([], "x", [[1]], [[-1, 0]], [[0, 450]], [[1.5, 12]],
                                              [[False, 1]], [[3, 4, 0, 5]], [[1, 0, 800, 1]])]:
            with self.subTest(edit=edit):
                with self.assertRaises(ValueError):
                    build([dict(item, **edit)])
        self.render("[Capture](screen.png) in a sentence")
        with self.assertRaises(ValueError):
            build([item])
        self.render("[Capture](screen.png)")
        shutil.copyfile(EXAMPLE / "before.png", self.root / "screen.png")
        with self.assertRaises(ValueError):
            build([item])

    def test_portable_review_retains_original_notes(self):
        source = EXAMPLE / "review.md"
        guides = EXAMPLE / "guides.json"
        approved = EXAMPLE / "review.html"
        page = report.render(source, guides, portable_from=approved)
        self.assertIn('data-report="' + digest(source) + '"', page)
        self.assertIn("Does the empty list", page)
        self.assertNotIn("demo.html", page)
        self.assertIn("Demo source", page)
        self.assertIn("img-src data:", page)
        for name, title in [("before.png", "Before"), ("after.png", "After")]:
            image = EXAMPLE / name
            self.assertIn('data-path="' + name + '"', page)
            self.assertIn('data-sha="' + digest(image) + '"', page)
            self.assertIn('<span>' + title + '</span>', page)
            self.assertIn('src="data:image/png;base64,' + b64encode(image.read_bytes()).decode() + '"', page)
        self.assertEqual(report.render(source, guides), approved.read_text(encoding="utf-8"))

    def test_portable_labels_exclude_link_destinations_and_titles(self):
        approved = self.root / "review.html"
        for level in ("##", "###"):
            with self.subTest(level=level):
                page = self.render(
                    '# [Public **review**](logs/opaque-title.txt "hidden title")\n\n'
                    f'{level} [Screen](logs/opaque-section.txt "hidden section")\n\n'
                    '![See [result](logs/opaque-caption.txt)](screen.png)\n')
                approved.write_text(page, encoding="utf-8")
                self.assertIn('href="logs/opaque-section.txt"', page)
                copy = report.render(self.source, portable_from=approved)
                for hidden in ("opaque", "hidden title", "hidden section"):
                    self.assertFalse(hidden in copy, hidden)
                self.assertIn("<title>Public review</title>", copy)
                self.assertIn('<a href="#screen">Screen</a>', copy)
                self.assertIn("<span>See result</span>", copy)
                self.assertEqual(approved.read_text(encoding="utf-8"), page)

    def test_portable_requires_the_reviewed_inputs(self):
        approved = self.root / "review.html"
        original = self.render("[Capture](screen.png) · [Log](log.txt)\n\nSee [details](more.md).")
        approved.write_text(original, encoding="utf-8")
        (self.root / "log.txt").write_text("unlisted content", encoding="utf-8")
        shutil.copyfile(EXAMPLE / "before.png", self.root / "extra.png")
        cmd = [sys.executable, str(SKILL / "scripts" / "report.py"), str(self.source),
               "--portable-from", str(approved), "-o", "send.html"]
        built = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(built.returncode, 0, built.stderr)
        output = self.root / "send.html"
        page = output.read_text(encoding="utf-8")
        for excluded in ("unlisted content", "log.txt", "more.md", "extra.png",
                         b64encode((self.root / "extra.png").read_bytes()).decode()):
            self.assertNotIn(excluded, page)
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual(output.read_text(encoding="utf-8"), page)
        output.unlink()
        shutil.copyfile(self.root / "extra.png", self.root / "screen.png")
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertFalse(output.exists())
        (self.root / "screen.png").unlink()
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertFalse(output.exists())
        self.assertEqual(approved.read_text(encoding="utf-8"), original)

    def test_prebuilt_example_is_current(self):
        self.assertEqual(report.render(EXAMPLE / "review.md", EXAMPLE / "guides.json"),
                         (EXAMPLE / "review.html").read_text(encoding="utf-8"))


class DeliveryTests(unittest.TestCase):
    def test_isolated_https_handoff(self):
        """Rehearse the access checks on loopback. No server ships in the skill."""
        from http.client import HTTPSConnection
        from http.server import BaseHTTPRequestHandler, HTTPServer
        import secrets
        import ssl
        from threading import Thread

        page = report.render(EXAMPLE / "review.md", EXAMPLE / "guides.json",
                             portable_from=EXAMPLE / "review.html").encode()
        secret = "reviewer:" + secrets.token_urlsafe()
        auth = "Basic " + b64encode(secret.encode()).decode()

        class Gateway(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if time.monotonic() >= self.server.deadline:
                    status = 410
                elif self.headers.get("Authorization") != auth:
                    status = 401
                elif self.path != "/":
                    status = 404
                else:
                    status = 200
                self.send_response(status)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                if status == 200:
                    self.wfile.write(page)

        with tempfile.TemporaryDirectory() as folder:
            cert, key = Path(folder) / "cert.pem", Path(folder) / "key.pem"
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                            "-days", "1", "-subj", "/CN=localhost", "-addext",
                            "subjectAltName=IP:127.0.0.1", "-keyout", key, "-out", cert],
                           check=True, capture_output=True)
            tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            tls.load_cert_chain(cert, key)
            client = ssl.create_default_context(cafile=str(cert))

        def request(path, credential=None):
            connection = HTTPSConnection(*address, context=client, timeout=3)
            try:
                headers = {"Authorization": credential} if credential else {}
                connection.request("GET", path, headers=headers)
                response = connection.getresponse()
                self.assertEqual(response.getheader("Cache-Control"), "no-store")
                return response.status, response.read()
            finally:
                connection.close()

        with HTTPServer(("127.0.0.1", 0), Gateway) as server:
            server.socket = tls.wrap_socket(server.socket, server_side=True)
            address = server.server_address
            server.deadline = time.monotonic() + 60
            thread = Thread(target=server.serve_forever, args=(0.05,))
            thread.start()
            try:
                self.assertEqual(request("/"), (401, b""))
                self.assertEqual(request("/", "Basic invalid"), (401, b""))
                self.assertEqual(request("/demo.html", auth), (404, b""))
                self.assertEqual(request("/", auth), (200, page))
                server.deadline = time.monotonic() + 0.05
                time.sleep(0.06)
                self.assertEqual(request("/", auth), (410, b""))
                server.deadline = time.monotonic() + 60
                self.assertEqual(request("/", auth), (200, page))
            finally:
                server.shutdown()
                thread.join()
        with self.assertRaises(ConnectionRefusedError):
            request("/", auth)


class BrowserTests(unittest.TestCase):
    gallery = EXAMPLE / "review.html"
    scale = 1

    def expect_image(self, image, name):
        expect(image).to_have_attribute("src", (EXAMPLE / name).as_uri())

    def reload_after_storage_commit(self, page, key, timeout_s=3.5):
        """Wait for Chromium's browser-side StorageService to commit key before reloading.

        On file:// pages, Chromium's RenderDocument reload opens a new StorageArea pipe and
        calls StorageArea::GetAll; reloading immediately after localStorage.setItem races
        the previous document's async StorageArea::Put IPC.
        """
        expected = page.evaluate("k => localStorage.getItem(k)", key)
        cdp = page.context.new_cdp_session(page)
        try:
            storage_id = {"securityOrigin": "file://", "isLocalStorage": True}
            deadline = time.monotonic() + timeout_s
            while True:
                entries = dict(cdp.send("DOMStorage.getDOMStorageItems",
                                        {"storageId": storage_id})["entries"])
                if entries.get(key) == expected:
                    break
                if time.monotonic() >= deadline:
                    self.fail(
                        f"Timed out waiting for localStorage commit for {key!r}: "
                        f"expected {expected!r}, browser storage has {entries.get(key)!r}"
                    )
                page.wait_for_timeout(10)
        finally:
            cdp.detach()
        page.reload()

    def test_partial_restore_keeps_valid_notes_and_warns(self):
        with sync_playwright() as pw:
            channel = os.environ.get("REPORT_BROWSER_CHANNEL")
            browser = pw.chromium.launch(**({"channel": channel} if channel else {}))
            page = browser.new_page(viewport={"width": 1280, "height": 820},
                                    offline=True, device_scale_factor=self.scale)
            page.set_default_timeout(3500)
            page.goto(self.gallery.as_uri())
            key = "acceptance-notes-v1:" + digest(EXAMPLE / "review.md")
            valid_note = dict(id=12, index=1, x=70, y=40, width=800, height=450,
                              sha256=digest(EXAMPLE / "after.png"), note="Valid note")
            stale_note = dict(id=50, index=1, x=10, y=10, width=800, height=450,
                              sha256="0" * 64, note="Stale evidence")
            mixed = [valid_note, None, stale_note]
            raw_mixed = json.dumps(mixed)
            page.evaluate("([k, data]) => localStorage.setItem(k, data)", [key, raw_mixed])
            self.reload_after_storage_commit(page, key)
            expect(page.locator("#rv-all")).to_have_text("All notes (1)")
            expect(page.locator("#rv-storage")).to_contain_text("Local save unavailable")
            page.locator("a.image").last.click()
            img = page.locator("#rv-image")
            expect(img).to_be_visible()
            img.focus()
            img.press("Enter")
            page.locator("#rv-text").fill("Follow-up note")
            page.locator("#rv-done").click()
            page.locator("#rv-close").click()
            # Read-only mode must preserve the raw stored value rather than overwriting it.
            self.assertEqual(page.evaluate("k => localStorage.getItem(k)", key), raw_mixed)
            page.locator(".review .export").click()
            payload = json.loads(page.locator("#rv-output textarea").input_value())
            self.assertEqual([n["id"] for n in payload["notes"]], [12, 51])
            self.assertEqual([n["note"] for n in payload["notes"]], ["Valid note", "Follow-up note"])
            browser.close()

    def test_return_complete_json_when_download_or_clipboard_is_blocked(self):
        with sync_playwright() as pw:
            channel = os.environ.get("REPORT_BROWSER_CHANNEL")
            browser = pw.chromium.launch(**({"channel": channel} if channel else {}))
            page = browser.new_page(viewport={"width": 390, "height": 650}, offline=True)
            page.set_default_timeout(2500)
            page.goto(self.gallery.as_uri())
            report_hash = digest(EXAMPLE / "review.md")
            key = "acceptance-notes-v1:" + report_hash
            saved = [dict(id=4, index=1, x=18, y=25, width=800, height=450,
                          boxWidth=22, boxHeight=13, note="Yes — café ✓\n日本語",
                          sha256=digest(EXAMPLE / "after.png"))]
            page.evaluate("([k, data]) => localStorage.setItem(k, data)", [key, json.dumps(saved)])
            self.reload_after_storage_commit(page, key)
            page.locator("a.image").last.click()
            page.locator('.pin[data-number="4"]').click()
            page.locator("#rv-text").press("Control+Alt+ArrowRight")
            saved[0]["boxWidth"] += 1
            self.reload_after_storage_commit(page, key)
            page.locator(".review .export").click()
            copy = page.get_by_role("button", name="Copy JSON", exact=True)
            download = page.get_by_role("button", name="Download JSON", exact=True)
            status = page.locator("#rv-status")
            output = page.locator("#rv-output textarea")
            expect(copy).to_be_in_viewport()
            expect(download).to_be_in_viewport()
            with page.expect_download() as event:
                download.click()
            raw = event.value.path().read_text(encoding="utf-8")
            payload = json.loads(raw)
            self.assertEqual(payload["format"], "acceptance-notes/v1")
            self.assertEqual(payload["markdownSha256"], report_hash)
            self.assertEqual(len(payload["notes"]), 1)
            note = payload["notes"][0]
            self.assertEqual((note["type"], note["screenshot"]), ("box", "after.png"))
            for field in saved[0].keys() - {"index"}:
                self.assertEqual(note[field], saved[0][field])

            # Suppress the browser action without a signal, then reject it explicitly.
            page.locator("#rv-back").click()
            page.locator(".review .export").click()
            expect(status).to_have_text("")
            page.evaluate("() => { HTMLAnchorElement.prototype.click = () => {} }")
            download.click()
            expect(status).to_contain_text("If it’s missing, use Copy JSON.")
            page.evaluate("() => { HTMLAnchorElement.prototype.click = () => { throw new Error('blocked') } }")
            download.click()
            expect(status).to_contain_text("unavailable")
            # Stub clipboard access so these checks never replace a user's clipboard.
            page.evaluate("""Object.defineProperty(navigator, 'clipboard', {
                configurable: true, value: {writeText: async text => { window.copied = text }}
            })""")
            copy.click()
            expect(status).to_contain_text("Copied")
            self.assertEqual(page.evaluate("window.copied"), raw)
            for clipboard in ("{writeText: async () => { throw new Error('denied') }}", "undefined"):
                page.evaluate(f"Object.defineProperty(navigator, 'clipboard', {{value: {clipboard}}})")
                copy.click()
                expect(status).to_contain_text("Ctrl+C")
                expect(output).to_be_focused()
                selected = output.evaluate("el => el.value.slice(el.selectionStart, el.selectionEnd)")
                self.assertEqual(selected, raw)
                self.assertEqual(json.loads(selected), payload)
            page.keyboard.press("Escape")
            self.reload_after_storage_commit(page, key)
            self.assertEqual(page.evaluate("k => JSON.parse(localStorage.getItem(k))", key), saved)

            # A late clipboard result belongs to the export that started it.
            page.evaluate("""Object.defineProperty(navigator, 'clipboard', {
                value: {writeText: () => new Promise((resolve, reject) => {
                    window.finishCopy = resolve;
                    window.failCopy = reject;
                })}
            })""")
            page.locator(".review .export").click()
            copy.click()
            page.locator("#rv-back").click()
            page.locator("a.image").last.click()
            page.locator('.pin[data-number="4"]').click()
            page.locator("#rv-text").fill("Revised answer")
            page.locator("#rv-close").click()
            page.locator(".review .export").click()
            page.evaluate("window.finishCopy()")
            self.assertEqual(status.text_content(), "")
            self.assertEqual(json.loads(output.input_value())["notes"][0]["note"], "Revised answer")

            copy.click()
            with page.expect_download():
                download.click()
            page.evaluate("window.failCopy()")
            expect(status).to_contain_text("Check your downloads")
            expect(output).not_to_be_focused()
            browser.close()

    def test_resize_existing_box(self):
        with sync_playwright() as pw:
            channel = os.environ.get("REPORT_BROWSER_CHANNEL")
            browser = pw.chromium.launch(**({"channel": channel} if channel else {}))
            for width, scale in [(1000, 1), (1440, 2)]:
                with self.subTest(width=width, scale=scale):
                    page = browser.new_page(viewport={"width": width, "height": 760},
                                            device_scale_factor=scale, offline=True)
                    page.set_default_timeout(2500)
                    page.goto(self.gallery.as_uri())
                    key = "acceptance-notes-v1:" + digest(EXAMPLE / "review.md")
                    box = dict(id=7, index=1, x=100, y=80, width=800, height=450,
                               boxWidth=160, boxHeight=121, note="Earlier box",
                               sha256=digest(EXAMPLE / "after.png"))
                    pin = dict(id=8, index=1, x=600, y=330, width=800, height=450,
                               note="Other pin", sha256=box["sha256"])
                    page.evaluate("([key, data]) => localStorage.setItem(key, data)",
                                  [key, json.dumps([box, pin])])
                    self.reload_after_storage_commit(page, key)
                    page.locator("a.image").last.click()
                    page.locator('.pin[data-number="7"]').click()
                    editor = page.locator("#rv-text")
                    expect(editor).to_have_value(box["note"])
                    expect(page.locator(".handle")).to_have_count(4, timeout=1000)

                    def check():
                        saved = page.evaluate("key => JSON.parse(localStorage.getItem(key))", key)
                        self.assertEqual(saved, [box, pin])
                        expect(editor).to_have_value(box["note"])
                        expect(page.locator("#rv-marks")).to_be_visible()

                    def drag(corner, x, y, cancel=None):
                        target = page.locator(".handle." + corner).bounding_box()
                        rect = page.locator("#rv-image").bounding_box()
                        page.mouse.move(target["x"] + target["width"]/2, target["y"] + target["height"]/2)
                        if cancel == "capture":
                            page.locator("#rv-image").evaluate(
                                "img => img.ongotpointercapture = e => img.releasePointerCapture(e.pointerId)")
                        page.mouse.down()
                        page.mouse.move(rect["x"] + (x + .5) * rect["width"]/800,
                                        rect["y"] + (y + .5) * rect["height"]/450, steps=4)
                        if cancel == "Escape":
                            page.keyboard.press("Escape")
                        elif cancel == "blur":
                            page.evaluate("window.dispatchEvent(new Event('blur'))")
                        elif cancel == "capture":
                            page.locator("#rv-image").evaluate("img => img.ongotpointercapture = null")
                        page.mouse.up()

                    drag("se", 320, 220)
                    box.update(boxWidth=221, boxHeight=141)
                    check()
                    for cancel in ["Escape", "blur", "capture"]:
                        drag("nw", 300, 205, cancel)
                        check()
                    page.locator("#rv-zoom").click()
                    drag("nw", 340, 230)
                    box.update(x=320, y=220, boxWidth=21, boxHeight=11)
                    check()
                    drag("nw", -10, -10)
                    box.update(x=0, y=0, boxWidth=341, boxHeight=231)
                    check()
                    editor.press("Control+Alt+ArrowLeft")
                    editor.press("Control+Alt+Shift+ArrowDown")
                    editor.press("Alt+ArrowRight")
                    box.update(x=1, boxWidth=340, boxHeight=241)
                    expect(editor).to_be_focused()
                    check()
                    self.reload_after_storage_commit(page, key)
                    page.locator(".review .export").click()
                    with page.expect_download() as event:
                        page.locator("#rv-download").click()
                    payload = json.loads(event.value.path().read_text(encoding="utf-8"))
                    self.assertEqual(payload["markdownSha256"], digest(EXAMPLE / "review.md"))
                    self.assertEqual(len(payload["notes"]), 2)
                    for note, expected in zip(payload["notes"], (box, pin)):
                        self.assertEqual(note["screenshot"], "after.png")
                        for field in expected.keys() - {"index"}:
                            self.assertEqual(note[field], expected[field])
                    page.context.close()
            browser.close()

    def test_numbered_jumps_and_guides(self):
        with sync_playwright() as pw:
            channel = os.environ.get("REPORT_BROWSER_CHANNEL")
            browser = pw.chromium.launch(**({"channel": channel} if channel else {}))
            page = browser.new_page(viewport={"width": 1280, "height": 820},
                                    offline=True, color_scheme="light", device_scale_factor=self.scale)
            page.set_default_timeout(3500)
            page.goto(self.gallery.as_uri())
            # A pre-guide review used the same report digest and screenshot index.
            saved = [dict(id=41, index=1, x=70, y=40, width=800, height=450,
                          sha256=digest(EXAMPLE / "after.png"), note="Earlier note")]
            key = "acceptance-notes-v1:" + digest(EXAMPLE / "review.md")
            page.evaluate("(entry) => localStorage.setItem(entry[0], entry[1])",
                          [key, json.dumps(saved)])
            self.reload_after_storage_commit(page, key)
            expect(page.locator("#rv-all")).to_have_text("All notes (1)")
            thumbnails = page.locator("a.image")
            expect(thumbnails.last.locator("span")).to_have_attribute("data-number", "2")
            thumbnails.first.click()
            image = page.locator("#rv-image")
            field = page.get_by_role("textbox", name="Screenshot number")
            box = page.locator(".guide-box")
            arrow = page.locator(".guide-arrow")
            question = page.locator("#rv-focus")
            expect(image).to_be_visible()
            expect(question).to_be_hidden()
            page.keyboard.press("g")
            expect(field).to_be_focused()
            self.assertEqual(field.evaluate("e => e.selectionEnd - e.selectionStart"), 1)
            field.fill("2")
            page.locator("#rv-title").click()
            expect(field).to_have_value("1", timeout=1200)
            self.expect_image(image, "before.png")
            for bad in ("", "0", "-1", "1.5", "abc", "3"):
                field.fill(bad)
                field.press("Enter")
                self.assertIn("1 to 2", field.evaluate("e => e.validationMessage"))
                self.expect_image(image, "before.png")
            field.press("Escape")
            expect(field).to_have_value("1")
            page.keyboard.press("g")
            field.fill("2")
            field.press("ArrowLeft")
            self.expect_image(image, "before.png")
            field.press("Enter")
            expect(question).to_contain_text("Add task")

            def aligned():
                expect(box).to_be_visible()
                rect = image.bounding_box()
                region = box.bounding_box()
                tip = arrow.bounding_box()
                for actual, expected in (
                    (region["x"], rect["x"] + 250 / 800 * rect["width"]),
                    (region["y"], rect["y"] + 282 / 450 * rect["height"]),
                    (region["width"], 300 / 800 * rect["width"]),
                    (region["height"], 65 / 450 * rect["height"]),
                    (tip["x"] + tip["width"]/2, rect["x"] + 700.5 / 800 * rect["width"]),
                    (tip["y"], rect["y"] + 155.5 / 450 * rect["height"]),
                ):
                    self.assertAlmostEqual(actual, expected, delta=1)

            aligned()
            page.emulate_media(color_scheme="dark")
            page.set_viewport_size({"width": 390, "height": 800})
            expect(image).to_have_js_property("complete", True)
            expect(page.locator("#rv-size")).not_to_contain_text("100%")
            aligned()
            page.locator("#rv-toggle-guides").press("Enter")
            expect(box).to_be_hidden()
            expect(page.locator("#rv-toggle-guides")).to_have_text("Show markers")
            page.locator("#rv-toggle-guides").press("Space")
            page.locator("#rv-zoom").click()
            expect(image).to_have_js_property("width", 800)
            page.locator(".stage").evaluate("e => e.scrollTo(214, 95)")
            aligned()
            page.locator("#rv-prev").click()
            expect(arrow).to_have_count(0)
            expect(question).to_be_hidden()
            field.fill("2")
            page.locator("#rv-jump button").click()
            expect(field).to_have_value("2")
            page.set_viewport_size({"width": 1280, "height": 820})
            expect(image).to_have_js_property("width", 800)
            aligned()

            def pixel(x, y):
                r = image.bounding_box()
                return math.ceil(r["x"] + x), math.ceil(r["y"] + y)

            page.mouse.click(*pixel(700, 165))
            editor = page.locator("#rv-text")
            action = page.locator("#rv-note-action")
            expect(action).to_have_text("Cancel")
            action.click()
            expect(editor).to_be_hidden()
            page.mouse.click(*pixel(700, 165))
            editor.fill("Guide point")
            expect(action).to_have_text("Delete")
            action.click()
            expect(action).to_have_text("Confirm delete")
            editor.press("g")
            expect(editor).to_have_value("Guide pointg")
            editor.press("Control+Enter")
            page.mouse.move(*pixel(565, 365))
            page.mouse.down()
            page.mouse.move(*pixel(232, 270), steps=5)
            page.mouse.up()
            editor.fill("Reverse across guide")
            editor.press("Control+Enter")
            self.reload_after_storage_commit(page, key)
            expect(page.locator("#rv-all")).to_have_text("All notes (3)")
            page.locator("#rv-all").click()
            page.locator("#rv-index .entry").nth(1).click()
            expect(field).to_have_value("2")
            aligned()
            expect(editor).to_have_value("Guide pointg")
            field.fill("0")
            field.press("Enter")
            field.press("Escape")
            expect(editor).to_have_value("Guide pointg")
            self.expect_image(image, "after.png")
            page.keyboard.press("Escape")
            page.locator(".review .export").click()
            with page.expect_download() as event:
                page.locator("#rv-download").click()
            payload = json.loads(event.value.path().read_text(encoding="utf-8"))
            earlier, point, region = payload["notes"]
            self.assertEqual([earlier["id"], point["id"], region["id"]], [41, 42, 43])
            self.assertEqual((earlier["x"], earlier["y"], earlier["note"]), (70, 40, "Earlier note"))
            self.assertEqual(payload["markdownSha256"], digest(EXAMPLE / "review.md"))
            self.assertNotIn("Add task", json.dumps(payload))
            for n in payload["notes"]:
                self.assertEqual(n["sha256"], digest(EXAMPLE / "after.png"))
                self.assertEqual((n["width"], n["height"]), (800, 450))
            self.assertEqual((point["x"], point["y"], point["note"]), (700, 165, "Guide pointg"))
            self.assertEqual((region["x"], region["y"], region["boxWidth"], region["boxHeight"]),
                             (232, 270, 334, 96))
            browser.close()

    def test_original_pixels_reload_and_json_export(self):
        # Use a clean browser context; never touch a user's saved review.
        with sync_playwright() as pw:
            channel = os.environ.get("REPORT_BROWSER_CHANNEL")
            browser = pw.chromium.launch(**({"channel": channel} if channel else {}))
            context = browser.new_context(viewport={"width": 1000, "height": 750},
                                          accept_downloads=True, offline=True, device_scale_factor=self.scale)
            page = context.new_page()
            page.goto(self.gallery.as_uri())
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
            expect(page.locator("#rv-position")).to_have_value("2")
            expect(img).to_be_visible()
            img.focus()
            img.press("Enter")
            page.locator("#rv-text").press("Alt+ArrowRight")
            note("Keyboard point")
            self.reload_after_storage_commit(page, "acceptance-notes-v1:" + digest(EXAMPLE / "review.md"))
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


class PortableBrowserTests(BrowserTests):
    """Repeat the browser contract with just one file and no evidence directory."""
    scale = 2

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        page = report.render(EXAMPLE / "review.md", EXAMPLE / "guides.json",
                             portable_from=EXAMPLE / "review.html")
        self.gallery = Path(folder.name) / "standalone.html"
        self.gallery.write_text(page, encoding="utf-8")

    def expect_image(self, image, name):
        data = b64encode((EXAMPLE / name).read_bytes()).decode()
        expect(image).to_have_attribute("src", "data:image/png;base64," + data)


if __name__ == "__main__":
    unittest.main()
