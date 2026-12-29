"""Run explicitly on a machine that permits loopback sockets."""
from contextlib import nullcontext
from http.client import HTTPConnection
import json
import threading
import unittest
from unittest.mock import Mock
from mcp_firewall.sse import Handler, Server


class SSE(unittest.TestCase):
    def test_roundtrip(self):
        gateway = Mock()
        gateway.handle.side_effect = [None, {"id": 1, "jsonrpc": "2.0", "result": {}}]
        with Server(("127.0.0.1", 0), Handler) as server:
            server.token, server.factory = "x" * 32, lambda: nullcontext(gateway)
            thread = threading.Thread(target=server.serve_forever, args=(0.01,))
            thread.start()
            headers = {"Authorization": "Bearer " + server.token,
                       "Content-Type": "application/json"}
            stream = HTTPConnection(*server.server_address, timeout=3)
            post = HTTPConnection(*server.server_address, timeout=3)
            try:
                stream.request("GET", "/sse", headers=headers)
                with stream.getresponse() as events:
                    self.assertEqual(events.readline(), b"event: endpoint\n")
                    path = events.readline().decode().split()[1]
                    self.assertEqual(events.readline(), b"\n")
                    for uri, status in [("/wrong", 404), (path, 202), (path, 202)]:
                        post.request("POST", uri, "{}", headers)
                        with post.getresponse() as reply:
                            self.assertEqual(reply.status, status)
                    self.assertEqual(events.readline(), b"event: message\n")
                    self.assertEqual(json.loads(events.readline()[6:])["id"], 1)
                    self.assertEqual(gateway.handle.call_count, 2)
            finally:
                stream.close()
                post.close()
                server.shutdown()
                thread.join(2)
