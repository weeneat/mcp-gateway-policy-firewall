import unittest
from mcp_firewall.demo_tools import Demo


class Tools(unittest.TestCase):
    def test_web(self):
        web = Demo("web")
        self.assertEqual(web.dispatch("tools/list", {})["tools"][0]["name"], "fetch")
        args = {"name": "fetch", "arguments": {"url": "demo"}}
        result = web.dispatch("tools/call", args)
        self.assertEqual(result["content"][0]["text"], "untrusted: demo")
        with self.assertRaises(ValueError):
            web.dispatch("tools/call", dict(args, name="unknown"))
