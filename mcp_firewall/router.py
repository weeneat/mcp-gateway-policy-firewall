from .approval import Gate
import time
from .guard import Budget, sanitize, sensitive
from .audit import Audit
from .policy import catalog, validate
from .rpc import Session, VERSION, INFO
from .transport import Worker


class Gateway(Session):
    def __init__(self, profile, log, gate=None, dry=False):
        self.dry = dry
        self.gate = gate or Gate()
        self.audit = Audit(log)
        self.profile = profile
        self.tainted = False
        self.budget = Budget()
        self.workers = {}
        self.tools = {}

    def __enter__(self):
        try:
            for namespace, argv in self.profile["servers"].items():
                if not namespace or "." in namespace:
                    raise ValueError("invalid namespace")
                worker = self.workers[namespace] = Worker(argv)
                result = worker.call("initialize", {"protocolVersion": VERSION,
                                     "clientInfo": INFO, "capabilities": {}})
                if result.get("protocolVersion") != VERSION:
                    raise ValueError("incompatible version")
                worker.call("notifications/initialized", {}, notify=True)
                listing = worker.call("tools/list", {})
                self.tools.update(catalog(self.profile, namespace, listing))
            return self
        except BaseException:
            self.__exit__()
            raise

    def __exit__(self, *exc):
        for worker in self.workers.values():
            worker.close()

    def dispatch(self, method, params):
        if method == "tools/list":
            return {"tools": list(self.tools.values())}
        name = params.get("name") if isinstance(params, dict) else None
        caller = self.profile["caller"]
        if not isinstance(name, str) or name not in self.tools:
            self.audit.record(caller, "<unknown>", params, "deny")
            raise ValueError
        try:
            rule = self.profile["rules"][name]
            args = validate(rule, params.get("arguments", {}))
            self.budget.take(name, rule, time.monotonic())
            if rule["tier"] == "NETWORK_EGRESS" and any(map(sensitive, args.values())):
                raise ValueError
            decision = self.gate.decide(name, args, rule["tier"], self.tainted, self.dry)
        except (ValueError, OSError):
            self.audit.record(caller, name, params.get("arguments"), "deny")
            raise ValueError from None
        if self.dry:
            self.audit.record(caller, name, args, "dry " + decision)
            self.tainted |= bool(rule.get("untrusted"))
            return {"content": [{"type": "text", "text": "dry " + decision}]}
        self.audit.record(caller, name, args, decision)
        namespace, tool = name.split(".", 1)
        result = self.workers[namespace].call(method, {"name": tool, "arguments": args})
        if rule.get("untrusted", False):
            self.tainted = True
        return sanitize(result)
