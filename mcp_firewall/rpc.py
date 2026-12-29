import json

LIMIT = 65536
VERSION = "2024-11-05"
INFO = {"name": "firewall", "version": "1"}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def decode(data):
    if len(data) > LIMIT:
        raise ValueError("too large")
    try:
        obj = json.loads(data.decode("utf8"), object_pairs_hook=unique)
        json.dumps(obj, allow_nan=False, ensure_ascii=False).encode()
        return obj
    except RecursionError as error:
        raise ValueError("too deep") from error


def frame(obj):
    data = (json.dumps(obj, ensure_ascii=False, allow_nan=False) + "\n").encode()
    if len(data) > LIMIT:
        raise ValueError("too large")
    return data


def error(key, code, message):
    return {"jsonrpc": "2.0", "id": key, "error": {"code": code, "message": message}}


class Session:
    state = "new"

    def handle(self, req):
        if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(
                req.get("method"), str) or type(req.get("id", 0)) not in (str, int):
            return error(None, -32600, "invalid request")
        method, params = req["method"], req.get("params", {})
        if "id" not in req:
            if method == "notifications/initialized" and self.state == "starting":
                self.state = "ready"
            return None
        key = req["id"]
        if method == "initialize" and self.state == "new" and isinstance(params, dict):
            result = {"protocolVersion": VERSION, "capabilities": {"tools": {}},
                      "serverInfo": INFO}
            self.state = "starting"
        elif method == "ping":
            result = {}
        elif self.state != "ready":
            return error(key, -32600, "session not ready")
        elif method in ("tools/list", "tools/call"):
            try:
                result = self.dispatch(method, params)
            except ValueError:
                return error(key, -32602, "invalid or denied")
            except OSError:
                return error(key, -32603, "gateway unavailable")
        else:
            return error(key, -32601, "unknown method")
        return {"jsonrpc": "2.0", "id": key, "result": result}


def serve(session, source, sink):
    while data := source.readline(LIMIT + 1):
        try:
            request = decode(data)
        except ValueError:
            reply = error(None, -32700, "parse error")
        else:
            reply = session.handle(request)
        if reply is not None:
            try:
                output = frame(reply)
            except (ValueError, RecursionError):
                output = frame(error(None, -32603, "response too large"))
            sink.write(output)
            sink.flush()
        if len(data) > LIMIT:
            break
