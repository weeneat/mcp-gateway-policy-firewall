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
