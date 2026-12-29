import unittest
from mcp_firewall.redteam import run


class Attacks(unittest.TestCase):
    def test_matrix(self):
        results = run()
        self.assertEqual(len(results), 27)
        self.assertEqual([k for k, ok in results.items() if not ok], [])
