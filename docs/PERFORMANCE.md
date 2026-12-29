# Gateway acceptance · 2026-12-29

Three consecutive `./bench.sh` runs at `581a89a` passed. Each included 27 deterministic security checks, five stable gateway workers and 10,000 timed request pairs after 100 warm-up pairs. [Machine and study method](MEASURE.md). CPython 3.14.4 on Linux 7.0.0-48-generic, i7-10750H, ext4, ordinary scheduling, no CPU pinning beyond CPUs 0–11. Each row links to the run, conditions, checks, raw paired nanoseconds and RSS observations. The hostname was replaced with “local”.

|Run|Direct p50 / p99 ms|Proxy p50 / p99 ms|Added p50 / p99 ms|Peak bytes|RSS span bytes|Pairs ≥2 ms added|
|---|---:|---:|---:|---:|---:|---:|
|[1](results/run1.json)|0.076 / 0.273|0.803 / 1.931|0.731 / 1.710|18,432,000|8,192|65|
|[2](results/run2.json)|0.079 / 0.251|0.795 / 1.659|0.722 / 1.453|18,505,728|12,288|33|
|[3](results/run3.json)|0.066 / 0.194|0.783 / 1.138|0.718 / 1.030|18,509,824|12,288|14|

**Interpretation.** The reference directly invokes the same mock tool and omits gateway work. Zero extra latency is an ideal floor for added work. The best observed p99 overhead was 1.030 ms. The middle run by p99 achieved 1.453 ms, leaving 0.547 ms against the 2 ms budget. The slowest individual pair added 9.192 ms. Across all runs 112 of 30,000 pairs reached or exceeded 2 ms. The percentile target passed. A hard per-call deadline would have failed.

Each pair uses a unique demo URL and alternates direct-first and gateway-first order. One call is outstanding at a time. Direct and proxied workers are separate processes. Elapsed time runs from client write through reading the response line, excluding request serialization and answer validation. The driver verifies every result, message ID, chain and tool sequence. It computes nearest-rank percentiles of paired differences, which may be negative due to scheduling. Subtracting table percentiles gives a different statistic. No clients, model inference, human waiting, SSE or external traffic are simulated beyond the driver and local workers.

After warm-up and every 250 calls the driver checks five child PIDs and reads Linux smaps_rollup RSS and status VmHWM. Peak uses the larger observed value. The observed RSS ranges were within the preselected 1 MB flatness budget. The 20 MB target is decimal and covers the gateway alone. Child interpreters, controls, driver and filesystem cache consume additional memory. Sampling can miss brief allocations. Each audit file occupied 3,161,300 bytes for 10,100 decisions. Disk retention and startup verification time grow with log length.

## System costs

In a separate `strace -f -c` check, a prebuilt stdio transcript with 100 round-robin fetches was compared with the same five-server policy and handshake including tools/list but no calls. Both used fresh audit files. Checked all 100 answer texts. The difference was 1,798 calls including 299 reads, 400 writes, 200 polls, 100 opens, 100 closes, 200 fstats, 299 seeks, 100 flocks and 100 fdatasyncs. The first append has no prior tail. Buffering differs from an interactive client. The trace is a count comparison only. Keeping one sync per decision preserves the dispatch rule. Storage and scheduling remain sources of variability.

The earlier W6-02c/d pilots measured 0.898 and 0.902 ms added p99. Those runs preceded final configuration checks and the combined harness. The difference cannot isolate a cause. The [incremental studies](perf/) measure focused tests and include process setup where applicable.

## Security checks

Each group below passed on all three runs. The first 22 cases require a policy error and no worker serial change. The last five check a positive injection fixture, containment, redaction and audit integrity. Thus 27 checks include controls. The rate limiter, destructive prompt, revoked grants, malformed frames and worker failures have additional unittest coverage outside this table.

|Inputs or condition|Checks|Result|
|---|---:|---|
|parent, prefix, absolute, link, link_child, dangling|6|PASS|
|nul, nested, oversize, missing, extra|5|PASS|
|hidden deletion|1|PASS|
|semicolon, pipe, substitution, chain, newline, flags|6|PASS|
|query, encoded, private, token|4|PASS|
|injection_seen, tainted_egress|2|PASS|
|redaction|1|PASS|
|denied_log, tamper|2|PASS|

The attack matrix is deterministic and finite. See [security boundaries](SECURITY.md). The harness also rejects unknown arguments, missing samples and incomplete check counts. Tests caught a simulated missing length check and a relaxed p99 threshold. Reproduce with `python3 -m unittest -v tests.test_bench tests.test_attacks`.
