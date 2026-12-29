import re

SECRET = re.compile(
    r"-----BEGIN [A-Z0-9 ]{0,40}PRIVATE KEY-----|(?:sk-|gh[pousr]_|github_pat_)[\w-]{8,}"
    r"|AKIA[A-Z0-9]{16}|(?:api[_-]?key|access[_-]?token|password|secret)\s*[:=]"
    r"|bearer\s+\S+", re.I)


def sensitive(value):
    for _ in range(3):
        if SECRET.search(value):
            return True
        if "%" not in value:
            return False
        from urllib.parse import unquote
        value = unquote(value)
    return bool(SECRET.search(value) or re.search(r"%[\da-fA-F]{2}", value))


def sanitize(result):
    content = result.get("content")
    if not isinstance(content, list) or any(
            not isinstance(part, dict) or part.get("type") != "text"
            or not isinstance(part.get("text"), str) for part in content):
        raise ValueError
    texts = [part["text"] for part in content]
    if sensitive("".join(texts)):
        texts = ["[REDACTED]"]
    clean = {"content": [{"type": "text", "text": value} for value in texts]}
    if result.get("isError") is True:
        clean["isError"] = True
    return clean


class Budget:
    def __init__(self):
        self.buckets = {}

    def take(self, name, rule, now):
        rate = rule.get("rate", 2)
        capacity = rule.get("burst", 5)
        tokens, last = self.buckets.get(name, (capacity, now))
        available = min(capacity, tokens + (now - last) * rate)
        if available < 1:
            raise ValueError("rate limited")
        self.buckets[name] = (available - 1, now)
