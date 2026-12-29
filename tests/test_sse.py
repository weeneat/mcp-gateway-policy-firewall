from email.message import Message
from io import BytesIO
import unittest
from mcp_firewall.sse import allowed, body


class Transport(unittest.TestCase):
    def test_headers(self):
        headers = Message()
        headers["Host"] = "127.0.0.1:80"
        headers["Authorization"] = "Bearer toy"
        self.assertTrue(allowed(headers, 80, "toy"))
        self.assertFalse(allowed(headers, 80, "different"))
        self.assertFalse(allowed(headers, 81, "toy"))
        headers["Origin"] = "https://unknown.invalid"
        self.assertFalse(allowed(headers, 80, "toy"))
        headers["Content-Type"] = "application/json"
        headers["Content-Length"] = "2"
        self.assertEqual(body(headers, BytesIO(b"{}")), {})
        headers["Content-Length"] = "9"
        self.assertRaises(ValueError, body, headers, BytesIO(b"{}"))

    def test_session(self):
        from unittest.mock import Mock, patch
        from contextlib import closing
        from mcp_firewall.sse import Server

        server = Server.__new__(Server)
        gateway = Mock()
        server.factory = lambda: closing(gateway)
        conn = Mock()
        server.attach(conn)
        self.assertIs(server.gateway, gateway)
        server.shutdown_request(conn)
        conn.close.assert_not_called()
        with patch("select.select", return_value=([conn], [], [])):
            server.service_actions()
        gateway.close.assert_called_once()
        conn.close.assert_called_once()

    def handler(self):
        from mcp_firewall.sse import Handler
        from unittest.mock import Mock
        h = Handler.__new__(Handler)
        h.server = Mock(stream=None, endpoint="/messages/fake")
        h.connection, h.send_response, h.send_header, h.end_headers = [Mock() for _ in range(4)]
        h.send_error = Mock()
        h.path, h.wfile = "/sse", BytesIO()
        return h

    def test_get(self):
        h = self.handler()
        h.do_GET()
        h.send_response.assert_called_with(200)
        self.assertEqual(h.wfile.getvalue(), b"event: endpoint\ndata: /messages/fake\n\n")
        h.server.stream = h.connection
        h.do_GET()
        h.send_error.assert_called_with(409)

    def test_post(self):
        h = self.handler()
        h.path, h.server.stream = "/messages/fake", h.connection
        h.headers = Message()
        h.headers["Content-Type"] = "application/json"
        h.headers["Content-Length"] = "2"
        h.rfile = BytesIO(b"{}")
        h.server.gateway.handle.return_value = {"id": 1}
        h.do_POST()
        h.send_response.assert_called_with(202)
        h.server.stream.sendall.assert_called_once_with(b'event: message\ndata: {"id": 1}\n\n')
        h.path = "/messages/wrong"
        h.do_POST()
        h.send_error.assert_called_once_with(404)
        h.server.gateway.handle.assert_called_once_with({})

    def test_cli(self):
        import os
        from unittest.mock import patch
        from mcp_firewall.__main__ import main
        with patch.dict(os.environ, MCP_SSE_TOKEN=""):
            with self.assertRaises(ValueError):
                main(["policy.json", "unused", "--sse", "1234"])
        with patch("mcp_firewall.sse.serve") as listen:
            main(["policy.json", "unused", "--sse", "1234"])
            self.assertEqual(listen.call_args.args[0], 1234)
