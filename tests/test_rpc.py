import unittest
from mcp_firewall.rpc import decode, frame, LIMIT


class Frames(unittest.TestCase):
    def test_wire(self):
        obj = {"text": "hi\nλ"}
        self.assertEqual(decode(frame(obj)), obj)
        self.assertEqual(frame(obj).count(b"\n"), 1)
        for invalid in (b'{"x":1,"x":2}', b'NaN', b'1e999', b'\xff',
                        b'[' * 2000, b'null' + b' ' * LIMIT):
            with self.assertRaises(ValueError):
                decode(invalid)
        with self.assertRaises(ValueError):
            frame('a' * LIMIT)
