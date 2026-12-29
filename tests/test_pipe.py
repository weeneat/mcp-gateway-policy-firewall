import os
import subprocess as sp
import sys
import unittest
from mcp_firewall.transport import exchange


class Pipe(unittest.TestCase):
    def test_exchange(self):
        with sp.Popen([sys.executable, "-c", "print(input())"],
                      stdin=sp.PIPE, stdout=sp.PIPE) as p:
            os.set_blocking(p.stdin.fileno(), False)
            self.assertEqual(exchange(p, b'1\n'), 1)
        with sp.Popen(["sleep", "1"], stdin=sp.PIPE, stdout=sp.PIPE) as p:
            os.set_blocking(p.stdin.fileno(), False)
            with self.assertRaises(TimeoutError):
                exchange(p, b'a' * 65536, timeout=.01)
            p.kill()

    def test_mismatch(self):
        from mcp_firewall.transport import Worker
        code = """input()
print('{"jsonrpc":"2.0","id":2,"result":{}}')"""
        worker = Worker([sys.executable, "-c", code])
        try:
            with self.assertRaises(OSError):
                worker.call("ping", {})
            self.assertIsNotNone(worker.child.poll())
        finally:
            worker.close()
