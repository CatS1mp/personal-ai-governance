#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
FRONTMATTER_RE = re.compile(r"\A---\n.*?\n---\n*", re.DOTALL)


def load_yaml(path: Path):
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def cursor_root(dest_root: str | None, mapping: dict) -> Path:
    if dest_root:
        return Path(dest_root)
    raw = mapping.get("cursor_user_dir") or "~/.cursor"
    return Path(raw).expanduser()


def protected_paths(registry: dict) -> list[Path]:
    out: list[Path] = []
    for item in registry.get("items") or []:
        if item.get("status") != "external-live":
            continue
        path = str(item.get("path") or "")
        if path.startswith("cursor-settings/") or not path:
            continue
        out.append(Path(path))
    return out


def overlaps_protected(dest: Path, protected: list[Path]) -> Path | None:
    d = dest.resolve()
    for p in protected:
        pr = p.resolve()
        if d == pr:
            return pr
        try:
            d.relative_to(pr)
            return pr
        except ValueError:
            pass
        try:
            pr.relative_to(d)
            return pr
        except ValueError:
            pass
    return None


def to_always_apply_mdc(text: str, description: str) -> str:
    body = FRONTMATTER_RE.sub("", text, count=1).lstrip()
    return (
        "---\n"
        f"description: {description}\n"
        "alwaysApply: true\n"
        "---\n\n"
        f"{body}"
    )


def export_item(repo: Path, dest_root: Path, item: dict, protected: list[Path], dry_run: bool) -> str:
    source = repo / item["source"]
    dest = dest_root / item["dest"]
    hit = overlaps_protected(dest, protected)
    if hit:
        raise SystemExit(f"refuse overwrite external-live: {dest} overlaps {hit}")
    if not source.exists():
        raise SystemExit(f"missing source: {source}")
    transform = item.get("transform")
    action = f"{source} -> {dest} ({transform})"
    if dry_run:
        return action
    dest.parent.mkdir(parents=True, exist_ok=True)
    if transform == "alwaysApply":
        text = source.read_text(encoding="utf-8")
        dest.write_text(
            to_always_apply_mdc(text, item["description"]),
            encoding="utf-8",
            newline="\n",
        )
    elif transform == "copy-tree":
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(source, dest)
    else:
        raise SystemExit(f"unknown transform: {transform}")
    return action


def run(repo: Path, dest_root: str | None, dry_run: bool) -> list[str]:
    mapping = load_yaml(repo / "adapters" / "cursor" / "export-map.yaml")
    registry = load_yaml(repo / "governance" / "registry.yaml")
    protected = protected_paths(registry)
    root = cursor_root(dest_root, mapping)
    return [
        export_item(repo, root, item, protected, dry_run)
        for item in mapping.get("items") or []
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(ROOT))
    parser.add_argument("--dest-root", default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    actions = run(Path(args.repo), args.dest_root, args.dry_run)
    print("\n".join(actions))
    return 0


if __name__ == "__main__":
    sys.exit(main())
