"""Paired end-to-end Linux stdio benchmark with real gateway and mock servers."""
import json
import sys
import time

WEB = [sys.executable, "-m", "mcp_firewall.demo_tools", "web"]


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
