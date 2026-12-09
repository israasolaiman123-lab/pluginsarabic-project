#!/usr/bin/env python3
"""Smallest working read-only Arabic/RTL viewer for OpenCode v2.4.3 (Linux MVP).

It reads session snapshots over the verified OpenCode HTTP API, keeps the
OpenCode password in memory, and serves one local HTML page. No dependencies
outside the Python standard library.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
INDEX_FILE = APP_DIR / "index.html"
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


class ConfigError(Exception):
    """A startup/configuration problem safe to show to the user."""


class UpstreamError(Exception):
    """An OpenCode request failed; the message is safe to show."""


def default_state_file() -> Path:
    xdg_state = os.environ.get("XDG_STATE_HOME")
    if xdg_state:
        return Path(xdg_state) / "opencode" / "service.json"
    return Path.home() / ".local" / "state" / "opencode" / "service.json"


def is_loopback_url(url: str) -> bool:
    parsed = urllib.parse.urlsplit(url)
    return parsed.scheme in ("http", "https") and (parsed.hostname or "") in LOOPBACK_HOSTS


def basic_auth_header(password: str) -> str:
    raw = f"opencode:{password}".encode("utf-8")
    return "Basic " + base64.b64encode(raw).decode("ascii")


def read_service_file(path: Path) -> tuple[str, str]:
    """Read the same registration file used by @opencode/client Service.discover()."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(f"OpenCode service registration not found: {path}") from exc
    except Exception as exc:
        raise ConfigError(f"Could not read OpenCode service registration: {path}") from exc

    url = data.get("url")
    password = data.get("password")
    if not isinstance(url, str) or not isinstance(password, str) or not url or not password:
        raise ConfigError(f"Invalid OpenCode service registration: {path}")
    if not is_loopback_url(url):
        raise ConfigError("Refusing a non-loopback OpenCode URL")
    return url.rstrip("/"), password


def redeem_pair_url(pair_url: str) -> tuple[str, str]:
    """Redeem the link printed by `opencode pair` and return base URL + token.

    Verified flow: GET /auth/connect/<code> with Accept: application/json
    returns {"token": ...}; the token works as the Basic-auth password.
    """
    parsed = urllib.parse.urlsplit(pair_url)
    if parsed.scheme not in ("http", "https") or (parsed.hostname or "") not in LOOPBACK_HOSTS:
        raise ConfigError("Pairing URL must be a loopback http(s) URL")
    if parsed.username or parsed.password:
        raise ConfigError("Pairing URL must not contain credentials")
    if not parsed.path.startswith("/auth/connect/"):
        raise ConfigError("Pairing URL must start with /auth/connect/<code>")

    request = urllib.request.Request(pair_url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.load(response)
    except Exception as exc:
        raise ConfigError("Could not redeem the pairing link") from exc

    token = data.get("token")
    if not isinstance(token, str) or not token:
        raise ConfigError("Pairing response did not contain a token")
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    return base_url, token


class OpenCodeClient:
    def __init__(self, base_url: str, password: str) -> None:
        self.base_url = base_url.rstrip("/")
        self._password = password

    def _get_json(self, path: str, query: dict[str, str] | None = None) -> dict:
        url = self.base_url + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        request = urllib.request.Request(
            url,
            headers={
                "Authorization": basic_auth_header(self._password),
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                data = json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                raise UpstreamError("OpenCode rejected the credentials") from exc
            raise UpstreamError(f"OpenCode returned HTTP {exc.code}") from exc
        except Exception as exc:
            raise UpstreamError("Could not reach OpenCode") from exc
        if not isinstance(data, dict):
            raise UpstreamError("Unexpected OpenCode response")
        return data

    def list_sessions(self) -> list[dict]:
        data = self._get_json("/api/session", {"limit": "50"})
        items = data.get("data")
        if not isinstance(items, list):
            raise UpstreamError("Unexpected session-list response")
        sessions = []
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                continue
            sessions.append(
                {
                    "id": item["id"],
                    "title": item.get("title") or "(untitled)",
                    "time": item.get("time") if isinstance(item.get("time"), dict) else {},
                }
            )
        return sessions

    def get_messages(self, session_id: str) -> list[dict]:
        """Read the full transcript in ascending order, following cursor.next.

        Verified rule (v2.4.3): a cursor already embeds order and direction, so
        `order` must not be sent together with it (400 InvalidCursorError).
        """
        safe_id = urllib.parse.quote(session_id, safe="")
        messages: list[dict] = []
        cursor: str | None = None

        for _ in range(50):  # hard cap: at most 50 pages
            if cursor is None:
                # Verified: limit + order works when no cursor is present.
                query = {"limit": "50", "order": "asc"}
            else:
                # Verified: follow cursor.next alone; do not send order again.
                query = {"cursor": cursor}
            data = self._get_json(f"/api/session/{safe_id}/message", query)
            items = data.get("data")
            if not isinstance(items, list):
                raise UpstreamError("Unexpected message response")
            messages.extend(item for item in items if isinstance(item, dict))

            cursor_data = data.get("cursor")
            next_cursor = cursor_data.get("next") if isinstance(cursor_data, dict) else None
            if not isinstance(next_cursor, str) or not next_cursor:
                break
            cursor = next_cursor

        return messages


class ViewerHandler(BaseHTTPRequestHandler):
    upstream: OpenCodeClient
    server_version = "OpenCodeArabicMVP/0.1"

    def log_message(self, fmt: str, *args) -> None:
        # Keep default request logging, but never include headers or bodies.
        sys.stderr.write("%s - - [%s] %s\n" % (self.address_string(), self.log_date_time_string(), fmt % args))

    def _host_allowed(self) -> bool:
        host = self.headers.get("Host", "")
        hostname = host.rsplit(":", 1)[0].strip("[]").lower()
        return hostname in {"127.0.0.1", "localhost"}

    def _send_bytes(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(body, "application/json; charset=utf-8", status)

    def do_GET(self) -> None:  # noqa: N802
        if not self._host_allowed():
            self._send_json({"error": "Forbidden host"}, 403)
            return

        path = urllib.parse.urlsplit(self.path).path
        try:
            if path == "/":
                try:
                    body = INDEX_FILE.read_bytes()
                except OSError:
                    self._send_json({"error": "index.html is missing"}, 500)
                    return
                self._send_bytes(body, "text/html; charset=utf-8")
            elif path == "/health":
                self._send_json({"ok": True})
            elif path == "/api/sessions":
                self._send_json({"data": self.upstream.list_sessions()})
            elif path.startswith("/api/session/"):
                session_id = urllib.parse.unquote(path[len("/api/session/") :])
                if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", session_id):
                    self._send_json({"error": "Invalid session id"}, 400)
                    return
                self._send_json({"data": self.upstream.get_messages(session_id)})
            else:
                self._send_json({"error": "Not found"}, 404)
        except UpstreamError as exc:
            self._send_json({"error": str(exc)}, 502)
        except Exception:
            self._send_json({"error": "Internal viewer error"}, 500)

    def do_POST(self) -> None:  # noqa: N802
        self._send_json({"error": "Read-only viewer"}, 405)

    def do_PUT(self) -> None:  # noqa: N802
        self._send_json({"error": "Read-only viewer"}, 405)

    def do_DELETE(self) -> None:  # noqa: N802
        self._send_json({"error": "Read-only viewer"}, 405)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only Arabic/RTL viewer for OpenCode v2.4.3 (Linux MVP)."
    )
    parser.add_argument(
        "--state-file",
        type=Path,
        help="Path to OpenCode's service.json (default: XDG state path).",
    )
    parser.add_argument(
        "--pair-url",
        help="Full loopback link printed by `opencode pair` (single-use, 5 minutes).",
    )
    parser.add_argument("--port", type=int, default=8765, help="Local viewer port (default: 8765).")
    return parser.parse_args(argv)


def build_client(args: argparse.Namespace) -> OpenCodeClient:
    if args.pair_url:
        base_url, password = redeem_pair_url(args.pair_url)
        return OpenCodeClient(base_url, password)

    state_file = args.state_file or default_state_file()
    base_url, password = read_service_file(state_file)
    return OpenCodeClient(base_url, password)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        client = build_client(args)
    except ConfigError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        if not args.pair_url:
            print(
                "If no registration is available, run `opencode pair`, copy the printed link, "
                "and start the viewer with --pair-url \"<link>\".",
                file=sys.stderr,
            )
        return 2

    ViewerHandler.upstream = client
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), ViewerHandler)
    except OSError as exc:
        print(f"Error: could not bind 127.0.0.1:{args.port}: {exc}", file=sys.stderr)
        return 2

    print(f"OpenCode upstream: {client.base_url}")
    print(f"Viewer: http://127.0.0.1:{server.server_address[1]}/")
    print("Read-only. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
