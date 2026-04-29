import base64
import hashlib
import socket
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from insighta_cli.errors import CliError


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def code_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def wait_for_oauth_callback(port: int, expected_state: str, timeout: int) -> dict[str, str]:
    result: dict[str, str] = {}

    class CallbackHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            params = urllib.parse.parse_qs(parsed.query)
            state = params.get("state", [""])[0]
            if parsed.path != "/callback" or state != expected_state:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Invalid Insighta OAuth callback.")
                result["error"] = "Invalid OAuth callback state."
                return
            result["code"] = params.get("code", [""])[0]
            result["state"] = state
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Insighta login complete. You can close this tab.")

    server = ThreadingHTTPServer(("127.0.0.1", port), CallbackHandler)
    server.timeout = 0.5
    deadline = time.time() + timeout
    try:
        while time.time() < deadline and "code" not in result and "error" not in result:
            server.handle_request()
    finally:
        server.server_close()
    if "error" in result:
        raise CliError(result["error"])
    if "code" not in result:
        raise CliError("Timed out waiting for GitHub OAuth callback.")
    return result
