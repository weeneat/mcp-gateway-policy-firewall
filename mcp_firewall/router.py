from .rpc import Session, VERSION, INFO
from .transport import Worker


class Gateway(Session):
    def __init__(self, argv):
        self.argv = argv

    def __enter__(self):
        self.worker = Worker(self.argv)
        try:
            result = self.worker.call("initialize", {"protocolVersion": VERSION,
                                      "clientInfo": INFO, "capabilities": {}})
            if result.get("protocolVersion") != VERSION:
                raise ValueError("incompatible version")
            self.worker.call("notifications/initialized", {}, notify=True)
            return self
        except BaseException:
            self.worker.close()
            raise

    def __exit__(self, *exc):
        self.worker.close()

    def dispatch(self, method, params):
        return self.worker.call(method, params)
