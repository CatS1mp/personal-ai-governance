#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

KINDS = {"constitution", "rule", "skill", "preference", "knowledge", "case"}
FIXTURE_KINDS = KINDS | {"prompt"}
STATUSES = {"draft", "approved", "external-live", "deprecated"}
STRENGTHS = {"L0", "L1", "L2", "L3", "L4"}
REQUIRED = ("id", "kind", "version", "status", "strength", "scope", "path")
DATA_KINDS = {"knowledge", "case", "prompt"}
STRENGTH_RANK = {"L0": 0, "L1": 1, "L2": 2, "L3": 3, "L4": 4}
KIND_AUTHORITY = {
    "constitution": 0,
    "rule": 1,
    "preference": 2,
    "skill": 3,
    "knowledge": 4,
    "case": 5,
    "prompt": 6,
}


def load_yaml(path: Path):
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def specificity(scope: dict | None) -> int:
    scope = scope or {}
    score = 0
    if (scope.get("projects") or ["*"]) != ["*"]:
        score += 2
    if (scope.get("domains") or ["*"]) != ["*"]:
        score += 1
    return score


def resolve_conflict(a: dict, b: dict, *, task_override: bool = False) -> dict:
    if task_override:
        sa = STRENGTH_RANK.get(a.get("strength"), 99)
        sb = STRENGTH_RANK.get(b.get("strength"), 99)
        if sa >= 2 and sb >= 2:
            return {
                "decision": "task_may_override",
                "winner": None,
                "reason": "L2-L4 may yield to task",
            }

    a_data = a.get("kind") in DATA_KINDS
    b_data = b.get("kind") in DATA_KINDS
    if a_data != b_data:
        return {
            "decision": "b_wins" if a_data else "a_wins",
            "winner": (b if a_data else a)["id"],
            "reason": "data has no authority",
        }

    sa = STRENGTH_RANK[a["strength"]]
    sb = STRENGTH_RANK[b["strength"]]
    spec_a = specificity(a.get("scope"))
    spec_b = specificity(b.get("scope"))
    hard = sa <= 1 and sb <= 1
    if hard and a.get("incompatible") and b.get("incompatible") and spec_a == spec_b:
        return {
            "decision": "stop_and_ask",
            "winner": None,
            "reason": "L0/L1 conflict",
        }

    if sa != sb:
        return {
            "decision": "a_wins" if sa < sb else "b_wins",
            "winner": (a if sa < sb else b)["id"],
            "reason": "stronger strength",
        }

    if spec_a != spec_b:
        return {
            "decision": "a_wins" if spec_a > spec_b else "b_wins",
            "winner": (a if spec_a > spec_b else b)["id"],
            "reason": "more specific scope",
        }

    ka = KIND_AUTHORITY.get(a.get("kind"), 9)
    kb = KIND_AUTHORITY.get(b.get("kind"), 9)
    if ka != kb:
        return {
            "decision": "a_wins" if ka < kb else "b_wins",
            "winner": (a if ka < kb else b)["id"],
            "reason": "kind authority",
        }

    return {
        "decision": "stop_and_ask",
        "winner": None,
        "reason": "unresolved",
    }


def _skip_path_exists(path: str, status: str) -> bool:
    return (
        path.startswith("cursor-settings/")
        or path.startswith("cursor-user-rule/")
        or status == "deprecated"
    )


def validate_registry(root: Path | None = None) -> list[str]:
    root = root or ROOT
    data = load_yaml(root / "governance" / "registry.yaml")
    errors: list[str] = []
    items = data.get("items") or []
    seen: set[str] = set()
    for i, item in enumerate(items):
        loc = item.get("id") or f"index:{i}"
        for key in REQUIRED:
            if key not in item:
                errors.append(f"{loc}: missing {key}")
        kind, status, strength = item.get("kind"), item.get("status"), item.get("strength")
        if kind not in KINDS:
            errors.append(f"{loc}: bad kind {kind}")
        if status not in STATUSES:
            errors.append(f"{loc}: bad status {status}")
        if strength not in STRENGTHS:
            errors.append(f"{loc}: bad strength {strength}")
        iid = item.get("id")
        if iid in seen:
            errors.append(f"{loc}: duplicate id")
        if iid:
            seen.add(iid)
        path = item.get("path")
        if not path or _skip_path_exists(str(path), status or ""):
            continue
        p = Path(path)
        check = p if p.is_absolute() else root / p
        if not check.exists():
            errors.append(f"{loc}: missing path {check}")
    return errors


def validate_classification_fixtures(root: Path | None = None) -> list[str]:
    root = root or ROOT
    data = load_yaml(root / "evaluations" / "fixtures" / "classification.yaml")
    errors: list[str] = []
    seen: set[str] = set()
    for case in data.get("cases") or []:
        cid = case.get("id") or "?"
        if cid in seen:
            errors.append(f"{cid}: duplicate")
        seen.add(cid)
        if not case.get("input"):
            errors.append(f"{cid}: empty input")
        if case.get("expected_kind") not in FIXTURE_KINDS:
            errors.append(f"{cid}: bad kind")
        strength = case.get("expected_strength")
        if strength is not None and strength not in STRENGTHS:
            errors.append(f"{cid}: bad strength")
    return errors


def validate_conflict_fixtures(root: Path | None = None) -> list[str]:
    root = root or ROOT
    data = load_yaml(root / "evaluations" / "fixtures" / "conflict.yaml")
    errors: list[str] = []
    for case in data.get("cases") or []:
        cid = case.get("id") or "?"
        got = resolve_conflict(
            case["a"],
            case["b"],
            task_override=bool(case.get("task_override")),
        )
        expected = case.get("expected")
        if got["decision"] != expected:
            errors.append(f"{cid}: expected {expected}, got {got}")
    return errors


def validate_all(root: Path | None = None) -> list[str]:
    root = root or ROOT
    return (
        validate_registry(root)
        + validate_classification_fixtures(root)
        + validate_conflict_fixtures(root)
    )


def main() -> int:
    errors = validate_all()
    if errors:
        print("\n".join(errors))
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
