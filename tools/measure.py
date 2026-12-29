"""Run from the project root with python3 -m tools.measure TEST MODULE.FUNCTION."""
import cProfile
import dis
import statistics
import sys
import timeit
import tracemalloc
import unittest
from pkgutil import resolve_name


def trial(name):
    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    result = unittest.TestResult()
    suite.run(result)
    if result.testsRun < 1 or not result.wasSuccessful() or result.skipped:
        raise RuntimeError(result.errors, result.failures, result.skipped)


def measure(test, function):
    trial(test)
    samples = [round(s * 1000, 3) for s in timeit.repeat(lambda: trial(test),
                                                        number=1, repeat=7)]
    median = statistics.median(samples)
    print(f"Warm ms {samples}, median {median}, range {min(samples)}–{max(samples)}.")
    print(f"Ideal zero-cost floor 0 ms, practical observed best {min(samples)} ms,"
          f" current median gap {median - min(samples):.3f} ms to best.")
    tracemalloc.start()
    trial(test)
    print("Parent Python peak allocated bytes", tracemalloc.get_traced_memory()[1])
    tracemalloc.stop()
    profile = cProfile.Profile()
    profile.runcall(trial, test)
    stats = max(profile.getstats(), key=lambda stat: stat.inlinetime)
    print("Largest self time", getattr(stats.code, "co_name", stats.code),
          "calls", stats.callcount)
    ops = list(dis.get_instructions(resolve_name(function), adaptive=True))
    print(f"{function} has {len(ops)} static instructions. Selected opcodes",
          ", ".join(dict.fromkeys(op.opname for op in ops if any(
              key in op.opname for key in ("CALL", "COMPARE", "BINARY", "JUMP")))))


if __name__ == "__main__":
    measure(*sys.argv[1:])
