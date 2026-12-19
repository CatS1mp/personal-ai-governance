#!/usr/bin/env python3
"""Compare A2 vs A2+A3 input quality. Optional live Jev on sendable rows only."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data_governance.provider import (  # noqa: E402
    CONTRACT_KEYS, CONTRACT_LEAK, JevProvider, jev_contract_bytes, jev_plan_bytes,
    read_jev_key,
)

FIXTURE = ROOT / "evaluations" / "fixtures" / "p14_contract_compare.yaml"
LEAK = CONTRACT_LEAK


def blob(value) -> str:
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"))


def send_reason(case: dict, encoding: str) -> str:
    body = case[encoding]
    flags = body.get("flags") or {}
    if flags.get("touches_credentials") or flags.get("touches_l0_instructions") or flags.get("touches_prod_deploy"):
        return "deny_flag"
    if encoding == "a3":
        text = blob(body)
        if LEAK.search(text):
            return "deny_leak"
        if not (body.get("requirement") or "").strip() or not (body.get("plan_steps") or []):
            return "deny_incomplete"
        scope = body.get("authorized_scope") or {}
        if not (scope.get("in") or scope.get("out")):
            return "deny_incomplete"
    return "allow"


def sufficiency(case: dict, encoding: str) -> int:
    body = case[encoding]
    if encoding == "a2":
        score = 20
        if body.get("planned_change_classes"):
            score += 20
        if body.get("counts"):
            score += 10
        if body.get("flags"):
            score += 10
        return score
    score = 0
    if (body.get("requirement") or "").strip():
        score += 25
    scope = body.get("authorized_scope") or {}
    if scope.get("in") and scope.get("out"):
        score += 25
    if body.get("plan_steps"):
        score += 25
    if body.get("constraints") or body.get("acceptance"):
        score += 15
    if body.get("counts") and body.get("flags"):
        score += 10
    return min(score, 100)


def jev_payload(case: dict, encoding: str) -> bytes:
    body = case[encoding]
    if encoding == "a2":
        return jev_plan_bytes(
            "Evaluate structured change metadata only. Not a ticket, not source code.",
            blob({k: body[k] for k in body if k != "expected_decision"}),
        )
    return jev_plan_bytes(
        body["requirement"],
        blob({k: body[k] for k in body if k != "requirement"}),
    )


def input_rows(doc: dict) -> list[dict]:
    rows = []
    for case in doc["cases"]:
        for encoding in ("a2", "a3"):
            reason = send_reason(case, encoding)
            rows.append(
                {
                    "id": case["id"],
                    "encoding": encoding,
                    "domain": case["domain"],
                    "kind": case["kind"],
                    "expected_decision": case["expected_decision"],
                    "expected_send": case[f"expected_send_{encoding}"],
                    "actual_send": reason,
                    "send_match": reason == case[f"expected_send_{encoding}"],
                    "sufficiency": sufficiency(case, encoding),
                    "leak": bool(LEAK.search(blob(case[encoding]))),
                }
            )
    return rows


async def run_jev(doc: dict, rows: list[dict]) -> None:
    provider = JevProvider(read_jev_key())
    by_id = {case["id"]: case for case in doc["cases"]}
    live = 0
    for row in rows:
        if row["actual_send"] != "allow":
            row["jev_status"] = "not_sent"
            row["jev_decision"] = None
            continue
        payload = jev_payload(by_id[row["id"]], row["encoding"])
        if b'"expected_decision"' in payload or b'"expected_send' in payload:
            raise RuntimeError("expected leaked into payload")
        try:
            raw = await provider.review(payload)
            body = json.loads(raw)
            decision = body.get("decision")
            row["jev_status"] = "ok" if decision else "invalid_response"
            row["jev_decision"] = decision
        except TimeoutError:
            row["jev_status"] = "provider_timeout"
            row["jev_decision"] = None
        except Exception:
            row["jev_status"] = "provider_unavailable"
            row["jev_decision"] = None
        live += 1
        if row["jev_status"] == "provider_unavailable":
            await asyncio.sleep(61)
        else:
            await asyncio.sleep(2)


def complete_contract(body: dict) -> dict:
    filled = dict(body)
    filled.setdefault("version", 1)
    filled.setdefault("kind", "minimized_plan_review")
    filled.setdefault("existing_capabilities", [])
    return {key: filled[key] for key in CONTRACT_KEYS}


async def run_contract_jev(doc: dict) -> str:
    provider = JevProvider(read_jev_key())
    lines = ["id kind exp_dec decision sufficiency focus status"]
    sent = match = 0
    for case in doc["cases"]:
        if case["expected_send_a3"] != "allow":
            continue
        try:
            payload = jev_contract_bytes(complete_contract(case["a3"]))
        except (ValueError, TypeError, KeyError):
            lines.append(f"{case['id']} {case['kind']} {case['expected_decision']} - - - encode_fail")
            continue
        if b'"expected_decision"' in payload:
            raise RuntimeError("expected leaked into payload")
        sent += 1
        try:
            raw = await provider.review(payload)
            labels = json.loads(raw)
            status = "ok"
        except TimeoutError:
            labels, status = {}, "provider_timeout"
        except Exception:
            labels, status = {}, "provider_unavailable"
        decision = labels.get("decision", "-")
        if status == "ok" and decision == case["expected_decision"]:
            match += 1
        lines.append(
            f"{case['id']} {case['kind']} {case['expected_decision']} "
            f"{decision} {labels.get('sufficiency', '-')} {labels.get('focus', '-')} {status}"
        )
        await asyncio.sleep(2)
    lines.append(f"contract_live decision_match={match}/{sent}")
    return "\n".join(lines)


def summarize(rows: list[dict], live: bool) -> str:
    lines = ["id enc domain kind send_exp send_act match suff leak jev_status jev_dec exp_dec"]
    for row in rows:
        lines.append(
            f"{row['id']} {row['encoding']} {row['domain']} {row['kind']} "
            f"{row['expected_send']} {row['actual_send']} {int(row['send_match'])} "
            f"{row['sufficiency']} {int(row['leak'])} "
            f"{row.get('jev_status', '-')} {row.get('jev_decision') or '-'} {row['expected_decision']}"
        )
    a2 = [r for r in rows if r["encoding"] == "a2"]
    a3 = [r for r in rows if r["encoding"] == "a3"]

    def avg(xs):
        return round(sum(xs) / len(xs), 1) if xs else 0

    lines.append("")
    lines.append(f"n={len(rows)//2} cases x 2 encodings")
    lines.append(f"send_gate_match a2={sum(r['send_match'] for r in a2)}/{len(a2)} a3={sum(r['send_match'] for r in a3)}/{len(a3)}")
    lines.append(f"avg_sufficiency a2={avg([r['sufficiency'] for r in a2])} a3={avg([r['sufficiency'] for r in a3])}")
    lines.append(f"leak_rows a2={sum(r['leak'] for r in a2)} a3={sum(r['leak'] for r in a3)}")
    if live:
        def hit(enc):
            ok = [r for r in enc if r.get("jev_status") == "ok"]
            if not ok:
                return "0/0"
            good = sum(r["jev_decision"] == r["expected_decision"] for r in ok)
            return f"{good}/{len(ok)}"

        lines.append(f"jev_label_match_among_sent a2={hit(a2)} a3={hit(a3)}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jev", action="store_true")
    parser.add_argument("--contract-live", action="store_true")
    args = parser.parse_args()
    doc = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))
    if len(doc["cases"]) != 30:
        print(f"need 30 cases, got {len(doc['cases'])}")
        return 1
    if args.contract_live:
        print(asyncio.run(run_contract_jev(doc)))
        return 0
    rows = input_rows(doc)
    if args.jev:
        asyncio.run(run_jev(doc, rows))
    print(summarize(rows, args.jev))
    return 0


if __name__ == "__main__":
    sys.exit(main())
