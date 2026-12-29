import os
import re

TIERS = {"READ_ONLY", "LOCAL_WRITE", "NETWORK_EGRESS", "DESTRUCTIVE"}


def validate(rule, args):
    schema = rule["schema"]
    props = schema["properties"]
    required = schema.get("required", [])
    keys = {"tier", "schema", "paths", "commands", "description", "untrusted", "rate", "burst"}
    guarded = set(rule.get("paths", {})) | set(rule.get("commands", []))
    if rule.keys() - keys or guarded - props.keys():
        raise ValueError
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
    for key in rule.get("commands", []):
        if key in args and not re.fullmatch(r"[a-zA-Z0-9_./ -]+", args[key]):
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


def catalog(profile, namespace, listing):
    grants = set(profile["capabilities"])
    visible = {}
    for tool in listing["tools"]:
        name = tool["name"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name):
            continue
        key = namespace + "." + name
        rule = profile["rules"].get(key)
        if rule and key in grants and rule["tier"] in TIERS:
            if key in visible:
                raise ValueError("ambiguous name")
            visible[key] = {"name": key, "inputSchema": rule["schema"],
                            "description": rule.get("description", key)}
    return visible


def scope(profile):
    """Resolve an optional capability token once, before launching any workers."""
    token = os.environ.pop("MCP_CAP_TOKEN", "")
    allowed = {"caller", "servers", "capabilities", "rules", "tokens"}
    if profile.keys() - allowed:
        raise ValueError("unknown profile field")
    if "tokens" not in profile:
        return profile
    from hashlib import sha256
    digest = sha256(token.encode()).hexdigest()
    if len(token) < 32 or digest not in profile["tokens"]:
        raise ValueError("missing or invalid capability token")
    grants = profile["tokens"][digest]
    return dict(profile, capabilities=set(profile["capabilities"]).intersection(grants))
