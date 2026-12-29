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

    def test_handshake(self):
        from mcp_firewall.rpc import Session
        session = Session()
        req = {"jsonrpc": "2.0", "id": "key", "method": "tools/list"}
        self.assertIn("error", session.handle(req))
        self.assertIn("result", session.handle(dict(req, method="initialize")))
        self.assertIn("error", session.handle(req))
        self.assertIsNone(session.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertIn("error", session.handle(dict(req, method="unknown")))
        self.assertEqual(session.handle(dict(req, method="ping"))["id"], "key")
        self.assertIn("error", session.handle(dict(req, id=True)))

    def test_stdio(self):
        from io import BytesIO
        from mcp_firewall.rpc import Session, serve
        ping = frame({"jsonrpc": "2.0", "id": 1, "method": "ping"})
        source = BytesIO(b'{\n' + ping + b'X' * LIMIT + ping)
        target = BytesIO()
        serve(Session(), source, target)
        first, second, third = map(decode, target.getvalue().splitlines())
        self.assertEqual(first["error"]["code"], -32700)
        self.assertEqual(second["result"], {})
        self.assertIn("error", third)

    def test_random_id(self):
        import random
        from mcp_firewall.rpc import Session
        rng = random.Random(123)
        for _ in range(100):
            identifier = rng.randrange(-1000, 1000)
            for key in (identifier, str(identifier)):
                req = {"jsonrpc": "2.0", "method": "ping", "id": key}
                self.assertEqual(Session().handle(decode(frame(req)))["id"], key)
