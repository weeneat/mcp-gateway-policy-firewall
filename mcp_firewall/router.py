from .policy import catalog, validate
from .rpc import Session, VERSION, INFO
from .transport import Worker


class Gateway(Session):
    def __init__(self, profile):
        self.profile = profile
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
        if not isinstance(params, dict):
            raise ValueError
        name = params.get("name")
        if not isinstance(name, str) or name not in self.tools:
            raise ValueError
        args = validate(self.profile["rules"][name], params.get("arguments", {}))
        namespace, tool = name.split(".", 1)
        return self.workers[namespace].call(method, {"name": tool, "arguments": args})
