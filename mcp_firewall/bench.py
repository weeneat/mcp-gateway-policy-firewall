"""Paired end-to-end Linux stdio benchmark with real gateway and mock servers."""
import json
import os
import signal
import subprocess
import sys
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path

WEB = [sys.executable, "-m", "mcp_firewall.demo_tools", "web"]
TOOLS = [f"w{i}.fetch" for i in range(5)]
COUNT = 10_000


def request(proc, method, params, rid=None):
    message = dict(jsonrpc="2.0", method=method, params=params)
    if rid is not None:
        message["id"] = rid
    data = (json.dumps(message) + "\n").encode()
    start = time.perf_counter_ns()
    proc.stdin.write(data)
    proc.stdin.flush()
    if rid is None:
        return
    line = proc.stdout.readline(1 << 20)
    elapsed = time.perf_counter_ns() - start
    reply = json.loads(line)
    if type(reply.get("id")) is not int:
        raise ValueError("Invalid response ID type")
    if reply != dict(jsonrpc="2.0", id=rid, result=reply.get("result")):
        raise ValueError(f"Unexpected response: {reply!r}")
    return reply["result"], elapsed


def initialize(proc, expected):
    hello = dict(protocolVersion="2024-11-05", capabilities={},
                 clientInfo=dict(name="bench", version="1"))
    result, _ = request(proc, "initialize", hello, 1)
    if result["protocolVersion"] != hello["protocolVersion"]:
        raise ValueError("Protocol negotiation failed")
    request(proc, "notifications/initialized", {})
    result, _ = request(proc, "tools/list", {}, 2)
    if not set(expected).issubset(tool["name"] for tool in result["tools"]):
        raise ValueError("Missing required tools")


@contextmanager
def client(argv, expected):
    with subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          start_new_session=True) as proc:
        try:
            initialize(proc, expected)
            yield proc
            proc.stdin.close()
            if proc.wait(timeout=10):
                raise RuntimeError(f"Process exited with {proc.returncode}")
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)


def policy():
    schema = dict(type="object", properties={"url": {"type": "string"}},
                  required=["url"], additionalProperties=False)
    rule = dict(tier="READ_ONLY", schema=schema, rate=50000, burst=50000)
    servers = {name.split(".")[0]: WEB for name in TOOLS}
    return dict(caller="bench", servers=servers, capabilities=TOOLS,
                rules={name: rule for name in TOOLS})


def call(proc, name, index):
    url = f"demo{index}"
    params = dict(name=name, arguments={"url": url})
    result, elapsed = request(proc, "tools/call", params, index + 3)
    content = [dict(type="text", text="untrusted: " + url)]
    if result != {"content": content}:
        raise ValueError(f"Wrong result for {name} at {index}: {result!r}")
    return elapsed


def sample(pid):
    root = Path(f"/proc/{pid}")
    children = (root / f"task/{pid}/children").read_text().split()
    fields = dict(line.split(":", 1) for line in (root / "status").read_text().splitlines())
    pages = (root / "smaps_rollup").read_text().splitlines()
    rss = int(next(line for line in pages if line.startswith("Rss:")).split()[1]) * 1024
    return [children, rss, max(rss, int(fields["VmHWM"].split()[0]) * 1024)]
