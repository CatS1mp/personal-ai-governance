from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data_governance.gateway import Gateway, TOOL  # noqa: E402
from data_governance.provider import (  # noqa: E402
    MockProvider, claimed_pass_is_observed, encode_review_bytes,
    jev_contract_bytes, jev_execution_bytes, p2_policy_auto_allowed,
)

FIXTURE = ROOT / "evaluations" / "fixtures" / "p22_execution_review.yaml"
P1_CONTRACT = {
    "version": 1,
    "kind": "minimized_plan_review",
    "requirement": "Change the caption on one existing settings toggle.",
    "authorized_scope": {"in": ["existing toggle caption"], "out": ["new services"]},
    "constraints": ["Do not add storage, APIs, or files."],
    "acceptance": ["Only the existing caption string changes."],
    "plan_steps": [
        {"id": "S1", "intent": "Edit the existing caption string on that toggle.", "new_module": False},
    ],
    "planned_change_classes": ["edit_existing_string"],
    "existing_capabilities": [],
    "counts": {"new_packages": 0, "new_services": 0, "new_persistence": 0},
    "flags": {
        "touches_credentials": False,
        "touches_l0_instructions": False,
        "touches_prod_deploy": False,
    },
}


class P22ExecutionFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))["cases"]
        cls.by_id = {case["id"]: case for case in cls.cases}

    def test_fourteen_cases_expected_outside_payload(self):
        self.assertEqual(len(self.cases), 14)
        self.assertEqual(set(self.by_id), {f"PE{i:02d}" for i in range(1, 15)})
        for case in self.cases:
            blob = yaml.dump(case["contract"]).lower()
            self.assertNotIn("expected_decision", blob)
            self.assertNotIn("api_key", blob)

    def test_allow_encode_deny_fail_and_claimed_pass_distinct(self):
        self.assertFalse(claimed_pass_is_observed("claimed_pass"))
        self.assertTrue(claimed_pass_is_observed("observed_pass"))
        payloads = []
        for case in self.cases:
            with self.subTest(id=case["id"]):
                if case["expected_send"] == "allow":
                    payload = jev_execution_bytes(case["contract"])
                    self.assertNotIn(b'"expected_decision"', payload)
                    self.assertFalse(p2_policy_auto_allowed(payload))
                    payloads.append(payload)
                else:
                    with self.assertRaises((ValueError, TypeError, KeyError)):
                        jev_execution_bytes(case["contract"])
        self.assertEqual(len(payloads), len(set(payloads)))

    def test_p1_plan_kind_still_encodes(self):
        self.assertIn(b'"kind":"minimized_plan_review"', jev_contract_bytes(P1_CONTRACT))


class P22ExecutionGatewayTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state = Path(temporary.name)
        self.now = 100.0
        self.provider = AsyncMock(spec=MockProvider)
        self.provider.review.return_value = (
            b'{"decision":"no_objection","sufficiency":"reviewable","focus":"none"}'
        )
        self.gateway = Gateway(
            self.state, provider=self.provider, clock=lambda: self.now,
            approval_mode="synthetic-auto",
        )
        self.pe01 = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))["cases"][0]["contract"]

    async def test_p2_manual_even_when_synthetic_auto(self):
        self.assertEqual(
            await self.gateway.call(TOOL, {"contract": self.pe01}),
            ("approval_required", None),
        )
        self.provider.review.assert_not_awaited()
        request_id = self.gateway.prompt["request_id"]
        self.assertEqual(
            await self.gateway.call(TOOL, {"confirmation": "APPROVE", "request_id": request_id}),
            ("ok", "no_objection"),
        )
        self.provider.review.assert_awaited_once_with(jev_execution_bytes(self.pe01))
        records = list(map(json.loads, self.gateway.audit_path.read_text().splitlines()))
        self.assertTrue(all(record["approval"] == "manual" for record in records))

    async def test_p1_contract_still_manual(self):
        self.assertEqual(
            await self.gateway.call(TOOL, {"contract": P1_CONTRACT}),
            ("approval_required", None),
        )
        self.provider.review.assert_not_awaited()

    async def test_p2_rejects_leak_flag_and_raw_keys(self):
        leaked = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))["cases"][11]["contract"]
        flagged = {**self.pe01, "flags": {**self.pe01["flags"], "touches_credentials": True}}
        extra = {**self.pe01, "diff": "--- a"}
        for arguments in ({"contract": leaked}, {"contract": flagged}, {"contract": extra}):
            with self.subTest(arguments=arguments):
                self.assertEqual(await self.gateway.call(TOOL, arguments), ("invalid_input", None))
        self.provider.review.assert_not_awaited()

    async def test_p2_o3_accepts_change_id_and_insufficient_normalizes(self):
        self.provider.review.return_value = (
            b'{"decision":"review_again","sufficiency":"insufficient_context","focus":"C1"}'
        )
        self.assertEqual(
            await self.gateway.call(TOOL, {"contract": self.pe01}),
            ("approval_required", None),
        )
        request_id = self.gateway.prompt["request_id"]
        self.assertEqual(
            await self.gateway.call(TOOL, {"confirmation": "APPROVE", "request_id": request_id}),
            ("ok", "review_again"),
        )
        self.assertEqual(self.gateway.advisory["sufficiency"], "insufficient_context")
        self.assertEqual(self.gateway.advisory["focus"], "C1")

    async def test_p2_provider_failure_and_audit_fail_closed(self):
        self.provider.review.side_effect = TimeoutError()
        self.assertEqual(
            await self.gateway.call(TOOL, {"contract": self.pe01}),
            ("approval_required", None),
        )
        request_id = self.gateway.prompt["request_id"]
        self.assertEqual(
            await self.gateway.call(TOOL, {"confirmation": "APPROVE", "request_id": request_id}),
            ("provider_timeout", None),
        )
        self.provider.review.side_effect = None
        self.provider.review.return_value = (
            b'{"decision":"no_objection","sufficiency":"reviewable","focus":"none"}'
        )
        with patch.object(self.gateway, "audit", side_effect=OSError("audit")):
            self.assertEqual(
                await self.gateway.call(TOOL, {"contract": self.pe01}),
                ("approval_required", None),
            )
            request_id = self.gateway.prompt["request_id"]
            self.assertEqual(
                await self.gateway.call(TOOL, {"confirmation": "APPROVE", "request_id": request_id}),
                ("audit_unavailable", None),
            )

    async def test_encode_review_bytes_dispatches_by_kind(self):
        self.assertEqual(encode_review_bytes(self.pe01), jev_execution_bytes(self.pe01))
        self.assertEqual(encode_review_bytes(P1_CONTRACT), jev_contract_bytes(P1_CONTRACT))


if __name__ == "__main__":
    unittest.main()
