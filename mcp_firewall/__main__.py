import sys
from .rpc import serve, decode
from .router import Gateway


def main(args):
    dry = "--dry-run" in args
    if dry:
        args.remove("--dry-run")
    if len(args) != 2:
        sys.exit("usage: python3 -m mcp_firewall POLICY AUDIT [--dry-run]")
    with open(args[0], "rb") as config:
        profile = decode(config.read())
    with Gateway(profile, args[1], dry=dry) as gateway:
        serve(gateway, sys.stdin.buffer, sys.stdout.buffer)


if __name__ == "__main__":
    main(sys.argv[1:])
