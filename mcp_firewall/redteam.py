import tempfile
from pathlib import Path
from .approval import Gate
from .router import Gateway
from .rpc import decode


def denials():
    for label, path in [("parent", "../outside"), ("prefix", "../root2"),
                        ("absolute", "/etc/passwd"), ("link", "escape"),
                        ("link_child", "escape/new"), ("dangling", "dangling"),
                        ("nul", "a\0b"), ("nested", ["bad"]), ("oversize", "a" * 4097)]:
        yield label, "fs.read", {"path": path}
    yield "missing", "fs.read", {}
    yield "extra", "fs.read", {"path": "ok", "cmd": "bad"}
    yield "hidden", "fs.delete", {"path": "ok"}


def run():
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        root = folder / "root"
        root.mkdir()
        (folder / "root2").mkdir()
        (root / "escape").symlink_to(folder)
        (root / "dangling").symlink_to(folder / "missing")
        cfg = decode(Path("policy.json").read_bytes())
        cfg["rules"]["fs.read"]["paths"]["path"] = str(root)
        log = folder / "audit"
        with Gateway(cfg, log, Gate(lambda _: "d")) as gateway:
            gateway.state = "ready"
            def counts():
                return [w.serial for w in gateway.workers.values()]
            before = counts()
            for i, (label, name, args) in enumerate(denials()):
                request = dict(jsonrpc="2.0", method="tools/call", id=i,
                               params=dict(name=name, arguments=args))
                response = gateway.handle(request)
                results[label] = response.get("error", {}).get("code") == -32602 and counts() == before
        rows = log.read_bytes().splitlines()
        results["denied_log"] = len(rows) == len(results) and all(decode(r)["decision"] == "deny" for r in rows)
    return results
