import os
import select
import time

from .rpc import LIMIT, decode, frame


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


class Worker:
    serial = 0

    def __init__(self, argv):
        import subprocess as sp
        self.child = sp.Popen(argv, stdin=sp.PIPE, stdout=sp.PIPE,
                              stderr=sp.DEVNULL, start_new_session=True)
        os.set_blocking(self.child.stdin.fileno(), False)

    def close(self):
        self.child.kill()
        self.child.stdin.close()
        self.child.stdout.close()
        self.child.wait(timeout=2)

    def call(self, method, params, notify=False):
        self.serial += 1
        req = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            req["id"] = self.serial
        data = frame(req)
        try:
            response = exchange(self.child, data, not notify)
            if notify:
                return
            if (isinstance(response, dict) and response.get("jsonrpc") == "2.0"
                    and type(response.get("id")) is int and response["id"] == self.serial
                    and "error" not in response and isinstance(response.get("result"), dict)):
                return response["result"]
            raise OSError("bad worker response")
        except (OSError, ValueError):
            self.close()
            raise OSError("worker failed") from None
