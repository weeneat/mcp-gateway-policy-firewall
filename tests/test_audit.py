from tempfile import NamedTemporaryFile
from unittest import TestCase
from mcp_firewall import audit


class Chain(TestCase):
    def test_anchor(self):
        with NamedTemporaryFile() as log:
            self.assertEqual(audit.verify(log.name), audit.ZERO)
            with self.assertRaises(ValueError):
                audit.verify(log.name, "f" * 64)

    def test_changed_decision(self):
        with NamedTemporaryFile() as log:
            writer = audit.Audit(log.name)
            writer.record("alice", "read", {"token": "hidden"}, "allow")
            head = writer.record("bob", "write", {}, "deny")
            self.assertEqual(audit.verify(log.name), head)
            data = log.read()
            self.assertNotIn(b"hidden", data)
            log.seek(0)
            log.write(data.replace(b"allow", b"block"))
            log.flush()
            with self.assertRaises(ValueError):
                audit.verify(log.name)
