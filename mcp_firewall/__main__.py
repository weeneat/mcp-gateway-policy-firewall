from .policy import scope
import sys
from .rpc import serve, decode
from .router import Gateway


def main(args):
    dry = "--dry-run" in args
    if dry:
        args.remove("--dry-run")
    port = None
    if len(args) == 4 and args[2] == "--sse":
        port = int(args.pop())
        args.pop()
    if len(args) != 2:
        sys.exit("usage: python3 -m mcp_firewall POLICY AUDIT [--dry-run] [--sse PORT]")
    with open(args[0], "rb") as config:
        profile = scope(decode(config.read()))
    if port is not None:
        from .sse import serve as listen
        return listen(port, lambda: Gateway(profile, args[1], dry=dry))
    with Gateway(profile, args[1], dry=dry) as gateway:
        serve(gateway, sys.stdin.buffer, sys.stdout.buffer)


if __name__ == "__main__":
    main(sys.argv[1:])
