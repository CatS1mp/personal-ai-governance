from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import eval_golden  # noqa: E402
import export_cursor  # noqa: E402
import validate  # noqa: E402


class ValidateTests(unittest.TestCase):
    def test_registry_and_fixtures(self):
        self.assertEqual(validate.validate_all(ROOT), [])


class ConflictTests(unittest.TestCase):
    def test_fixtures(self):
        self.assertEqual(validate.validate_conflict_fixtures(ROOT), [])


class ExportTests(unittest.TestCase):
    def test_dry_run_and_write(self):
        actions = export_cursor.run(ROOT, None, True)
        self.assertEqual(len(actions), 2)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "cursor"
            export_cursor.run(ROOT, str(dest), False)
            mdc = dest / "rules" / "ai-governance.mdc"
            skill = dest / "skills" / "instruction-governance" / "SKILL.md"
            self.assertTrue(mdc.is_file())
            self.assertTrue(skill.is_file())
            self.assertTrue(export_cursor.is_map(dest / "skills" / "instruction-governance"))
            self.assertTrue(
                export_cursor.maps_to(
                    dest / "skills" / "instruction-governance",
                    ROOT / "skills" / "instruction-governance",
                )
            )
            text = mdc.read_text(encoding="utf-8")
            self.assertIn("alwaysApply: true", text)
            self.assertIn("instruction-governance", text)
            self.assertEqual(text, (ROOT / "rules" / "meta-governance.md").read_text(encoding="utf-8"))
            export_cursor.run(ROOT, str(dest), False)
            self.assertTrue(mdc.is_file())

    def test_refuse_external_live(self):
        protected = export_cursor.protected_paths(
            validate.load_yaml(ROOT / "governance" / "registry.yaml")
        )
        hit = export_cursor.overlaps_protected(
            Path("C:/Users/ADMIN/.cursor/rules/study-cases.mdc"),
            protected,
        )
        self.assertIsNotNone(hit)


class GoldenProtocolTests(unittest.TestCase):
    def test_protocol_has_eight_cases(self):
        self.assertEqual(eval_golden.validate_protocol(ROOT), [])


if __name__ == "__main__":
    unittest.main()
