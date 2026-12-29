import fcntl
import json
import os
import time
from hashlib import sha256

ZERO = "0" * 64
LIMIT = 4096


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def seal(entry):
    return {**entry, "hash": sha256(encode(entry)).hexdigest()}


def check(line):
    row = json.loads(line)
    fields = {"hash", "prev", "ts_ns", "caller", "tool", "decision", "args_sha256"}
    if not isinstance(row, dict) or row.keys() != fields:
        raise ValueError("invalid audit fields")
    digest = row.pop("hash")
    if len(line) > LIMIT or line != encode(seal(row)) + b"\n":
        raise ValueError("invalid audit record")
    return row["prev"], digest


def verify(path, expected=None):
    with open(path, "rb") as log:
        fcntl.flock(log, fcntl.LOCK_SH)
        head = ZERO
        while line := log.readline(LIMIT + 1):
            prev, digest = check(line)
            if prev != head:
                raise ValueError("broken audit chain")
            head = digest
        if expected is not None and expected != head:
            raise ValueError("wrong audit head")
        return head


class Audit:
    def __init__(self, path):
        self.path = path
        flags = os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW
        with os.fdopen(os.open(path, flags, 0o600), "rb") as log:
            self.file = os.fstat(log.fileno())
            self.size = self.file.st_size
        verify(path)

    def record(self, caller, tool, args, decision):
        arg_hash = sha256(encode(args)).hexdigest()
        flags = os.O_RDWR | os.O_APPEND | os.O_NOFOLLOW
        with os.fdopen(os.open(self.path, flags), "a+b", buffering=0) as log:
            fcntl.flock(log, fcntl.LOCK_EX)
            end = log.seek(0, os.SEEK_END)
            if end < self.size or not os.path.samestat(self.file, os.fstat(log.fileno())):
                raise OSError("audit file replaced or truncated")
            head = ZERO
            if end:
                log.seek(max(0, end - LIMIT))
                tail = log.read(LIMIT)
                _, head = check(tail[tail.rfind(b"\n", 0, -1) + 1:])
            row = seal(dict(prev=head, ts_ns=time.time_ns(), caller=caller,
                            tool=tool, args_sha256=arg_hash, decision=decision))
            line = encode(row) + b"\n"
            if len(line) > LIMIT or log.write(line) != len(line):
                raise OSError("audit write failed")
            self.size = end + len(line)
            os.fdatasync(log.fileno())
            return row["hash"]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Verify a firewall JSONL audit chain")
    parser.add_argument("path")
    parser.add_argument("head", nargs="?", help="externally retained SHA-256 head")
    options = parser.parse_args()
    try:
        print(verify(options.path, options.head))
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(1, f"audit verification failed ({type(exc).__name__})\n")
