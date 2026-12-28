from pathlib import Path
import copy
import json
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bimcheck.engine import read_columns, evaluate, validate, load_json
from bimcheck.report import report_html
from bimcheck.llm import optional_draft
import ifcopenshell
import ifcopenshell.validate

GRID = ROOT / "data/grid_reference.json"
MODELS = ROOT / "data/models"
SPECS = ROOT / "data/requirements"

class TestValidation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid = load_json(GRID)
        cls.spec_a = load_json(SPECS / "spec_a.json")
        cls.spec_b = load_json(SPECS / "spec_b.json")
        cls.ca = {c["mark"]: c for c in read_columns(MODELS / "model_a.ifc")}
        cls.cb = {c["mark"]: c for c in read_columns(MODELS / "model_b.ifc")}
        cls.a = {m: evaluate(c, cls.grid, cls.spec_a) for m, c in cls.ca.items()}

    def test_real_ifc_geometry_and_schema(self):
        for f in (MODELS / "model_a.ifc", MODELS / "model_b.ifc"):
            model = ifcopenshell.open(str(f))
            logger = ifcopenshell.validate.json_logger()
            ifcopenshell.validate.validate(model, logger)
            self.assertEqual(logger.statements, [])
            self.assertEqual(len(model.by_type("IfcColumn")), 6)
            self.assertTrue(all(c.Representation for c in model.by_type("IfcColumn")))
        self.assertAlmostEqual(self.ca["C02"]["actual_x_mm"], 2018.0)
        self.assertEqual(self.ca["C02"]["guid"], self.cb["C02"]["guid"])

    def test_pass_boundary_inclusive(self):
        self.assertEqual(self.a["C01"]["status"], "PASS")
        c = dict(self.ca["C02"], actual_x_mm=2010)
        self.assertEqual(evaluate(c, self.grid, self.spec_a)["status"], "PASS")

    def test_failure_measures_and_proposes_signed_shift(self):
        r = self.a["C02"]
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["delta_x_mm"], 18.0)
        self.assertEqual(r["proposal"]["translation_x_mm"], -18.0)
        self.assertEqual(r["clauses"][0]["id"], "OFF-01")

    def test_conflict_abstains_without_proposal(self):
        r = self.a["C03"]
        self.assertEqual(r["status"], "ABSTAIN")
        self.assertEqual(len(r["clauses"]), 2)
        self.assertIsNone(r["proposal"])
        self.assertIn("different tolerances", r["explanation"])

    def test_missing_clause_and_missing_grid_abstain(self):
        self.assertEqual(self.a["C04"]["status"], "ABSTAIN")
        missing = dict(self.ca["C01"], grid="Z")
        r = evaluate(missing, self.grid, self.spec_a)
        self.assertEqual(r["status"], "ABSTAIN")
        self.assertIsNone(r["delta_x_mm"])

    def test_geometry_changed_and_unaffected_check_stays_same(self):
        changed = evaluate(self.cb["C02"], self.grid, self.spec_b, prior=self.a["C02"])
        unaffected = evaluate(self.cb["C06"], self.grid, self.spec_b, prior=self.a["C06"])
        self.assertEqual(changed["status"], "PASS")
        self.assertTrue(changed["revision_change"].startswith("CHANGED"))
        self.assertEqual(unaffected["revision_change"], "UNCHANGED")

    def test_requirement_only_revision(self):
        r = evaluate(self.cb["C05"], self.grid, self.spec_b, prior=self.a["C05"])
        self.assertEqual(self.ca["C05"]["actual_x_mm"], self.cb["C05"]["actual_x_mm"])
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["tolerance_mm"], 5)
        self.assertEqual(len(r["clauses"]), 1)
        self.assertEqual(r["clauses"][0]["revision"], "B")
        self.assertNotEqual(r["fingerprint"], self.a["C05"]["fingerprint"])

    def test_review_record_not_carried_across_changed_evidence(self):
        prior = self.a["C02"]
        record = {"fingerprint": prior["fingerprint"], "decision": "reviewed"}
        r = evaluate(self.cb["C02"], self.grid, self.spec_b, prior, record)
        self.assertEqual(r["review"], "STALE DECISION — re-review")
        r = evaluate(self.ca["C02"], self.grid, self.spec_a, prior, record)
        self.assertEqual(r["review"], "Human record: reviewed")
        self.assertEqual(r["status"], "FAIL")  # reviewing cannot make a geometric failure pass

    def test_invalid_tolerance_abstains(self):
        spec = copy.deepcopy(self.spec_a)
        spec["clauses"][0]["tolerance_mm"] = -3
        self.assertEqual(evaluate(self.ca["C01"], self.grid, spec)["status"], "ABSTAIN")

    def test_report_and_optional_llm_cannot_override_status(self):
        report = validate(MODELS / "model_a.ifc", GRID, SPECS / "spec_a.json")
        with patch("bimcheck.llm.urlopen") as mock_open:
            mock_open.return_value.__enter__.return_value = MagicMock(read=lambda: b'{"response":"Example wording only."}')
            draft = optional_draft(report["results"][0], "local-example")
            self.assertEqual(draft, "Example wording only.")
        self.assertEqual(report["results"][0]["status"], "PASS")
        with patch("bimcheck.llm.urlopen") as mock_open:
            draft = optional_draft(self.a["C03"], "local-example")
            self.assertIn("Not requested", draft)
            mock_open.assert_not_called()
        report["results"][0]["llm_draft"] = "<script>unsafe</script>"
        html = report_html(report)
        self.assertIn("&lt;script&gt;unsafe&lt;/script&gt;", html)
        self.assertIn("Not engineering approval", html)

if __name__ == "__main__":
    unittest.main()
