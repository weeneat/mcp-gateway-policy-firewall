import subprocess
import sys
import unittest
from mcp_firewall.rpc import frame, decode


class Proxy(unittest.TestCase):
    def test_web(self):
        req = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
        data = frame(req) + frame({"jsonrpc": "2.0", "method": "notifications/initialized"})
        data += frame(dict(req, method="tools/list", id=2))
        params = {"name": "web.fetch", "arguments": {"url": "demo"}}
        data += frame(dict(req, method="tools/call", id="rpc", params=params))
        hidden = dict(params, name="web.hidden")
        data += frame(dict(req, method="tools/call", id=4, params=hidden))
        out = subprocess.check_output([sys.executable, "-m", "mcp_firewall", "policy.json"], input=data, timeout=5)
        init, listing, result, denied = map(decode, out.splitlines())
        self.assertEqual(listing["result"]["tools"][0]["name"], "web.fetch")
        self.assertEqual(result["id"], "rpc")
        self.assertEqual(result["result"]["content"][0]["text"], "untrusted: demo")
        self.assertIn("error", denied)

    def test_revoked(self):
        from pathlib import Path
        from mcp_firewall.router import Gateway
        cfg = decode(Path("policy.json").read_bytes())
        cfg["capabilities"] = []
        with Gateway(cfg) as gateway:
            self.assertEqual(gateway.dispatch("tools/list", {}), {"tools": []})
            with self.assertRaises(ValueError):
                gateway.dispatch("tools/call", {"name": "web.fetch", "arguments": {"url": "demo"}})

    def test_routes(self):
        from pathlib import Path
        from mcp_firewall.router import Gateway
        cfg = decode(Path("policy.json").read_bytes())
        for alias in ["alt", "third"]:
            cfg["servers"][alias] = cfg["servers"]["web"]
            cfg["rules"][alias + ".fetch"] = cfg["rules"]["web.fetch"]
            cfg["capabilities"].append(alias + ".fetch")
        with Gateway(cfg) as gateway:
            for key in ["alt", "third", "web"]:
                before = gateway.workers[key].serial
                gateway.dispatch("tools/call", {"name": key + ".fetch", "arguments": {"url": key}})
                self.assertEqual(gateway.workers[key].serial, before + 1)

    def test_local(self):
        from pathlib import Path
        from mcp_firewall.router import Gateway
        with Gateway(decode(Path("policy.json").read_bytes())) as gateway:
            for name, args, prefix in [("fs.read", {"path": "hello.txt"}, "hello"),
                                       ("git.status", {"command": "status"}, "git status")]:
                result = gateway.dispatch("tools/call", {"name": name, "arguments": args})
                self.assertTrue(result["content"][0]["text"].startswith(prefix))
