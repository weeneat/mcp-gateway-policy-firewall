import fcntl
import json
from hashlib import sha256

ZERO = "0" * 64
LIMIT = 4096


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def seal(entry):
    return {**entry, "hash": sha256(encode(entry)).hexdigest()}


def check(line):
    row = json.loads(line)
    if not isinstance(row, dict) or "hash" not in row or "prev" not in row:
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
