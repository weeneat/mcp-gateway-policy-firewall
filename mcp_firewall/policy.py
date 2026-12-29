import os
import re

TIERS = {"READ_ONLY", "LOCAL_WRITE", "NETWORK_EGRESS", "DESTRUCTIVE"}


def validate(rule, args):
    schema = rule["schema"]
    props = schema["properties"]
    required = schema.get("required", [])
    if (rule["tier"] not in TIERS or schema["type"] != "object"
            or schema.get("additionalProperties") is not False
            or schema.keys() - {"type", "properties", "required", "additionalProperties"}
            or not isinstance(args, dict) or args.keys() - props.keys()
            or not set(required) <= args.keys()):
        raise ValueError
    for key, spec in props.items():
        if spec.keys() - {"type", "enum", "pattern", "maxLength"} or spec["type"] != "string":
            raise ValueError
        if key in args:
            value = args[key]
            if (not isinstance(value, str) or "\0" in value
                    or len(value) > spec.get("maxLength", 4096)
                    or ("enum" in spec and value not in spec["enum"])
                    or ("pattern" in spec and not re.fullmatch(spec["pattern"], value))):
                raise ValueError
    clean = args.copy()
    for key, root in rule.get("paths", {}).items():
        if key in args:
            clean[key] = jail(root, args[key])
    return clean


def jail(root, path):
    root = os.path.realpath(root, strict=True)
    candidate = os.path.join(root, path)
    try:
        target = os.path.realpath(candidate, strict=True)
    except FileNotFoundError:
        parent, leaf = os.path.split(candidate)
        if leaf in ("", ".", "..") or os.path.islink(candidate):
            raise ValueError
        target = os.path.join(os.path.realpath(parent, strict=True), leaf)
    if os.path.commonpath([root, target]) != root:
        raise ValueError
    return target
