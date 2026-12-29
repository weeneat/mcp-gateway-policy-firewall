import os
import select
import time

from .rpc import LIMIT, decode


def wait(fd, event, deadline):
    remaining = deadline - time.monotonic()
    poll = select.poll()
    poll.register(fd, event)
    if remaining <= 0 or not poll.poll(remaining * 1000):
        raise TimeoutError


def exchange(child, data, reply=True, timeout=5):
    deadline = time.monotonic() + timeout
    view = memoryview(data)
    while view:
        wait(child.stdin, select.POLLOUT, deadline)
        view = view[os.write(child.stdin.fileno(), view):]
    if reply:
        buf = bytearray()
        while len(buf) <= LIMIT:
            wait(child.stdout, select.POLLIN, deadline)
            part = os.read(child.stdout.fileno(), 16384)
            if not part:
                break
            buf.extend(part)
            if buf.endswith(b"\n"):
                return decode(buf)
        raise OSError("broken framing")
