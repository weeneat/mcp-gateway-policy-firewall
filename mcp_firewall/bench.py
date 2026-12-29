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


def run(folder):
    from .audit import verify
    config = folder / "policy.json"
    config.write_text(json.dumps(policy()))
    audit = folder / "audit.jsonl"
    argv = [sys.executable, "-m", "mcp_firewall", config, audit]
    pairs, memory = [], []
    with ExitStack() as stack:
        direct = [stack.enter_context(client(WEB, ["fetch"])) for _ in TOOLS]
        gateway = stack.enter_context(client(argv, TOOLS))
        for i in range(100 + COUNT):
            n = i % len(TOOLS)
            routes = [(direct[n], "fetch"), (gateway, TOOLS[n])]
            step = 1 if i % 2 == 0 else -1
            times = [call(proc, name, i) for proc, name in routes[::step]]
            if i >= 100:
                pairs.append(times[::step])
            if (i + 1 - 100) % 250 == 0:
                memory.append(sample(gateway.pid))
    raw = dict(pairs_ns=pairs, memory=memory, python=sys.version, host=os.uname(),
               affinity=sorted(os.sched_getaffinity(0)), run=folder.name)
    (folder / "samples.json").write_text(json.dumps(raw))
    verify(audit)
    with audit.open() as stream:
        recorded = [json.loads(line)["tool"] for line in stream]
    if recorded != TOOLS * ((COUNT + 100) // 5):
        raise ValueError("Missing or misrouted audit decisions")
    return pairs, memory


def percentiles(values):
    ordered = sorted(values)
    return {f"p{n}_ns": ordered[n * COUNT // 100 - 1] for n in (50, 99)}


def summarize(pairs, memory):
    if len(pairs) != COUNT or len(memory) != COUNT // 250 + 1:
        raise ValueError("Incomplete benchmark")
    children, rss, hwm = zip(*memory)
    stable = len(set(children[0])) == 5 and all(c == children[0] for c in children)
    span = max(rss) - min(rss)
    direct, proxy = zip(*pairs)
    extra = percentiles(b - a for a, b in pairs)
    ok = stable and max(hwm) < 20_000_000 and span <= 1_000_000 and extra["p99_ns"] < 2_000_000
    return dict(passed=ok, pairs=COUNT, stable_five=stable, peak_bytes=max(hwm),
                rss_span_bytes=span, direct=percentiles(direct), proxy=percentiles(proxy),
                added=extra)


def timeout(*_):
    raise TimeoutError("Benchmark exceeded two minutes")


def containment(folder):
    from .redteam import run as attacks
    cases = attacks()
    (folder / "containment.json").write_text(json.dumps(cases, indent=2) + "\n")
    for label, status in cases.items():
        print("PASS" if status else "FAIL", label)
    return len(cases) == 27 and all(cases.values())


def main():
    if len(sys.argv) != 1:
        sys.exit("Usage: python3 -m mcp_firewall.bench")
    folder = Path(".bench") / str(time.time_ns())
    folder.mkdir(parents=True, mode=0o700)
    print(f"Benchmark evidence in {folder}", flush=True)
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(120)
    contained = containment(folder)
    result = summarize(*run(folder))
    result["containment"] = contained
    result["passed"] = result["passed"] and contained
    signal.alarm(0)
    report = json.dumps(result, indent=2)
    (folder / "summary.json").write_text(report + "\n")
    print(report)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
