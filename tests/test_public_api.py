from pathlib import Path
import unittest

import tdd_dsl

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"


class PublicApiTests(unittest.TestCase):
    def test_parse_accepts_a_file_path(self) -> None:
        document = tdd_dsl.parse(FIXTURES / "valid_minimal.tdd")

        self.assertEqual(document.suite, "Calculator")
        self.assertTrue(document.cases)

    def test_parse_accepts_a_path_string(self) -> None:
        document = tdd_dsl.parse(str(FIXTURES / "valid_minimal.tdd"))

        self.assertEqual(document.suite, "Calculator")

    def test_parse_accepts_source_text(self) -> None:
        source = (FIXTURES / "valid_minimal.tdd").read_text(encoding="utf-8")
        document = tdd_dsl.parse(source)

        self.assertEqual(document.suite, "Calculator")

    def test_parse_raises_with_diagnostics_for_invalid_contract(self) -> None:
        with self.assertRaises(ValueError) as caught:
            tdd_dsl.parse(FIXTURES / "invalid_missing_then.tdd")

        self.assertIn("contract failed to parse", str(caught.exception))

    def test_validate_returns_no_diagnostics_for_valid_document(self) -> None:
        document = tdd_dsl.parse(FIXTURES / "valid_minimal.tdd")

        self.assertEqual(tdd_dsl.validate(document), ())

    def test_emit_matches_readme_workflow(self) -> None:
        document = tdd_dsl.parse(FIXTURES / "valid_minimal.tdd")
        python_code = tdd_dsl.emit(document, target="python")

        self.assertIn("def test_", python_code)
        self.assertIn("assert", python_code)

    def test_emit_supports_every_cli_target(self) -> None:
        from tdd_dsl.cli import _EMIT_TARGETS

        document = tdd_dsl.parse(FIXTURES / "valid_minimal.tdd")
        vibrissa_document = tdd_dsl.parse(FIXTURES / "valid_vibrissa.tdd")
        for target in _EMIT_TARGETS:
            with self.subTest(target=target):
                source = vibrissa_document if target == "vibrissa" else document
                self.assertTrue(tdd_dsl.emit(source, target=target).strip())

    def test_emit_rejects_unknown_target(self) -> None:
        document = tdd_dsl.parse(FIXTURES / "valid_minimal.tdd")

        with self.assertRaises(ValueError):
            tdd_dsl.emit(document, target="cobol")


if __name__ == "__main__":
    unittest.main()
