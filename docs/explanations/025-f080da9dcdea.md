# f080da9 · Simulate the decision and carry its consequences forward

Try two dry-run calls, `web.fetch("hello")` followed by `web.send("hello")`. No page is fetched. Should the second decision still require approval?

**cli: simulate policy and taint without forwarding tool calls (W5-01c)** · Parent `93921f6`. The parent could consult an operator and then invoke a real tool. This revision makes policy rehearsal possible. It models what the session would remember if an untrusted tool had returned content.

## Where simulation begins

`mcp_firewall/__main__.py` lines 6–19 replace execution at import time with a callable `main` and a module entry guard. The caller passes a slice of the argument list. The function detects and removes one `--dry-run` flag, checks that the policy and log paths remain, reads and decodes the configuration, then runs the stdio loop with `dry` passed to the gateway. A duplicate flag leaves extra arguments and triggers usage output.

`mcp_firewall/router.py` lines 11–34 store the flag but still launch and initialize workers and discover their tools. This detail matters. Rehearsing policy still runs trusted server executables. Validation, token spending and egress scanning also run before the dry branch in lines 51–64.

1. For `web.fetch`, the gate returns `allow`. The router records `dry allow`, sets taint and returns a text block. The early return skips the worker exchange.
2. In `mcp_firewall/approval.py` lines 22–30, the tainted send fails the automatic-allow test. The dry check now returns `needs approval` before the terminal prompt. The router prefixes the decision with `dry`.
3. `self.tainted |= bool(rule.get("untrusted"))` computes Boolean OR and stores the result. A later trusted operation cannot erase an earlier taint. Ignoring simulated state would incorrectly predict an automatic allowance for the send.

Invalid calls still follow the ordinary `deny` exception path. A simulated approval requirement makes no prediction about the operator's eventual answer.

## Check the side effects

Ran in an isolated export of `f080da9`. One test passed.

```sh
python3 -B -m unittest -v tests.test_gateway.Proxy.test_dry
```

`tests/test_gateway.py` lines 110–118 check both messages and the unchanged web worker serial. The test constructs the gateway directly, leaving CLI flag parsing untested. `docs/RESUME.md` line 63 records 25 tests. `docs/perf/024-W5-01c.md` lines 3–20 report a 50.840 ms warm median for this test including worker setup and log writes. Removing the taint update changed the second result to `dry allow`. Next the same session logic gains an HTTP transport.

## Check yourself

1. Would repeating the dry run consume rate tokens inside one session?
2. Could this mode test whether the worker would accept the forwarded body?

**Answers.** 1. Yes, the bucket runs before the early return. 2. No. Discovery succeeds independently of executing a particular call.

---

[← 24](024-93921f64269b.md) · [Reading order](INDEX.md) · [26 →](026-b65028ac8ef1.md)

<!-- project-explain: f080da9dcdeaa851561d01a5619aa1a8ae41faeb -->
