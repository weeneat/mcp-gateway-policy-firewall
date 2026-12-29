import io
import unittest

from mcp_firewall import bench


class TransportTests(unittest.TestCase):
    def test_response_id(self):
        self.stdin = io.BytesIO()
        self.stdout = io.BytesIO(b'{"jsonrpc":"2.0","id":2,"result":{}}\n')
        with self.assertRaises(ValueError):
            bench.request(self, "tools/list", {}, 1)

    def test_payload(self):
        self.stdin = io.BytesIO()
        self.stdout = io.BytesIO(b'{"jsonrpc":"2.0","id":3,"result":{}}\n')
        with self.assertRaises(ValueError):
            bench.call(self, "fetch", 0)


class BenchTests(unittest.TestCase):
    def test_thresholds(self):
        samples = [[list("abcde"), 12345, 12345]] * 41
        pairs = [[10, 11]] * bench.COUNT
        self.assertTrue(bench.summarize(pairs, samples)["passed"])
        with self.assertRaises(ValueError):
            bench.summarize(pairs[:-1], samples)
        with self.assertRaises(ValueError):
            bench.summarize(pairs, samples[1:])
        for bad in ([list("abcd"), 1, 1], [list("abcde"), 10, 20_000_000],
                    [list("abcde"), 1_500_000, 1_500_000]):
            self.assertFalse(bench.summarize(pairs, samples[:-1] + [bad])["passed"])
        pairs[-101:] = [[10, 2_000_010]] * 101
        self.assertFalse(bench.summarize(pairs, samples)["passed"])

    def test_containment(self):
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp, patch("builtins.print"):
            cases = {str(i): True for i in range(27)}
            with patch("mcp_firewall.redteam.run", return_value=cases):
                self.assertTrue(bench.containment(Path(tmp)))
                cases["1"] = False
                self.assertFalse(bench.containment(Path(tmp)))
                del cases["1"]
                self.assertFalse(bench.containment(Path(tmp)))
