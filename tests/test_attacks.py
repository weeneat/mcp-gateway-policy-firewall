import unittest
from mcp_firewall.redteam import run


class Attacks(unittest.TestCase):
    def test_matrix(self):
        self.assertEqual([k for k, ok in run().items() if not ok], [])
