import io
import unittest

from mcp_firewall import bench


class TransportTests(unittest.TestCase):
    def test_response_id(self):
        self.stdin = io.BytesIO()
        self.stdout = io.BytesIO(b'{"jsonrpc":"2.0","id":2,"result":{}}\n')
        with self.assertRaises(ValueError):
            bench.request(self, "tools/list", {}, 1)

    def test_payload(self):
        self.stdin = io.BytesIO()
        self.stdout = io.BytesIO(b'{"jsonrpc":"2.0","id":3,"result":{}}\n')
        with self.assertRaises(ValueError):
            bench.call(self, "fetch", 0)
