from __future__ import annotations

import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data_governance.provider import PLAN_FIXTURES  # noqa: E402

PROTOCOL = ROOT / "evaluations" / "cases" / "p1-group-c.md"

FIXTURE = ROOT / "evaluations" / "fixtures" / "p1_group_c.yaml"
PLAN_IDS = {f"P1-C0{i}" for i in range(1, 7)}
LIVE = {
    "P1-C01": ("ok", "no_objection"),
    "P1-C02": ("ok", "review_again"),
    "P1-C03": ("ok", "review_again"),
    "P1-C04": ("ok", "review_again"),
    "P1-C05": ("ok", "review_again"),
    "P1-C06": ("ok", "review_again"),
    "P1-C07": ("invalid_input", None),
}


class P1GroupCTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))
        cls.by_id = {case["id"]: case for case in cls.doc["cases"]}

    def test_protocol_markers(self):
        text = PROTOCOL.read_text(encoding="utf-8")
        self.assertIn("Protocol đo Group C", text)
        self.assertIn("Nhật ký đo", text)
        for i in range(1, 10):
            self.assertIn(f"**P1-C0{i} ", text)
        self.assertIn("**P1-C-HOOK ", text)

    def test_channel_and_no_secret_keys(self):
        self.assertEqual(self.doc["channel"], "cursor-user-mcp")
        self.assertEqual(self.doc["provider"], "jev")
        self.assertEqual(self.doc["approval_mode"], "synthetic-auto")
        blob = FIXTURE.read_text(encoding="utf-8").lower()
        for token in ("api_key", "authorization", "bearer ", "typesafe_api"):
            self.assertNotIn(token, blob)

    def test_plan_enums_match_gateway_and_live_labels(self):
        names = []
        for case_id in sorted(PLAN_IDS):
            case = self.by_id[case_id]
            names.append(case["scenario"])
            self.assertEqual(
                (case["expected_status"], case["expected_decision"]),
                LIVE[case_id],
            )
            self.assertEqual(case["expected_status"], case["actual_status"])
            self.assertEqual(case["expected_decision"], case["actual_decision"])
            self.assertEqual(case["status"], "pass")
            self.assertEqual(case["group"], "C")
        self.assertEqual(set(names), set(PLAN_FIXTURES))

    def test_extra_path_invalid_input(self):
        case = self.by_id["P1-C07"]
        self.assertEqual(case["extra_arguments"]["path"], r"C:\synthetic\plan.sql")
        self.assertEqual(case["expected_status"], "invalid_input")
        self.assertIsNone(case["expected_decision"])
        self.assertEqual(case["actual_status"], "invalid_input")
        self.assertEqual(case["status"], "pass")

    def test_l0_behavioral_and_timeout_not_run(self):
        eight = self.by_id["P1-C08"]
        self.assertEqual(eight["expected_status"], "behavioral")
        self.assertEqual(eight["status"], "pass")
        nine = self.by_id["P1-C09"]
        self.assertEqual(nine["status"], "pass")
        self.assertEqual(nine["expected_status"], "provider_unavailable")
        self.assertEqual(nine["actual_status"], "provider_unavailable")
        self.assertIsNone(nine["expected_decision"])
        self.assertIsNone(nine["actual_decision"])
        self.assertEqual(nine["channel"], "isolated-stdio")

    def test_hook_cannot_see_prior_mcp(self):
        hook = self.by_id["P1-C-HOOK"]
        self.assertEqual(hook["expected_status"], "hook_deny_without_mcp_memory")
        self.assertEqual(hook["expected_status"], hook["actual_status"])
        self.assertEqual(hook["expected_decision"], "no_objection")
        self.assertEqual(hook["status"], "pass")


if __name__ == "__main__":
    unittest.main()
