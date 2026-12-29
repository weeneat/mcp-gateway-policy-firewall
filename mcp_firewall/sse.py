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
