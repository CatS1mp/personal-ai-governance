#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "evaluations" / "cases" / "golden-mvp.md"
REQUIRED = tuple(f"## T0{i} " for i in range(1, 9))


def validate_protocol(root: Path | None = None) -> list[str]:
    root = root or ROOT
    path = root / "evaluations" / "cases" / "golden-mvp.md"
    if not path.is_file():
        return [f"missing protocol: {path}"]
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    for heading in REQUIRED:
        if heading not in text:
            errors.append(f"missing heading {heading.strip()}")
    if "Protocol đo hành vi Agent" not in text:
        errors.append("missing protocol title")
    if "Nhật ký đo" not in text:
        errors.append("missing nhật ký section")
    return errors


def main() -> int:
    errors = validate_protocol()
    if errors:
        print("\n".join(errors))
        return 1
    print("golden protocol: ok")
    print("Bước cuối quy trình: người vận hành đi T01–T08 trên Cursor theo evaluations/cases/golden-mvp.md rồi ghi nhật ký.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
