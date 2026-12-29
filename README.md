# MCP policy firewall

Run `python3 -m unittest -v tests.test_gateway` for the stdio demo. It initializes, discovers a mock web tool and checks its result through the gateway. See [design](docs/DESIGN.md) and [evidence](docs/RESUME.md).
Run `python3 -m mcp_firewall policy.json audit.jsonl` for a profile granting web.fetch. Closed schema, command and canonical path cases run in `python3 -m unittest tests.test_policy`.
The demo also exposes fs.read and git.status. Run `python3 -m mcp_firewall.audit audit.jsonl` to verify recorded decisions.
Run `python3 -m unittest tests.test_gateway.Proxy.test_taint` for secret redaction and the tainted web.send case.
Append `--dry-run` to simulate or `--sse 8765` to listen locally with MCP_SSE_TOKEN set to 64 random hex digits. Send it as a Bearer token to GET /sse and the announced POST endpoint.
