import sys
from .rpc import serve
from .router import Gateway

with Gateway([sys.executable, "-m", "mcp_firewall.demo_tools", "web"]) as gateway:
    serve(gateway, sys.stdin.buffer, sys.stdout.buffer)
