import unittest
from mcp_firewall.guard import sanitize, sensitive
from mcp_firewall.demo_tools import text


class Guard(unittest.TestCase):
    def test_output(self):
        self.assertEqual(sanitize(dict(text("ok"), hidden="secret")), text("ok"))
        parts = text("sk-")["content"] + text("123456789")["content"]
        self.assertEqual(sanitize({"content": parts}), text("[REDACTED]"))
        for value in ["?api_key%253Dx", "-----BEGIN RSA PRIVATE KEY-----", "Bearer 123"]:
            self.assertTrue(sensitive(value))
        with self.assertRaises(ValueError):
            sanitize({"content": [{"type": "image"}]})
