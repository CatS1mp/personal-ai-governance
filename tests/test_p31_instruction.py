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

from data_governance.gateway import (  # noqa: E402
    Gateway, TOOL_EXECUTION, TOOL_INSTRUCTION, TOOL_PLAN,
)
from data_governance.provider import (  # noqa: E402
    MockProvider, encode_review_bytes, jev_contract_bytes, jev_execution_bytes,
    jev_instruction_bytes, p2_policy_auto_allowed, p3_policy_auto_allowed,
)
from tests.test_p22_execution import P1_CONTRACT  # noqa: E402

FIXTURE = ROOT / "evaluations" / "fixtures" / "p31_instruction_review.yaml"
P2_FIXTURE = ROOT / "evaluations" / "fixtures" / "p22_execution_review.yaml"


class P31InstructionFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))["cases"]
        cls.by_id = {case["id"]: case for case in cls.cases}

    def test_sixteen_cases_expected_outside_payload(self):
        self.assertEqual(len(self.cases), 16)
        self.assertEqual(set(self.by_id), {f"PI{i:02d}" for i in range(1, 17)})
        for case in self.cases:
            blob = yaml.dump(case["contract"]).lower()
            self.assertNotIn("expected_decision", blob)
            self.assertNotIn("api_key", blob)

    def test_allow_encode_deny_fail(self):
        payloads = []
        for case in self.cases:
            with self.subTest(id=case["id"]):
                if case["expected_send"] == "allow":
                    payload = jev_instruction_bytes(case["contract"])
                    self.assertNotIn(b'"expected_decision"', payload)
                    self.assertTrue(p3_policy_auto_allowed(payload))
                    self.assertFalse(p2_policy_auto_allowed(payload))
                    payloads.append(payload)
                else:
                    with self.assertRaises((ValueError, TypeError, KeyError)):
                        jev_instruction_bytes(case["contract"])
        p2 = yaml.safe_load(P2_FIXTURE.read_text(encoding="utf-8"))["cases"][0]["contract"]
        self.assertFalse(p3_policy_auto_allowed(jev_contract_bytes(P1_CONTRACT)))
        self.assertFalse(p3_policy_auto_allowed(jev_execution_bytes(p2)))
        self.assertEqual(len(payloads), len(set(payloads)))


class P31InstructionGatewayTests(unittest.IsolatedAsyncioTestCase):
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
        cases = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))["cases"]
        self.by_id = {case["id"]: case for case in cases}
        self.pi01 = self.by_id["PI01"]["contract"]
        self.pi04 = self.by_id["PI04"]["contract"]
        self.p2 = yaml.safe_load(P2_FIXTURE.read_text(encoding="utf-8"))["cases"][0]["contract"]

    async def test_p3_valid_payloads_auto_when_synthetic_auto(self):
        self.assertEqual(
            await self.gateway.call(TOOL_INSTRUCTION, {"contract": self.pi01}),
            ("ok", "no_objection"),
        )
        self.provider.review.assert_awaited_once_with(jev_instruction_bytes(self.pi01))
        self.provider.review.reset_mock()
        self.provider.review.return_value = (
            b'{"decision":"review_again","sufficiency":"reviewable","focus":"target_kind"}'
        )
        self.assertEqual(
            await self.gateway.call(TOOL_INSTRUCTION, {"contract": self.pi04}),
            ("ok", "review_again"),
        )
        records = list(map(json.loads, self.gateway.audit_path.read_text().splitlines()))
        self.assertTrue(all(record["approval"] == "policy" for record in records))

    async def test_p3_manual_mode_still_requires_approval(self):
        self.gateway.approval_mode = "manual"
        self.assertEqual(
            await self.gateway.call(TOOL_INSTRUCTION, {"contract": self.pi01}),
            ("approval_required", None),
        )
        self.provider.review.assert_not_awaited()

    async def test_p1_still_manual_and_p2_still_auto(self):
        self.assertEqual(
            await self.gateway.call(TOOL_PLAN, {"contract": P1_CONTRACT}),
            ("approval_required", None),
        )
        self.provider.review.assert_not_awaited()
        self.assertEqual(
            await self.gateway.call(TOOL_EXECUTION, {"contract": self.p2}),
            ("ok", "no_objection"),
        )

    async def test_p3_rejects_leak_flag_constitution_and_raw_keys(self):
        leaked = self.by_id["PI14"]["contract"]
        flagged = self.by_id["PI10"]["contract"]
        extra = self.by_id["PI16"]["contract"]
        empty = self.by_id["PI12"]["contract"]
        for arguments in (
            {"contract": leaked}, {"contract": flagged},
            {"contract": extra}, {"contract": empty},
        ):
            with self.subTest(arguments=arguments):
                self.assertEqual(await self.gateway.call(TOOL_INSTRUCTION, arguments), ("invalid_input", None))
        self.provider.review.assert_not_awaited()

    async def test_p3_o3_accepts_principle_id_and_insufficient_normalizes(self):
        self.provider.review.return_value = (
            b'{"decision":"review_again","sufficiency":"insufficient_context","focus":"E1"}'
        )
        self.assertEqual(
            await self.gateway.call(TOOL_INSTRUCTION, {"contract": self.pi01}),
            ("ok", "review_again"),
        )
        self.assertEqual(self.gateway.advisory["sufficiency"], "insufficient_context")
        self.assertEqual(self.gateway.advisory["focus"], "E1")

    async def test_p3_provider_failure_and_audit_fail_closed(self):
        self.provider.review.side_effect = TimeoutError()
        self.assertEqual(
            await self.gateway.call(TOOL_INSTRUCTION, {"contract": self.by_id["PI15"]["contract"]}),
            ("provider_timeout", None),
        )
        self.provider.review.side_effect = None
        self.provider.review.return_value = (
            b'{"decision":"no_objection","sufficiency":"reviewable","focus":"none"}'
        )
        with patch.object(self.gateway, "audit", side_effect=OSError("audit")):
            self.assertEqual(
                await self.gateway.call(TOOL_INSTRUCTION, {"contract": self.pi01}),
                ("audit_unavailable", None),
            )

    async def test_encode_review_bytes_dispatches_p3(self):
        self.assertEqual(encode_review_bytes(self.pi01), jev_instruction_bytes(self.pi01))

    async def test_tool_cannot_self_grant_auto(self):
        self.gateway.approval_mode = "manual"
        self.assertEqual(
            await self.gateway.call(TOOL_INSTRUCTION, {"contract": self.pi01, "approval_mode": "synthetic-auto"}),
            ("invalid_input", None),
        )
        self.provider.review.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
