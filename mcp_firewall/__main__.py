import sys
from .rpc import serve, decode
from .router import Gateway

with open(sys.argv[1], "rb") as config, Gateway(decode(config.read()), sys.argv[2]) as gateway:
    serve(gateway, sys.stdin.buffer, sys.stdout.buffer)
