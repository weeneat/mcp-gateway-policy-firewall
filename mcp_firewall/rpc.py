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
