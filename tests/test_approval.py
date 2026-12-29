import unittest
from mcp_firewall.approval import Gate


class Approval(unittest.TestCase):
    def test_choices(self):
        answers = iter("adx")
        gate = Gate(lambda prompt: next(answers))
        self.assertEqual(gate.decide("send", {}, "NETWORK_EGRESS", False), "allow")
        self.assertEqual(gate.decide("send", {}, "NETWORK_EGRESS", True), "approved")
        for _ in range(3):
            with self.assertRaises(ValueError):
                gate.decide("send", {}, "NETWORK_EGRESS", True)
        with self.assertRaises(ValueError):
            Gate(lambda _: "").decide("delete", {}, "DESTRUCTIVE", False)
