import sys
from .rpc import Session, serve


def text(value):
    return {"content": [{"type": "text", "text": value}]}


class Demo(Session):
    tools = {"web": {"fetch": ["url"]}}

    def __init__(self, group):
        self.group = group
        self.names = self.tools[group]

    def dispatch(self, method, params):
        if method == "tools/list":
            return {"tools": [
                {"name": name, "inputSchema": {"type": "object", "required": fields,
                 "properties": {k: {"type": "string"} for k in fields}}}
                for name, fields in self.names.items()]}
        if not isinstance(params, dict) or params.get("name") not in list(self.names):
            raise ValueError
        args = params.get("arguments")
        if not isinstance(args, dict) or not isinstance(args.get("url"), str):
            raise ValueError
        return text("untrusted: " + args["url"])


if __name__ == "__main__":
    serve(Demo(sys.argv[1]), sys.stdin.buffer, sys.stdout.buffer)
