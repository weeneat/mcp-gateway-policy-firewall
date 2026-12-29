"""Legacy MCP HTTP+SSE for a single authenticated loopback session."""
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import secrets
import select

from .rpc import LIMIT, decode


def allowed(headers, port, token):
    host = f"127.0.0.1:{port}"
    auth = headers.get_all("Authorization", [])
    return (headers.get_all("Host") == [host] and
            headers.get_all("Origin", []) in ([], ["http://" + host]) and
            len(auth) == 1 and auth[0].isascii() and
            secrets.compare_digest(auth[0], "Bearer " + token))


def body(headers, stream):
    size, = headers.get_all("Content-Length", [])
    if ("Transfer-Encoding" in headers or headers.get_content_type() != "application/json"
            or not size.isdecimal() or not 0 < int(size) <= LIMIT):
        raise ValueError
    data = stream.read(int(size))
    if len(data) != int(size):
        raise ValueError
    return decode(data)


class Server(HTTPServer):
    stream = endpoint = gateway = None

    def attach(self, conn):
        self.resources = ExitStack()
        self.gateway = self.resources.enter_context(self.factory())
        self.stream = conn
        self.endpoint = "/messages/" + secrets.token_urlsafe(32)

    def shutdown_request(self, request):
        # Keep only the SSE socket open across HTTP requests.
        if request is not self.stream:
            super().shutdown_request(request)

    def service_actions(self):
        # EOF (or unexpected data) on the one-way channel ends the session.
        if self.stream and select.select([self.stream], [], [], 0)[0]:
            self.detach()

    def detach(self):
        if self.stream:
            self.stream.close()
            self.stream = self.gateway = self.endpoint = None
            self.resources.close()

    def server_close(self):
        self.detach()
        super().server_close()


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass  # Never log the secret endpoint.

    def parse_request(self):
        if not super().parse_request():
            return False
        if not allowed(self.headers, self.server.server_port, self.server.token):
            self.send_error(403)
            return False
        return True

    def do_GET(self):
        server = self.server
        if self.path != "/sse":
            return self.send_error(404)
        if server.stream:
            return self.send_error(409)
        server.attach(self.connection)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(f"event: endpoint\ndata: {server.endpoint}\n\n".encode())

    def do_POST(self):
        server = self.server
        server.service_actions()
        if self.path != server.endpoint:
            return self.send_error(404)
        try:
            request = body(self.headers, self.rfile)
        except (ValueError, RecursionError):
            return self.send_error(400)
        self.send_response(202)
        self.send_header("Content-Length", "0")
        self.end_headers()
        try:
            result = server.gateway.handle(request)
            if result is not None:
                message = json.dumps(result)
                server.stream.sendall(f"event: message\ndata: {message}\n\n".encode())
        except Exception:
            server.detach()
            raise


def serve(port, factory):
    token = os.environ.pop("MCP_SSE_TOKEN", "")
    if len(token) < 32 or not token.isascii() or not token.isalnum():
        raise ValueError("Set MCP_SSE_TOKEN to at least 32 random ASCII letters/digits")
    with Server(("127.0.0.1", port), Handler) as server:
        server.token, server.factory = token, factory
        server.serve_forever()
