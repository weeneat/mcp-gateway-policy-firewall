from mcp_firewall.approval import Gate
from tempfile import TemporaryDirectory
from pathlib import Path
from mcp_firewall.router import Gateway
import subprocess
import sys
import unittest
from mcp_firewall.rpc import frame, decode


class Proxy(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = Path(tmp.name) / "audit.jsonl"

    def test_web(self):
        req = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
        data = frame(req) + frame({"jsonrpc": "2.0", "method": "notifications/initialized"})
        data += frame(dict(req, method="tools/list", id=2))
        params = {"name": "web.fetch", "arguments": {"url": "demo"}}
        data += frame(dict(req, method="tools/call", id="rpc", params=params))
        hidden = dict(params, name="web.hidden")
        data += frame(dict(req, method="tools/call", id=4, params=hidden))
        out = subprocess.check_output([sys.executable, "-m", "mcp_firewall", "policy.json", self.log], input=data, timeout=5)
        init, listing, result, denied = map(decode, out.splitlines())
        self.assertEqual(listing["result"]["tools"][0]["name"], "web.fetch")
        self.assertEqual(result["id"], "rpc")
        self.assertEqual(result["result"]["content"][0]["text"], "untrusted: demo")
        self.assertIn("error", denied)
        rows = list(map(decode, self.log.read_bytes().splitlines()))
        self.assertEqual([r["decision"] for r in rows], ["allow", "deny"])

    def test_revoked(self):
        cfg = decode(Path("policy.json").read_bytes())
        cfg["capabilities"] = []
        with Gateway(cfg, self.log) as gateway:
            self.assertEqual(gateway.dispatch("tools/list", {}), {"tools": []})
            with self.assertRaises(ValueError):
                gateway.dispatch("tools/call", {"name": "web.fetch", "arguments": {"url": "demo"}})

    def test_routes(self):
        cfg = decode(Path("policy.json").read_bytes())
        for alias in ["alt", "third"]:
            cfg["servers"][alias] = cfg["servers"]["web"]
            cfg["rules"][alias + ".fetch"] = cfg["rules"]["web.fetch"]
            cfg["capabilities"].append(alias + ".fetch")
        with Gateway(cfg, self.log) as gateway:
            for key in ["alt", "third", "web"]:
                before = gateway.workers[key].serial
                gateway.dispatch("tools/call", {"name": key + ".fetch", "arguments": {"url": key}})
                self.assertEqual(gateway.workers[key].serial, before + 1)

    def test_local(self):
        with Gateway(decode(Path("policy.json").read_bytes()), self.log) as gateway:
            for name, args, prefix in [("fs.read", {"path": "hello.txt"}, "hello"),
                                       ("git.status", {"command": "status"}, "git status")]:
                result = gateway.dispatch("tools/call", {"name": name, "arguments": args})
                self.assertTrue(result["content"][0]["text"].startswith(prefix))

    def test_log_failure(self):
        with Gateway(decode(Path("policy.json").read_bytes()), self.log) as gateway:
            self.log.unlink()
            before = gateway.workers["web"].serial
            with self.assertRaises(OSError):
                gateway.dispatch("tools/call", {"name": "web.fetch", "arguments": {"url": "x"}})
            self.assertEqual(before, gateway.workers["web"].serial)

    def test_taint(self):
        cfg = decode(Path("policy.json").read_bytes())
        with Gateway(cfg, self.log, Gate(lambda _: "d")) as gateway:
            def call(tool, url):
                return gateway.dispatch("tools/call", {"name": "web." + tool,
                                                       "arguments": {"url": url}})
            worker = gateway.workers["web"]
            before = worker.serial
            with self.assertRaises(ValueError):
                call("send", "?secret=x")
            self.assertFalse(gateway.tainted)
            self.assertEqual(call("fetch", "sk-12345678")["content"][0]["text"], "[REDACTED]")
            self.assertTrue(gateway.tainted)
            with self.assertRaises(ValueError):
                call("send", "demo")
            self.assertEqual(worker.serial, before + 1)

    def test_consent(self):
        cfg = decode(Path("policy.json").read_bytes())
        root = self.log.parent / "scratch"
        root.mkdir()
        target = root / "file"
        target.touch()
        cfg["capabilities"].append("fs.delete")
        cfg["rules"]["fs.delete"] = dict(cfg["rules"]["fs.read"], tier="DESTRUCTIVE",
                                         paths={"path": str(root)})
        answers = iter("dax")
        with Gateway(cfg, self.log, Gate(lambda _: next(answers))) as gateway:
            params = {"name": "fs.delete", "arguments": {"path": "file"}}
            serial = gateway.workers["fs"].serial
            with self.assertRaises(ValueError):
                gateway.dispatch("tools/call", params)
            self.assertTrue(target.exists())
            gateway.dispatch("tools/call", params)
            self.assertFalse(target.exists())
            with self.assertRaises(ValueError):
                gateway.dispatch("tools/call", params)
            self.assertEqual(gateway.workers["fs"].serial, serial + 1)
            rows = list(map(decode, self.log.read_bytes().splitlines()))
            self.assertEqual([r["decision"] for r in rows], ["deny", "approved", "deny"])

    def test_dry(self):
        cfg = decode(Path("policy.json").read_bytes())
        with Gateway(cfg, self.log, dry=True) as gateway:
            before = gateway.workers["web"].serial
            for tool, verdict in [("fetch", "dry allow"), ("send", "dry needs approval")]:
                params = {"name": "web." + tool, "arguments": {"url": "hello"}}
                result = gateway.dispatch("tools/call", params)
                self.assertEqual(result["content"][0]["text"], verdict)
            self.assertEqual(before, gateway.workers["web"].serial)
