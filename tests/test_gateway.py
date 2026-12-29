import subprocess
import sys
import unittest
from mcp_firewall.rpc import frame, decode


class Proxy(unittest.TestCase):
    def test_web(self):
        req = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
        data = frame(req) + frame({"jsonrpc": "2.0", "method": "notifications/initialized"})
        data += frame(dict(req, method="tools/list", id=2))
        params = {"name": "fetch", "arguments": {"url": "demo"}}
        data += frame(dict(req, method="tools/call", id="rpc", params=params))
        out = subprocess.check_output([sys.executable, "-m", "mcp_firewall"], input=data, timeout=5)
        init, listing, result = map(decode, out.splitlines())
        self.assertEqual(listing["result"]["tools"][0]["name"], "fetch")
        self.assertEqual(result["id"], "rpc")
        self.assertEqual(result["result"]["content"][0]["text"], "untrusted: demo")
