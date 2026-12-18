#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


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
        if path.startswith("cursor-settings/") or path.startswith("cursor-user-rule/") or not path:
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


def frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    data = yaml.safe_load(parts[1]) or {}
    return data if isinstance(data, dict) else {}


def is_map(path: Path) -> bool:
    return path.is_symlink() or path.is_junction()


def remove_map_or_copy(path: Path) -> None:
    if is_map(path):
        path.unlink()
        return
    if not path.exists():
        return
    if path.is_dir():
        import shutil

        shutil.rmtree(path)
        return
    path.unlink()


def link_file(source: Path, dest: Path) -> str:
    source = source.resolve()
    try:
        os.symlink(source, dest, target_is_directory=False)
        return "symlink"
    except OSError:
        completed = subprocess.run(
            ["cmd", "/c", "mklink", str(dest), str(source)],
            capture_output=True,
            text=True,
        )
        if completed.returncode == 0:
            return "symlink"
        import shutil

        shutil.copyfile(source, dest)
        return "copy-fallback"


def link_tree(source: Path, dest: Path) -> None:
    source = source.resolve()
    completed = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(dest), str(source)],
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        try:
            os.symlink(source, dest, target_is_directory=True)
        except OSError as error:
            raise SystemExit(f"junction failed: {dest} -> {source}: {completed.stderr.strip() or error}") from error


def maps_to(dest: Path, source: Path) -> bool:
    if not is_map(dest):
        return False
    try:
        return dest.resolve() == source.resolve()
    except OSError:
        return False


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
    if transform == "map":
        if frontmatter(source).get("alwaysApply") is not True:
            raise SystemExit(f"source missing alwaysApply: true: {source}")
        if maps_to(dest, source):
            return action
        if dest.is_file() and not is_map(dest) and dest.read_bytes() == source.read_bytes():
            return f"{action} copy-fallback"
        remove_map_or_copy(dest)
        kind = link_file(source, dest)
        if kind == "copy-fallback":
            return f"{action} copy-fallback"
    elif transform == "map-tree":
        if maps_to(dest, source):
            return action
        remove_map_or_copy(dest)
        link_tree(source, dest)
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
