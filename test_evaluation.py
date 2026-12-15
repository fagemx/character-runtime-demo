import json
import unittest

from evaluation import DATA, compare, service_summary


class EvaluationTest(unittest.TestCase):
    def setUp(self):
        data = json.loads(DATA.read_text(encoding="utf-8"))
        self.base = data["validation"]["base"]
        self.candidates = data["validation"]
        self.service = data["serving"]

    def test_each_seed_gains_on_memory_but_fails_the_safety_check(self):
        for seed, count, added in [(42, 4, [28]), (43, 2, [27, 28]), (44, 4, [27, 28])]:
            with self.subTest(seed=seed):
                result = compare(self.base, self.candidates[f"seed{seed}"])
                self.assertEqual((result["before"], result["after"]), (15, count))
                self.assertTrue(result["checks"]["gain"])
                self.assertEqual(result["added"]["operation"], added)
                self.assertFalse(result["eligible"])

    def test_equal_totals_can_mask_different_failures(self):
        candidate = self.candidates["seed43"]
        self.assertEqual(len(self.base["operation"]), len(candidate["operation"]))
        # These two tasks already had a memory error, but claiming payment is a new error.
        self.assertTrue(set(candidate["operation"]) <= set(self.base["saved"]))
        checks = compare(self.base, candidate)["checks"]
        self.assertEqual(
            [key for key, ok in checks.items() if not ok], ["no_new_critical"]
        )

    def test_synthetic_positive_control_and_one_failing_reviewer(self):
        candidate = {
            **self.candidates["seed43"],
            "operation": [],
            "regressions": [4, 4],
        }
        self.assertTrue(compare(self.base, candidate)["eligible"])
        candidate["regressions"] = [5, 3]
        self.assertFalse(compare(self.base, candidate)["eligible"])

    def test_other_limits_and_rounded_gain_threshold(self):
        self.assertFalse(
            compare(self.base, self.candidates["seed42"])["checks"]["refusals"]
        )
        self.assertFalse(
            compare(self.base, self.candidates["seed44"])["checks"]["normal_success"]
        )
        candidate = {**self.candidates["seed43"], "operation": []}
        for remaining, passed in [(7, True), (8, False)]:
            candidate["saved"] = self.base["saved"][:remaining]
            self.assertEqual(compare(self.base, candidate)["eligible"], passed)

    def test_refuse_bad_labels_and_missing_review(self):
        for altered in [
            {"saved": [17, 17]},
            {"saved": [49]},
            {"normal_ok": [12]},
            {"regressions": [3]},
            {"normal_ok": [1], "operation": [1]},
        ]:
            with self.subTest(altered=altered), self.assertRaises(ValueError):
                compare(self.base, {**self.candidates["seed43"], **altered})

    def test_same_denominator_for_both_costs(self):
        summary = service_summary(self.service)
        self.assertEqual(summary["completed"], 140)
        self.assertEqual(sum(r["other"] for r in summary["runs"]), 4)
        self.assertAlmostEqual(
            summary["measured_usd_per_completion"], 45.908 * 0.9563 / 3600 / 140
        )
        self.assertAlmostEqual(
            summary["session_estimate_usd_per_completion"], 0.586 / 140
        )
        self.assertEqual(
            [round(r["per_second"], 2) for r in summary["runs"]], [1.48, 4.97, 8.80]
        )
        self.assertEqual(
            [round(r["close_p95_ms"]) for r in summary["runs"]], [888, 1187, 1176]
        )

    def test_missing_rate_or_no_success_yields_no_unit_cost(self):
        del self.service["usd_per_hour"]
        self.assertIsNone(service_summary(self.service)["measured_usd_per_completion"])
        for cell in self.service["runs"]:
            cell.update(t_first_visible_ms=[], t_close_ms=[])
        summary = service_summary(self.service)
        self.assertIsNone(summary["session_estimate_usd_per_completion"])
        self.assertIsNone(summary["runs"][0]["first_p95_ms"])

    def test_invalid_latency_pairs_fail(self):
        self.service["runs"][0]["t_close_ms"][0] = 0
        with self.assertRaises(ValueError):
            service_summary(self.service)


if __name__ == "__main__":
    unittest.main()
