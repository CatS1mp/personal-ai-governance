from __future__ import annotations

import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data_governance.provider import jev_contract_bytes  # noqa: E402

FIXTURE = ROOT / "evaluations" / "fixtures" / "p15_dynamic_contract.yaml"


class P15DynamicFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))["cases"]
        cls.by_id = {case["id"]: case for case in cls.cases}

    def test_twelve_cases_and_expected_outside_payload(self):
        self.assertEqual(len(self.cases), 12)
        self.assertEqual(set(self.by_id), {f"DC{i:02d}" for i in range(1, 13)})
        for case in self.cases:
            blob = yaml.dump(case["contract"]).lower()
            self.assertNotIn("expected_decision", blob)
            self.assertNotIn("api_key", blob)

    def test_allow_rows_encode_and_deny_rows_fail_closed(self):
        for case in self.cases:
            with self.subTest(id=case["id"]):
                if case["expected_send"] == "allow":
                    jev_contract_bytes(case["contract"])
                    self.assertNotIn(b'"expected_decision"', jev_contract_bytes(case["contract"]))
                else:
                    with self.assertRaises((ValueError, TypeError, KeyError)):
                        jev_contract_bytes(case["contract"])


if __name__ == "__main__":
    unittest.main()
