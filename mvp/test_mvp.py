#!/usr/bin/env python3
"""End-to-end test for the MVP viewer using a real Arabic message.

The test starts a fake OpenCode upstream on loopback that returns the exact
message shapes observed in v2.4.3 (`text` for user, `content[]` for assistant,
`outcome` for idle) and enforces the verified cursor/order rule. It then starts
the real viewer CLI with a temporary service.json and checks the full path:
viewer -> Basic auth -> upstream -> JSON -> browser payload.

No real OpenCode service, real password, or real pairing code is used.
"""

from __future__ import annotations

import base64
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
SERVER = APP_DIR / "server.py"
INDEX = APP_DIR / "index.html"

ARABIC_USER_TEXT = "مرحبًا، هل يظهر النص العربي بشكل صحيح في العارض؟"
ARABIC_ASSISTANT_TEXT = (
    "نعم، النص العربي يظهر من اليمين إلى اليسار، وهذا مثال إنجليزي: OpenCode.\n\n"
    "```js\n"
    'const greeting = "مرحبًا";\n'
    "console.log(greeting);\n"
    "```"
)

MESSAGES = [
    {
        "id": "msg_user",
        "time": {"created": 1796812900000},
        "type": "user",
        "text": ARABIC_USER_TEXT,
    },
    {
        "id": "msg_assistant",
        "time": {"created": 1796812901000, "completed": 1796812905000},
        "type": "assistant",
        "agent": "build",
        "model": {"providerID": "opencode", "modelID": "deepseek-v4.1-flash-free"},
        "content": [{"type": "text", "text": ARABIC_ASSISTANT_TEXT}],
        "finish": "stop",
        "cost": 0,
        "tokens": {},
    },
    {"id": "msg_idle", "time": {"created": 1796812906000}, "type": "idle", "outcome": "succeeded"},
]

# Starts in English, then Arabic lines with a colon, a period and "- " bullets.
DIRECTION_TEXT = (
    "English introduction line.\n\n"
    "هذه فقرة عربية: تحتوي على نقطتين.\n"
    "وهذه جملة عربية تنتهي بنقطة.\n"
    "نص عربي مع English داخل السطر: نهاية.\n"
    "- النقطة الأولى\n"
    "- النقطة الثانية\n\n"
    "```js\n"
    'const note = "English code stays LTR";\n'
    "```"
)

DIRECTION_MESSAGE = {
    "id": "msg_direction",
    "time": {"created": 1796812911000, "completed": 1796812912000},
    "type": "assistant",
    "agent": "build",
    "model": {"providerID": "opencode", "modelID": "deepseek-v4.1-flash-free"},
    "content": [{"type": "text", "text": DIRECTION_TEXT}],
    "finish": "stop",
    "cost": 0,
    "tokens": {},
}


class FakeOpenCode(BaseHTTPRequestHandler):
    password = "test-password-not-real"
    requests: list[str] = []

    def log_message(self, fmt: str, *args) -> None:  # silence test server
        pass

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        expected = "Basic " + base64.b64encode(
            f"opencode:{self.password}".encode("utf-8")
        ).decode("ascii")
        if self.headers.get("Authorization") != expected:
            self._send(401, {"_tag": "UnauthorizedError", "message": "Authentication required"})
            return

        type(self).requests.append(self.path)
        parsed = urllib.parse.urlsplit(self.path)
        query = urllib.parse.parse_qs(parsed.query)

        if parsed.path == "/api/session":
            self._send(
                200,
                {
                    "data": [
                        {
                            "id": "ses_test",
                            "title": "جلسة اختبار عربية",
                            "time": {"created": 1796812899000, "updated": 1796812910000},
                        },
                        {
                            "id": "ses_direction",
                            "title": "اتجاه الفقرات العربية",
                            "time": {"created": 1796812910000, "updated": 1796812913000},
                        },
                    ],
                    "cursor": {"next": None, "previous": None},
                },
            )
            return

        if parsed.path == "/api/session/ses_direction/message":
            self._send(
                200,
                {"data": [DIRECTION_MESSAGE], "cursor": {"next": None, "previous": None}},
            )
            return

        if parsed.path == "/api/session/ses_test/message":
            # Reproduce the verified v2.4.3 rule: a cursor cannot be combined with order.
            if "cursor" in query and "order" in query:
                self._send(
                    400,
                    {
                        "_tag": "InvalidCursorError",
                        "message": "Cursor cannot be combined with order",
                    },
                )
                return

            if "cursor" in query:
                if query["cursor"] != ["page2"]:
                    self._send(400, {"message": "Unknown cursor"})
                    return
                self._send(
                    200,
                    {"data": [MESSAGES[2]], "cursor": {"next": None, "previous": "page1"}},
                )
                return

            self._send(
                200,
                {"data": MESSAGES[:2], "cursor": {"next": "page2", "previous": None}},
            )
            return

        self._send(404, {"message": "Not found"})


def get_json(url: str, host: str | None = None) -> tuple[int, dict]:
    headers = {"Accept": "application/json"}
    if host:
        headers["Host"] = host
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as exc:
        with exc:
            return exc.code, json.load(exc)


def wait_for(url: str, timeout: float = 10.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError(f"Viewer did not become ready: {url}")


class ViewerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.upstream = ThreadingHTTPServer(("127.0.0.1", 0), FakeOpenCode)
        cls.upstream_thread = threading.Thread(target=cls.upstream.serve_forever, daemon=True)
        cls.upstream_thread.start()
        upstream_port = cls.upstream.server_address[1]

        cls.temp = tempfile.TemporaryDirectory(prefix="opencode-arabic-mvp-test-")
        state_file = Path(cls.temp.name) / "service.json"
        state_file.write_text(
            json.dumps(
                {
                    "id": "test",
                    "url": f"http://127.0.0.1:{upstream_port}",
                    "password": FakeOpenCode.password,
                    "pid": 0,
                    "version": "2.4.3",
                }
            ),
            encoding="utf-8",
        )
        os.chmod(state_file, 0o600)

        cls.viewer = subprocess.Popen(
            [
                sys.executable,
                "-u",
                str(SERVER),
                "--state-file",
                str(state_file),
                "--port",
                "0",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        assert cls.viewer.stdout is not None
        viewer_url = None
        deadline = time.time() + 10
        while time.time() < deadline:
            line = cls.viewer.stdout.readline()
            if not line:
                break
            match = re.search(r"Viewer: (http://127\.0\.0\.1:\d+/)", line)
            if match:
                viewer_url = match.group(1)
                break
        if not viewer_url:
            cls.viewer.terminate()
            try:
                cls.viewer.wait(timeout=3)
            except subprocess.TimeoutExpired:
                cls.viewer.kill()
            stderr = cls.viewer.stderr.read() if cls.viewer.stderr else ""
            raise RuntimeError(f"Could not find viewer URL; stderr={stderr!r}")
        cls.base_url = viewer_url.rstrip("/")
        wait_for(cls.base_url + "/health")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.viewer.terminate()
        try:
            cls.viewer.wait(timeout=5)
        except subprocess.TimeoutExpired:
            cls.viewer.kill()
            cls.viewer.wait(timeout=5)
        for stream in (cls.viewer.stdout, cls.viewer.stderr):
            if stream:
                stream.close()
        cls.upstream.shutdown()
        cls.upstream.server_close()
        cls.temp.cleanup()

    def test_01_session_list_is_arabic_and_authenticated(self) -> None:
        status, payload = get_json(self.base_url + "/api/sessions")
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"][0]["id"], "ses_test")
        self.assertEqual(payload["data"][0]["title"], "جلسة اختبار عربية")

    def test_02_messages_follow_cursor_without_order(self) -> None:
        FakeOpenCode.requests.clear()
        status, payload = get_json(self.base_url + "/api/session/ses_test")
        self.assertEqual(status, 200)
        # 2 messages on page 1 + 1 on page 2.
        self.assertEqual(len(payload["data"]), 3)
        self.assertEqual(payload["data"][0]["text"], ARABIC_USER_TEXT)
        self.assertEqual(payload["data"][1]["content"][0]["text"], ARABIC_ASSISTANT_TEXT)
        self.assertEqual(payload["data"][2]["outcome"], "succeeded")

        message_requests = [r for r in FakeOpenCode.requests if "/message" in r]
        self.assertEqual(len(message_requests), 2, message_requests)
        self.assertIn("order=asc", message_requests[0])
        self.assertIn("cursor=page2", message_requests[1])
        self.assertNotIn("order=", message_requests[1])

    def test_03_page_has_rtl_and_ltr_rules(self) -> None:
        with urllib.request.urlopen(self.base_url + "/", timeout=10) as response:
            html = response.read().decode("utf-8")
        self.assertEqual(response.status, 200)
        self.assertIn("Noto Sans Arabic", html)
        self.assertIn('body.dir = "auto"', html)
        self.assertIn("direction: ltr", html)
        self.assertIn('createElement("pre")', html)
        self.assertIn('pre.dir = "ltr"', html)
        self.assertEqual(html, INDEX.read_text(encoding="utf-8"))

    def test_04_password_is_not_exposed(self) -> None:
        for path in ("/", "/api/sessions", "/api/session/ses_test"):
            with urllib.request.urlopen(self.base_url + path, timeout=10) as response:
                body = response.read().decode("utf-8")
            self.assertNotIn(FakeOpenCode.password, body, path)

    def test_05_read_only_and_host_check(self) -> None:
        status, payload = get_json(self.base_url + "/api/sessions", host="evil.example")
        self.assertEqual(status, 403)
        self.assertIn("Forbidden", payload["error"])

        request = urllib.request.Request(self.base_url + "/api/sessions", method="POST", data=b"{}")
        try:
            urllib.request.urlopen(request, timeout=10)
            self.fail("POST should be rejected")
        except urllib.error.HTTPError as exc:
            with exc:
                self.assertEqual(exc.code, 405)

    def test_06_direction_uses_per_line_blocks(self) -> None:
        # The message starts in English, then has Arabic lines with a colon,
        # a period and "- " bullets. Each line must render in its own block.
        status, payload = get_json(self.base_url + "/api/session/ses_direction")
        self.assertEqual(status, 200)
        self.assertEqual(len(payload["data"]), 1)
        text = payload["data"][0]["content"][0]["text"]
        self.assertEqual(text, DIRECTION_TEXT)
        self.assertTrue(text.startswith("English introduction line."))
        self.assertIn("هذه فقرة عربية: تحتوي على نقطتين.", text)
        self.assertIn("وهذه جملة عربية تنتهي بنقطة.", text)
        self.assertIn("نص عربي مع English داخل السطر: نهاية.", text)
        self.assertIn("- النقطة الأولى", text)
        self.assertIn("- النقطة الثانية", text)

        # Contract check for the renderer: split non-code text on newlines,
        # give each block dir="auto" and text-align: start, keep pre LTR.
        with urllib.request.urlopen(self.base_url + "/", timeout=10) as response:
            html = response.read().decode("utf-8")
        self.assertIn(r"String(part).split(/\r?\n/)", html)
        self.assertIn('block.dir = "auto"', html)
        self.assertRegex(html, r"\.msg-body \.text-line \{[^}]*text-align: start;")
        self.assertIn('pre.dir = "ltr"', html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
