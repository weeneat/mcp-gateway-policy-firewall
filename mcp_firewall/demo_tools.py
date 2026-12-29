import sys
from .rpc import Session, serve


def text(value):
    return {"content": [{"type": "text", "text": value}]}


class Demo(Session):
    tools = {"web": {"fetch": ["url"], "send": ["url"]}, "fs": {"read": ["path"], "delete": ["path"]},
             "git": {"status": ["command"]}}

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
        fields = self.names[params["name"]]
        if (not isinstance(args, dict) or set(args) != set(fields)
                or not all(isinstance(v, str) for v in args.values())):
            raise ValueError
        if self.group == "fs":
            if params["name"] == "delete":
                import os
                os.unlink(args["path"])
                return text("deleted")
            with open(args["path"], "rb") as source:
                return text(source.read(8192).decode(errors="replace"))
        if self.group == "git":
            import subprocess
            if args["command"] != "status":
                raise ValueError
            data = subprocess.check_output(["git", "--no-optional-locks", "status",
                                            "--short", "-uno"], timeout=3)
            return text("git status\n" + data[:8192].decode(errors="replace"))
        return text("untrusted: " + args["url"])


if __name__ == "__main__":
    serve(Demo(sys.argv[1]), sys.stdin.buffer, sys.stdout.buffer)
