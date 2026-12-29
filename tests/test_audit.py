from tempfile import NamedTemporaryFile
from unittest import TestCase
from mcp_firewall import audit


class Chain(TestCase):
    def test_anchor(self):
        with NamedTemporaryFile() as log:
            self.assertEqual(audit.verify(log.name), audit.ZERO)
            with self.assertRaises(ValueError):
                audit.verify(log.name, "f" * 64)
