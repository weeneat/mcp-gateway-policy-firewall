# be1beaa · Decide which reply a timer belongs to

Suppose request 1 receives a perfectly formed answer for request 2 in 40 microseconds. Should the benchmark retain that sample?

Parent `ff83d71` exercised the gateway's decisions. Commit `be1beaa`, “bench: reject miscorrelated benchmark responses (W6-02a)”, starts a separate client whose first responsibility is to pair requests with the right answers.

## Follow a measured exchange

`mcp_firewall/bench.py` lines 1–6 identify the direct control as the web demo launched by the current Python interpreter. At this revision the module defines helpers. Running the module alone does not yet start a benchmark.

In `request` (lines 9–18), asking for `tools/list` with ID `1` produces a JSON object containing the JSON-RPC version, method, parameters and identifier. The client serializes it, appends a newline and encodes the string to bytes before starting the nanosecond counter. A Python stream can buffer a write in memory. Flushing makes the request available to the reader waiting at the other end of the pipe. A notification has no ID, so the function returns immediately after flushing. Waiting for a reply to that notification could stall the client.

Lines 19–26 read at most 1,048,576 bytes, then stop timing before parsing. This is elapsed time, including time the client spent waiting to be scheduled. A byte cap alone cannot stop a quiet child from blocking the read. JSON encoding and parsing require work and storage proportional to message size outside that interval.

The integer type check excludes a subtle case. Python compares `True == 1` as true, so dictionary equality alone could accept a Boolean identifier. A second check constructs the expected envelope using the original ID and the returned result. An error, missing result, extra field or wrong ID fails. An incorrect result with the correct ID can still pass.

## Put the client into service

`initialize` (lines 29–38) negotiates version `2024-11-05` as request 1, sends the initialized notification, then requests the tool list as request 2. A set inclusion check allows extra advertised tools while requiring all names needed for the experiment.

I ran the following in an isolated copy of `be1beaa`. One test passed.

```sh
python3 -B -m unittest -v tests.test_bench
```

In `tests/test_bench.py` lines 7–12 the test object itself stands in for a process. Its streams are in-memory byte buffers, one preloaded with reply 2. Sending request 1 must raise `ValueError`. `docs/perf/033-W6-02a.md` lines 8–20 report a 0.086 ms median over seven warm test runs. The assertion failed when the expected ID was copied from the reply. `docs/RESUME.md` line 81 records 32 suite tests. Real pipe timings and content verification remain ahead.

## Check your understanding

1. Would an empty object under `result` with the correct ID satisfy `request`?
2. How would multiple simultaneous requests change the client?

**Answers.** 1. Yes. The caller must validate the payload. 2. Track each outstanding ID and its own start time, then match arriving replies by ID.

---

[← 33](033-ff83d71fdd9c.md) · [Reading order](INDEX.md) · [35 →](035-844cd0c2a7fa.md)

<!-- project-explain: be1beaa49f9b30fd7b692c4971a1fd229dfb1d7e -->
