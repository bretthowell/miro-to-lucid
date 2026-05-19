"""Temporary local OAuth callback server."""
from __future__ import annotations

from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread
from typing import Optional
from urllib.parse import parse_qs, urlparse

from errors import OAuthError


@dataclass(frozen=True)
class OAuthCallbackResult:
    code: str
    state: Optional[str] = None


class OAuthServer:
    """A short-lived loopback HTTP server for OAuth authorization codes."""

    def __init__(
        self,
        port: int,
        callback_path: str = "/",
        host: str = "localhost",
        expected_state: Optional[str] = None,
        timeout_seconds: float = 300.0,
    ):
        self.host = host
        self.port = port
        self.callback_path = callback_path
        self.expected_state = expected_state
        self.timeout_seconds = timeout_seconds
        self._event = Event()
        self._result: Optional[OAuthCallbackResult] = None
        self._error: Optional[str] = None
        self._httpd: Optional[HTTPServer] = None
        self._thread: Optional[Thread] = None

    @property
    def actual_port(self) -> int:
        if self._httpd is None:
            return self.port
        return int(self._httpd.server_address[1])

    @property
    def callback_url(self) -> str:
        return f"http://{self.host}:{self.actual_port}{self.callback_path}"

    def handle_callback_path(self, path: str) -> tuple[int, str]:
        """Process an OAuth callback request path.

        This method is public so tests can validate callback behavior in
        sandboxed environments where binding a local socket may be forbidden.
        """
        parsed = urlparse(path)
        if parsed.path != self.callback_path:
            return 404, "Not found."

        params = parse_qs(parsed.query)
        error = params.get("error", [None])[0]
        code = params.get("code", [None])[0]
        state = params.get("state", [None])[0]

        if error:
            self._error = f"OAuth provider returned error: {error}"
            status, message = 400, "Authentication failed. You may close this tab."
        elif self.expected_state is not None and state != self.expected_state:
            self._error = "OAuth state mismatch."
            status, message = 400, "Authentication state mismatch. You may close this tab."
        elif not code:
            self._error = "OAuth callback did not include an authorization code."
            status, message = 400, "Authentication code missing. You may close this tab."
        else:
            self._result = OAuthCallbackResult(code=code, state=state)
            status, message = 200, "Authentication complete. You may close this tab."
        self._event.set()
        return status, message

    def handle_callback_url(self, callback_url: str) -> tuple[int, str]:
        """Process a full callback URL pasted into the terminal."""
        parsed = urlparse(callback_url.strip())
        if not parsed.scheme and not parsed.netloc:
            path = callback_url.strip()
        else:
            path = parsed.path
            if parsed.query:
                path = f"{path}?{parsed.query}"
        return self.handle_callback_path(path)

    def start(self) -> "OAuthServer":
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                return

            def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
                status, message = server.handle_callback_path(self.path)
                self._respond(status, message)

            def _respond(self, status: int, message: str) -> None:
                body = (
                    "<!doctype html><html><body>"
                    f"<p>{message}</p>"
                    "</body></html>"
                ).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self._httpd = HTTPServer((self.host, self.port), Handler)
        self._thread = Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self

    def wait_for_code(self) -> str:
        if self._httpd is None and not self._event.is_set():
            self.start()
        if not self._event.wait(self.timeout_seconds):
            self.close()
            raise OAuthError("Timed out waiting for OAuth callback.")
        try:
            if self._error:
                raise OAuthError(self._error)
            if self._result is None:
                raise OAuthError("OAuth callback did not complete.")
            return self._result.code
        finally:
            self.close()

    def close(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=1)
        self._thread = None


def start_server(port: int) -> str:
    """Compatibility helper that blocks until a code is received."""
    return OAuthServer(port=port).start().wait_for_code()
