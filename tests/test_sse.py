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
