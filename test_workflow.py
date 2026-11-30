import unittest

import study


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.task = {"id": "preflight-only", "checks": 2, "lifetime": 1,
                     "permission": True, "regime": "smooth"}

    def test_missing_inspection_blocks_transform(self):
        state, reason = study.step(self.task, study.ROOT_STATE, 1)
        self.assertIsNone(state)
        self.assertEqual(reason, "inspection_missing")

    def test_expired_transform_blocks_export(self):
        self.assertEqual(study.step(self.task, (2, 2, False), 2), (None, "transformation_expired"))

    def test_permission_is_distinct_from_valid_transform(self):
        self.task["permission"] = False
        self.assertEqual(study.step(self.task, (2, 0, False), 2), (None, "export_permission_missing"))

    def test_after_export_only_wait_allowed(self):
        for action in range(3):
            self.assertIsNone(study.step(self.task, (2, 0, True), action)[0])
        self.assertTrue(study.step(self.task, (2, 0, True), 3)[0][2])

    def test_unexplored_prefix_prevents_certificate(self):
        certificate = study.audit(self.task, {}, (0, 0, 1, 2, 3, 3))
        self.assertFalse(certificate["ready"])
        self.assertEqual(certificate["frontier_upper_bound"], 1)

    def test_no_permission_has_no_feasible_complete_plan(self):
        self.task["permission"] = False
        self.assertEqual(study.enumerate_task(self.task), {"probability": 0.0, "plan": None})

    def test_probabilities_are_stable_and_normalized(self):
        first = study.probabilities(self.task, (0, 0))
        self.assertEqual(first, study.probabilities(self.task, (0, 0)))
        self.assertAlmostEqual(sum(first), 1)
        self.assertTrue(all(0 < value < 1 for value in first))


if __name__ == "__main__":
    unittest.main()
