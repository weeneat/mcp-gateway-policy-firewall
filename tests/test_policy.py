import unittest
from mcp_firewall.policy import validate


def rule(field="path", **options):
    schema = {"type": "object", "required": [field], "additionalProperties": False,
              "properties": {field: {"type": "string", **options}}}
    return {"tier": "READ_ONLY", "schema": schema}


class Policy(unittest.TestCase):
    def test_validate(self):
        policy = rule(enum=["a", "AB"], pattern="[a-z]+")
        self.assertEqual(validate(policy, {"path": "a"}), {"path": "a"})
        for args in [[], {}, {"path": 1}, {"path": "a", "more": 0},
                     {"path": "b"}, {"path": "AB"}]:
            with self.assertRaises(ValueError):
                validate(policy, args)
        with self.assertRaises(ValueError):
            validate(rule(format="unsafe"), {"path": "a"})
