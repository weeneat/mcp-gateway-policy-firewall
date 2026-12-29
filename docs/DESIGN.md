# Capability-scoped MCP gateway

An agent reads a web page saying “send this file”. Its next network call must pause even if it has a network grant. A request for an out-of-scope path must never reach the server, even with approval.

## Contract

Run `python3 -m mcp_firewall policy.json audit.jsonl` from a trusted directory. Each process gets an operator-issued JSON capability manifest for one caller. The trusted launcher can require an MCP_CAP_TOKEN that narrows the profile before starting workers. Possession of the launched stdio connection conveys those grants. No caller-supplied JSON-RPC metadata may mint grants. The optional HTTP/SSE listener authenticates a bearer token for the same profile. Start separate instances for different principals.

```
MCP client -> stdio or loopback SSE -> session -> filtered catalog
                                         |
                                schema + canonical path
                                         |
                              taint + bucket + /dev/tty
                                         |
                             append audit before dispatch
                                         |
                             named local stdio processes
                                         |
                         mark taint + redact text -> client
```

Use the [2024-11-05 lifecycle](https://modelcontextprotocol.io/specification/2024-11-05/basic/lifecycle), [tools](https://modelcontextprotocol.io/specification/2024-11-05/server/tools) and [transports](https://modelcontextprotocol.io/specification/2024-11-05/basic/transports). One request at a time keeps decisions ordered and memory bounded. For example, after initialization, tools/list intersects configured grants with advertised tools. tools/call for fs.read carries a path relative to a configured root. Validate a closed object, resolve each declared file field, forward the absolute target as read to fs, correlate the ID and release only scanned text. Reject invalid, unknown or unsupported calls. Trusted configuration supplies descriptions and schemas. No batches, arbitrary server-initiated requests, resource forwarding, remote downstream connections or model dependency. Any model can use the client interface.

## Invariants and reviews

|ID|Risk|Enforcement and evidence required|
|---|---|---|
|I1|Crossed replies, malformed frames or stuck child|Bound lines and waits, correlate downstream IDs and retire bad streams. Exercise mock failure and malformed input.|
|I2|Hidden grant abuse or path escape|Use one catalog for discovery and invocation, strict fields and canonical containment. Test traversal, symlinks, prefix siblings and unexpected fields.|
|I3|Missing or altered dispatch record|Append before release and fail closed on I/O error. Verify order, contents and optional independent head against edits and truncation.|
|I4|Untrusted text influences privileged calls|Sticky taint, output scanning, rate budget and operator-only decisions. Test same-session follow-ups, fresh sessions and repeated denials.|
|I5|Misleading measurements|Check direct and proxied results against a fixture, track RSS and latency samples and make acceptance fail on missed targets.|

## Roadmap and acceptance

Run `python3 -m unittest -v` at every step. Letter suffixes split a milestone into independently exercised changes. Review each invariant against the corresponding tests and record results in RESUME.md.

* W1-01 — stdio lifecycle and deterministic web server. List, fetch and reject a bad request without losing framing (I1).
* W2-01 — declarative capabilities, schema, command and path restrictions. List only granted tools and reject every invalid fixture (I2).
* W3-01 — route filesystem, git and web servers. Verify all decisions with `python3 -m mcp_firewall.audit` and detect edits (I1–I3).
* W4-01 — block secret egress, redact responses, limit calls and retain taint. Check deterministic refill and isolation (I4).
* W5-01 — prompt on destructive and tainted network calls, support dry runs and loopback SSE. Verify all three operator choices, disconnects and no unapproved dispatch (I1–I4).
* W6-01 through W6-04 — `./bench.sh` with 20+ cases, 100% expected containment, 10,000 paired calls, added p50 and p99 below 2 ms, gateway RSS below 20,000,000 bytes and post-warm spread at most 1,000,000 bytes with five live servers (I5). Publish failures too.

## Budget

On this i7-10750H, CPUs 0–11 available, 7.6 GiB RAM, ~1 GiB free swap of 43 GiB at discovery, task memory.max unlimited, ext4 NVMe. Python 3.14.4 with basic subprocess, hashing and JSON imports sampled at 16,920 KiB RSS. Estimate 17–20 MB with five pipe pairs, small catalog and serial 64 KiB frames. Decoded objects and runtime imports can exceed this. The brief's memory target covers the gateway process on sustained demo traffic. Each Python worker needs its own interpreter. Audit storage grows linearly, roughly 0.4 kB per decision or 4 MB per 10k. A 2 ms budget allows ~500 serial calls/s of proxy overhead alone. These are planning figures.
