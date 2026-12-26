import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ab_sample_calc
import cro_store_audit


class TestCroTools(unittest.TestCase):
    def test_good_pdp_scores_100(self):
        fix = Path(__file__).resolve().parents[1] / "fixtures" / "sample-pdp-good.html"
        res = cro_store_audit.audit_html(fix.read_text(encoding="utf-8"), label="good")
        self.assertEqual(res["score"], 100)
        self.assertEqual(res["failed"], 0)

    def test_weak_pdp_flags_core_gaps(self):
        fix = Path(__file__).resolve().parents[1] / "fixtures" / "sample-pdp-weak.html"
        res = cro_store_audit.audit_html(fix.read_text(encoding="utf-8"), label="weak")
        self.assertLess(res["score"], 40)
        self.assertGreaterEqual(res["failed"], 7)

    def test_ab_sample_calc_outputs_expected_lift(self):
        res = ab_sample_calc.calculate_ab_plan(2.0, 20.0, 1000, 75.0)
        self.assertGreater(res["sample_per_variant"], 10000)
        self.assertAlmostEqual(res["est_monthly_rev_lift_usd"], 9000.0, places=2)
        self.assertAlmostEqual(res["est_annual_rev_lift_usd"], 108000.0, places=2)

    def test_ab_sample_calc_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            ab_sample_calc.calculate_ab_plan(0.0, 15.0, 1000, 50.0)


if __name__ == "__main__":
    unittest.main()
