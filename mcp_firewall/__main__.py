import sys
from .rpc import serve, decode
from .router import Gateway

with open(sys.argv[1], "rb") as config, Gateway(decode(config.read())) as gateway:
    serve(gateway, sys.stdin.buffer, sys.stdout.buffer)
