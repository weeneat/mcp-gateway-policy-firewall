import json
import select


def prompt(summary):
    try:
        with open("/dev/tty", "w") as out, open("/dev/tty") as source:
            print(summary, "\nApprove once [a] / Deny [d] / Always deny [x]? ",
                  end="", file=out, flush=True)
            if select.select([source], [], [], 60)[0]:
                return source.readline(32).strip()
    except (OSError, UnicodeError):
        pass
    return "d"


class Gate:
    def __init__(self, ask=prompt):
        self.ask = ask
        self.blocked = set()

    def decide(self, name, args, tier, tainted, dry=False):
        if name in self.blocked:
            raise ValueError
        if tier != "DESTRUCTIVE" and not (tainted and tier == "NETWORK_EGRESS"):
            return "allow"
        if dry:
            return "needs approval"
        summary = dict(tool=name, arguments=args, tier=tier, tainted=tainted)
        answer = self.ask(json.dumps(summary, ensure_ascii=True))
        if answer == "x":
            self.blocked.add(name)
        if answer != "a":
            raise ValueError
        return "approved"
