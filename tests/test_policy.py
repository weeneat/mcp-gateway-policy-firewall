import unittest
from mcp_firewall.policy import validate


def rule(field="path", **options):
    schema = {"type": "object", "required": [field], "additionalProperties": False,
              "properties": {field: {"type": "string", **options}}}
    return {"tier": "READ_ONLY", "schema": schema}


class Policy(unittest.TestCase):
    def test_validate(self):
        policy = rule(enum=["a", "AB"], pattern="[a-z]+")
        self.assertEqual(validate(policy, {"path": "a"}), {"path": "a"})
        for args in [[], {}, {"path": 1}, {"path": "a", "more": 0},
                     {"path": "b"}, {"path": "AB"}]:
            with self.assertRaises(ValueError):
                validate(policy, args)
        with self.assertRaises(ValueError):
            validate(rule(format="unsafe"), {"path": "a"})

    def test_jail(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            root.mkdir()
            outside = Path(tmp) / "data2"
            outside.mkdir()
            (root / "link").symlink_to(outside)
            (root / "missing").symlink_to(outside / "missing")
            cfg = dict(rule(), paths={"path": root})
            for path in ["../data2", "link", "link/new", "missing", str(outside)]:
                with self.assertRaises(ValueError):
                    validate(cfg, {"path": path})
            self.assertEqual(validate(cfg, {"path": "new"})["path"], str(root / "new"))

    def test_command(self):
        cfg = dict(rule("cmd"), commands=["cmd"])
        validate(cfg, {"cmd": "status"})
        for bad in ["ls;pwd", "ls|wc", "$(id)", "ls&&pwd", "echo\nhi"]:
            with self.assertRaises(ValueError):
                validate(cfg, {"cmd": bad})

    def test_grants(self):
        from mcp_firewall.policy import catalog
        listing = {"tools": [{"name": "read"}, {"name": "write"}, {"name": "a.b"}]}
        profile = {"capabilities": ["fs.read", "fs.a.b", "fs.missing"],
                   "rules": {k: rule() for k in ["fs.read", "fs.write", "fs.a.b"]}}
        self.assertEqual(list(catalog(profile, "fs", listing)), ["fs.read"])
        listing["tools"].append({"name": "read"})
        with self.assertRaises(ValueError):
            catalog(profile, "fs", listing)

    def test_mistyped(self):
        for config in [dict(rule(), paths={"pth": "/tmp"}), dict(rule(), path="/tmp"),
                       dict(rule(), commands=["pth"]), dict(rule(), untrust=True)]:
            with self.assertRaises(ValueError):
                validate(config, {"path": "../outside"})

    def test_tokens(self):
        import os
        from hashlib import sha256
        from unittest.mock import patch
        from mcp_firewall.policy import scope
        key = "a" * 64
        digest = sha256(key.encode()).hexdigest()
        profile = {"capabilities": ["read", "write"], "tokens": {digest: ["read", "root"]}}
        with patch.dict(os.environ, MCP_CAP_TOKEN=key):
            self.assertEqual(scope(profile)["capabilities"], {"read"})
            self.assertNotIn("MCP_CAP_TOKEN", os.environ)
            for invalid in ["", "b" * 64]:
                os.environ["MCP_CAP_TOKEN"] = invalid
                with self.assertRaises(ValueError):
                    scope(profile)

    def test_random(self):
        import random
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from mcp_firewall.policy import jail
        rng = random.Random(77)
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "files"
            root.mkdir()
            peer = root.with_name("files_backup")
            peer.mkdir()
            (root / "safe").mkdir()
            (root / "alias").symlink_to(root / "safe")
            (root / "outside").symlink_to(peer)
            for _ in range(128):
                key = rng.choice(["safe", "alias", "outside", "../files_backup"])
                path = "./" * rng.randrange(5) + key + "/." * rng.randrange(6)
                if key in ("safe", "alias"):
                    self.assertEqual(jail(root, path), str(root / "safe"))
                else:
                    with self.assertRaises(ValueError):
                        jail(root, path)
