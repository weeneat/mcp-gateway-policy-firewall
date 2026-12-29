from .policy import catalog, validate
from .rpc import Session, VERSION, INFO
from .transport import Worker


class Gateway(Session):
    def __init__(self, profile):
        self.profile = profile
        self.namespace, self.argv = next(iter(profile["servers"].items()))

    def __enter__(self):
        self.worker = Worker(self.argv)
        try:
            result = self.worker.call("initialize", {"protocolVersion": VERSION,
                                      "clientInfo": INFO, "capabilities": {}})
            if result.get("protocolVersion") != VERSION:
                raise ValueError("incompatible version")
            self.worker.call("notifications/initialized", {}, notify=True)
            listing = self.worker.call("tools/list", {})
            self.tools = catalog(self.profile, self.namespace, listing)
            return self
        except BaseException:
            self.worker.close()
            raise

    def __exit__(self, *exc):
        self.worker.close()

    def dispatch(self, method, params):
        if method == "tools/list":
            return {"tools": list(self.tools.values())}
        if not isinstance(params, dict):
            raise ValueError
        name = params.get("name")
        if not isinstance(name, str) or name not in self.tools:
            raise ValueError
        args = validate(self.profile["rules"][name], params.get("arguments", {}))
        return self.worker.call(method, {"name": name.split(".", 1)[1], "arguments": args})
