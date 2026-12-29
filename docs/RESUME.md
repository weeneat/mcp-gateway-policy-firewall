# MCP firewall evidence

## Demonstrated work

* Built a Python MCP gateway routing three local tool servers with filtered discovery, token-scoped grants, canonical path validation, session taint, rate limits and terminal approvals.
* Implemented a SHA-256 audit chain with verification against an external head and tested 27/27 deterministic security checks including control cases.
* Measured 1.030–1.710 ms added p99 latency and at most 18.51 MB gateway RSS across three 10,000-pair serial stdio runs with five mock workers. [Results](PERFORMANCE.md)

## Targets

W6-01 percentile, gateway memory, flatness and deterministic containment thresholds passed locally. Individual calls can exceed 2 ms. Production performance, adversarial completeness and whole-process-tree memory remain outside these claims.

## Skills

* Python subprocess management, bounded stdio framing and legacy HTTP/SSE (W1, W5).
* Capability policy, schema validation, path containment, taint and rate controls (W2–W5).
* Audit integrity, failure injection, paired latency studies and Linux RSS measurement (W3, W6).

## Evidence log

* 2026-12-29 W1-01a — rpc: reject ambiguous or oversized JSON frames. 1 test passed including `tests.test_rpc`. Local fixture only. [Study](perf/001-W1-01a.md).

* 2026-12-29 W1-01b — tools: measure checked workloads separately from profiling. 1 test passed including `tests.test_rpc`. Local fixture only. [Study](perf/002-W1-01b.md).

* 2026-12-29 W1-01c — rpc: require initialization before tool dispatch. 2 tests passed including `tests.test_rpc`. Local fixture only. [Study](perf/003-W1-01c.md).

* 2026-12-29 W1-01d — rpc: serve newline requests and recover from malformed input. 3 tests passed including `tests.test_rpc.Frames.test_stdio`. Local fixture only. [Study](perf/004-W1-01d.md).

* 2026-12-29 W1-01e — demo: return deterministic untrusted web text. 4 tests passed including `tests.test_demo`. Local fixture only. [Study](perf/005-W1-01e.md).

* 2026-12-29 W1-01f — transport: bound pipe reads and writes by deadline. 5 tests passed including `tests.test_pipe`. Local fixture only. [Study](perf/006-W1-01f.md).

* 2026-12-29 W1-01g — transport: retire workers on mismatched response IDs. 6 tests passed including `tests.test_pipe.Pipe.test_mismatch`. Local fixture only. [Study](perf/007-W1-01g.md).

* 2026-12-29 W1-01h — router: proxy tool discovery and calls over stdio. 7 tests passed including `tests.test_gateway`. Local fixture only. [Study](perf/008-W1-01h.md).

* 2026-12-29 W2-01a — policy: validate closed string schemas and argument allowlists. 8 tests passed including `tests.test_policy`. Local fixture only. [Study](perf/009-W2-01a.md).

* 2026-12-29 W2-01b — policy: resolve file targets before enforcing workspace containment. 9 tests passed including `tests.test_policy.Policy.test_jail`. Local fixture only. [Study](perf/010-W2-01b.md).

* 2026-12-29 W2-01c — policy: intersect grants with server tools and restrict command fields. 11 tests passed including `tests.test_policy`. Local fixture only. [Study](perf/011-W2-01c.md).

* 2026-12-29 W2-01d — router: enforce the same profile on discovery and dispatch. 12 tests passed including `tests.test_gateway`. Local fixture only. [Study](perf/012-W2-01d.md).

* 2026-12-29 W3-01a — router: launch and address multiple namespaced workers. 13 tests passed including `tests.test_gateway.Proxy.test_routes`. Local fixture only. [Study](perf/013-W3-01a.md).

* 2026-12-29 W3-01b — demo: route file reads and fixed git status commands. 14 tests passed including `tests.test_gateway`. Local fixture only. [Study](perf/014-W3-01b.md).

* 2026-12-29 W3-01c — audit: verify canonical records against an external head. 15 tests passed including `tests.test_audit.Chain.test_anchor`. Local fixture only. [Study](perf/015-W3-01c.md).

* 2026-12-29 W3-01d — audit: sync linked decision records with argument digests. 16 tests passed including `tests.test_audit.Chain.test_changed_decision`. Local fixture only. [Study](perf/016-W3-01d.md).

* 2026-12-29 W3-01e — audit: check concurrent writers and truncation with verifier CLI. 18 tests passed including `tests.test_audit.Chain.test_concurrent_writers`. Local fixture only. [Study](perf/017-W3-01e.md).

* 2026-12-29 W3-01f — router: require a synced audit decision before forwarding. 19 tests passed including `tests.test_gateway.Proxy.test_web`. Local fixture only. [Study](perf/018-W3-01f.md).

* 2026-12-29 W4-01a — taint: scan encoded secrets and release only inspected text. 20 tests passed including `tests.test_guard`. Local fixture only. [Study](perf/019-W4-01a.md).

* 2026-12-29 W4-01b — guard: meter each tool with a monotonic token bucket. 21 tests passed including `tests.test_guard.Guard.test_bucket`. Local fixture only. [Study](perf/020-W4-01b.md).

* 2026-12-29 W4-01c — router: block secret egress and retain session taint across calls. 22 tests passed including `tests.test_gateway.Proxy.test_taint`. Local fixture only. [Study](perf/021-W4-01c.md).

* 2026-12-29 W5-01a — approval: prompt on the controlling terminal and remember denials. 23 tests passed including `tests.test_approval`. Local fixture only. [Study](perf/022-W5-01a.md).

* 2026-12-29 W5-01b — router: require one-time consent for destructive operations. 24 tests passed including `tests.test_gateway.Proxy.test_consent`. Local fixture only. [Study](perf/023-W5-01b.md).

* 2026-12-29 W5-01c — cli: simulate policy and taint without forwarding tool calls. 25 tests passed including `tests.test_gateway.Proxy.test_dry`. Local fixture only. [Study](perf/024-W5-01c.md).

* 2026-12-29 W5-01d — sse: validate bearer credentials and bounded JSON bodies. 26 tests passed including `tests.test_sse`. Local fixture only. [Study](perf/025-W5-01d.md).

* 2026-12-29 W5-01e — sse: close session resources when the event stream disconnects. 27 tests passed including `tests.test_sse`. Local fixture only. [Study](perf/026-W5-01e.md).

* 2026-12-29 W5-01f — sse: announce an authenticated event endpoint. 28 tests passed including `tests.test_sse.Transport.test_get`. Local fixture only. [Study](perf/027-W5-01f.md).

* 2026-12-29 W5-01g — sse: deliver JSON replies only to the active session. 29 tests passed including `tests.test_sse.Transport.test_post`. Local fixture only. [Study](perf/028-W5-01g.md).

* 2026-12-29 W5-01h — sse: verify the loopback stream with a real HTTP client. 29 tests passed including `tests.test_sse`. Local fixture only. [Study](perf/029-W5-01h.md).

* 2026-12-29 W5-01i — cli: expose authenticated loopback SSE as an alternative transport. 30 tests passed including `tests.test_sse`. Local fixture only. [Study](perf/030-W5-01i.md).

* 2026-12-29 W6-01a — redteam: verify path and schema denials against live workers. 31 tests passed including `tests.test_attacks`. Local fixture only. [Study](perf/031-W6-01a.md).

* 2026-12-29 W6-01b — redteam: exercise command injection, secret leakage and follow-up calls. 31 tests passed including `tests.test_attacks`. Local fixture only. [Study](perf/032-W6-01b.md).

* 2026-12-29 W6-02a — bench: reject miscorrelated benchmark responses. 32 tests passed including `tests.test_bench`. Local fixture only. [Study](perf/033-W6-02a.md).

* 2026-12-29 W6-02b — bench: validate exact tool text and sample Linux worker memory. 32 tests passed including `tests.test_bench`. Local fixture only. [Study](perf/034-W6-02b.md).

* 2026-12-29 W6-02c — bench: pair 10000 direct and proxied calls and track RSS. 33 tests passed including `tests.test_bench`. Local fixture only. [Study](perf/035-W6-02c.md).

* 2026-12-29 W6-02d — bench: verify audit order and fail incomplete or over-budget runs. 34 tests passed including `tests.test_bench.BenchTests`. Local fixture only. [Study](perf/036-W6-02d.md).

* 2026-12-29 W6-03a — policy: reject misspelled controls and undeclared path fields. 35 tests passed including `tests.test_policy`. Local fixture only. [Study](perf/037-W6-03a.md).

* 2026-12-29 W6-03b — policy: scope session capabilities to an operator-issued token. 36 tests passed including `tests.test_policy.Policy.test_tokens`. Local fixture only. [Study](perf/038-W6-03b.md).

* 2026-12-29 W6-03c — test: exercise randomized path boundaries and identifier isolation. 38 tests passed including `tests.test_policy.Policy.test_random`. Local fixture only. [Study](perf/039-W6-03c.md).

* 2026-12-29 W6-04a — bench: run containment and latency checks from one command. 39 tests passed including `tests.test_bench`. Local fixture only. [Study](perf/040-W6-04a.md).


## Final review · 2026-12-29

* I1 — tested malformed input, mismatched IDs, timeout, initialization, namespacing and disconnect. Live loopback CLI probe rejected an unauthenticated GET, then discovered tools, returned hello.txt and denied traversal under a single authenticated session.
* I2 — reviewed direct and hidden calls, closed schemas, credentials and 128 seeded path cases. Stable tree assumption remains essential.
* I3 — checked edits, concurrent writers, missing log and truncation with an independent anchor. Audit records authorization before execution.
* I4 — exercised redaction, sticky taint, bucket boundaries, temporary file deletion with explicit consent, dry runs and session denials. A pseudo-terminal smoke test returned the operator's deny choice.
* I5 — three complete acceptance runs at 581a89a. See [raw results](results/) and [thresholds](PERFORMANCE.md). The full offline suite contained 39 tests plus one explicit loopback integration test.
