# From a line of JSON to a decision

[Reading order](INDEX.md) · [Published results](042-073ab5b0f8bd.md) · Revision `073ab5b`

Suppose the client reads `hello.txt` and gets the harmless word “hello.” Why would a later request to send a report require approval? The answer is in the **source of the text**. The operator marked the file reader as untrusted. The gateway remembers that fact even when the text passes the secret scanner.

## The pieces that have to agree

```text
  trusted launcher + policy + optional capability token
                         │
                    allowed names
                         │
client ── JSON lines ─┐  ▼                local worker processes
                     ├─ session ── router ───────────┬── fs
client ── HTTP POST ─┘     ▲         │  │            ├── git
    ▲                      │         │  └─ audit     └── web (offline)
    └── SSE reply ─────────┘         └─ operator terminal
```

**Who can ask?** The launcher chooses the profile. **What can run?** The catalog and argument checks narrow that profile. **What happened earlier?** A session owns the current taint bit, token buckets and remembered operator denials. **What survives exit?** Only the persisted log carries decision evidence into a subsequent run. The new process does not reconstruct taint or rate limits from it.

All line references below point to the final implementation. In a future checkout use the [snapshot commands](INDEX.md) to recover these exact versions.

## Before any client tool call

1. [The entry point](../../mcp_firewall/__main__.py) lines 7–23 selects the transport. [Policy](../../mcp_firewall/policy.py) lines 73–86 removes the optional capability token from the environment. When the token map is configured, a valid token can only reduce the grants. A client cannot put its own caller name in JSON to acquire permission.
2. [Gateway startup](../../mcp_firewall/router.py) lines 10–41 opens and verifies the audit log, constructs fresh state and starts each configured child. For each child, initialize consumes serial 1, the silent initialized notification consumes 2 and discovery consumes 3. Operators must trust these executables even for a dry run.
3. The worker advertises short names. The gateway qualifies them and intersects that list with its grants and recognized rules (policy lines 56–70). The [example profile](../../policy.json) yields `web.fetch`, `web.send`, `fs.read` and `git.status`. Although the filesystem worker also implements deletion, the example gives the client no grant for it.
4. The client runs a separate handshake. [Session.handle](../../mcp_firewall/rpc.py) lines 37–67 transitions through new, starting and ready. Client discovery then reads the cached catalog. At this point every worker is still at serial 3. Compare [chapter 9](009-96e123cfbba9.md), where discovery itself crossed the worker pipe.

## A real request, with both IDs

I sent the following after initialization and discovery in an isolated export. The demo workspace and configuration came from the pinned tree.

```json
{"jsonrpc":"2.0","id":"r7","method":"tools/call","params":{"name":"fs.read","arguments":{"path":"hello.txt"}}}
```

|Stage|Example value or consequence|Where to look|
|---|---|---|
|Frame|One UTF-8 line is below 65,536 bytes. Duplicate keys would be rejected.|rpc.py 8–30, 70–86|
|Session|The outer call retains the string `r7`. Only method and parameters reach dispatch.|rpc.py 49–67|
|Grant|The key `fs.read` is present. Its rule requires exactly one string `path`.|router.py 43–53|
|Normalize|The validator copies the mapping and replaces the relative input with the absolute path ending in `examples/workspace/hello.txt`.|policy.py 7–53|
|Budget|The default bucket starts with five credits. The first accepted attempt leaves four. The tier is READ_ONLY.|guard.py 35–46|
|Gate|The gate returns `allow` without a prompt.|approval.py 22–35|
|Record|The log receives a digest of the normalized arguments and the decision. The gateway waits for synchronization.|audit.py 53–73|
|Dispatch|The gateway splits `fs.read` into namespace `fs` and name `read`. The worker-side request has integer ID 4.|router.py 65–67, transport.py 50–67|
|Read|The demo reads up to 8,192 bytes. Here there are six bytes including the newline.|demo_tools.py 23–36|
|Release|The gateway checks the worker's ID, marks the session tainted and rebuilds the text blocks after scanning.|router.py 68–70, guard.py 20–32|

The child never needed to know the client's string ID. After checking the integer ID on the worker pipe, the gateway returned this reply.

```json
{"jsonrpc":"2.0","id":"r7","result":{"content":[{"type":"text","text":"hello\n"}]}}
```

A second request, `r8`, used `../policy.json`. Its proposed parent lies outside the chosen workspace. A missing final filename does not excuse that. The common-path comparison failed before the rate check. The gateway recorded `deny` and returned error `-32602`. The first record's digest became the second record's predecessor. The verifier returned the second digest. These two decisions demonstrate why [the order of operations](019-73fe160d3b56.md) matters.

## What if something breaks?

|Failure point|What the caller can conclude|
|---|---|
|Malformed incoming JSON|The message never entered the policy engine. There is no evaluated tool decision to log.|
|Unknown tool, failed schema, limit or denied prompt|Ordinarily a denial is logged and the worker sees no call. A generic error alone cannot identify the failing check.|
|Log fails before forwarding|The attempt stops. The log itself may lack a row or contain a write whose synchronization failed.|
|Worker dies after authorization|A recorded allowance can coexist with an error. The worker could have acted before losing its reply. Automatic replay risks a duplicate mutation.|
|Result is unsupported or cannot be encoded|The worker may already have completed the operation. Filtering the reply does not undo it.|
|SSE delivery fails|The HTTP 202 acknowledged receipt. It said nothing about completion. See [chapter 29](029-b9d22b42e73a.md).|

Stdio carries requests and replies on two streams. Legacy HTTP/SSE accepts authenticated POSTs at a random per-session endpoint and delivers replies on the original GET stream. Both feed the same ordered decision path. Serial service simplifies taint ordering and response matching. A slow terminal decision also delays other traffic. The implementation has no multi-client scheduling guarantee.

## Exercise · predict the worker counters

Run this from a trusted, isolated export of `073ab5b`. The example launches the demo processes, writes a temporary audit log and injects a denying operator. The mock web worker has no external network behavior. Before running, predict how many times the operator gets asked, how many calls the web worker sees, and whether the two failed calls have different error codes.

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from mcp_firewall.approval import Gate
from mcp_firewall.router import Gateway
from mcp_firewall.audit import verify

cfg = json.loads(Path("policy.json").read_text())
questions = []

def deny(summary):
    questions.append(json.loads(summary)["tool"])
    return "d"

with TemporaryDirectory() as work:
    log = Path(work) / "audit"
    with Gateway(cfg, log, Gate(deny)) as g:
        base = {"jsonrpc": "2.0"}
        g.handle(dict(base, method="initialize", id=1))
        g.handle(dict(base, method="notifications/initialized"))
        calls = [("fs.read", {"path": "hello.txt"}),
                 ("web.send", {"url": "report"}),
                 ("web.send", {"url": "?password=sample"})]
        for i, (name, args) in enumerate(calls, 2):
            params = {"name": name, "arguments": args}
            answer = g.handle(dict(base, method="tools/call", params=params, id=i))
            print(i, answer.get("error", {}).get("code", "ok"), g.tainted)
        print({k: v.serial for k, v in g.workers.items()})
    print(questions)
    print([json.loads(row)["decision"] for row in log.read_text().splitlines()])
    print(len(verify(log)))
PY
```

<details>
<summary>Reveal the observed output and explanation</summary>

```text
2 ok True
3 -32602 True
4 -32602 True
{'web': 3, 'fs': 4, 'git': 3}
['web.send']
['allow', 'deny', 'deny']
64
```

The read succeeds and changes the session. The first send contains ordinary text, so the gate asks and receives a denial. The second send matches the credential pattern before it can reach the gate. Both attempts spend rate credit, both return the same generic error, and neither advances the web worker. The final 64 counts hexadecimal characters in the verified head. Save a trusted head separately when you need to detect valid-prefix truncation.

**Change one assumption.** Predict what happens if you change only the injected answer to `"a"`. With the offline profile, the first send would reach the web worker and get an `approved` audit row. The second send would still fail before approval. Web serial would now be 4. To reason it out again, revisit [taint](022-5baeee705ec9.md), [approval](024-93921f64269b.md) and [the attack matrix](033-ff83d71fdd9c.md).
</details>

## What the evidence supports

During this walkthrough the pinned export passed 39 default-discovery tests and one separate loopback integration test. The latter used real HTTP connections and a mock gateway. The first sandboxed socket attempt was denied by the environment. It passed on rerun with loopback access. I also ran the read and denial trace above, the verifier, and the three-call exercise.

I recomputed the three **historical** p99 values from the saved pairs. Each run measured 10,000 calls after warm-up with five live workers and serial arrivals. Added p99 ranged from 1.030 to 1.710 ms. A total of 112 pairs reached or exceeded 2 ms. Peak gateway RSS reached 18,509,824 bytes, excluding workers. The 27 recorded checks include controls. These numbers give no worst-case deadline, production guarantee or bound on the entire process tree. See [the calculation](042-073ab5b0f8bd.md).

The next design decision depends on the deployment. A mutable filesystem requires stronger confinement at open time. A client that can reconnect freely can also reset session state. A worker with independent operating-system access can bypass the gateway's assumptions entirely. Review the [trust model](../SECURITY.md) before connecting real tools.
