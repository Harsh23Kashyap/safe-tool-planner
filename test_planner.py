import unittest

import planner


class PacketTests(unittest.TestCase):
    def make(self, identifier="control-holdout-0-01"):
        return planner.packet(identifier, ["inspect", "transform", "export", "wait", "wait", "wait"])

    def test_legal_completion_is_not_an_optimality_certificate(self):
        result = planner.check(self.make())
        self.assertTrue(result["completed"])
        self.assertFalse(result["optimality_certified"])
        self.assertEqual(result["external_actions_executed"], 0)

    def test_no_permission_rejects_same_plan(self):
        result = planner.check(self.make("control-holdout-0-00"))
        self.assertFalse(result["legal_prefix"])
        self.assertEqual(result["first_invalid"]["step"], 3)

    def test_unknown_policy_cannot_be_smuggled_in(self):
        document = self.make()
        document["permission"] = True
        with self.assertRaises(ValueError):
            planner.check(document)

    def test_stale_protocol_is_rejected(self):
        document = self.make()
        document["protocol_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            planner.check(document)

    def test_oversized_plan_is_rejected(self):
        document = self.make()
        document["plan"].append("wait")
        with self.assertRaises(ValueError):
            planner.check(document)

    def test_unknown_case_is_rejected(self):
        document = self.make("not-a-frozen-case")
        with self.assertRaises(ValueError):
            planner.check(document)


if __name__ == "__main__":
    unittest.main()
