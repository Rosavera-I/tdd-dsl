from pathlib import Path
import shutil
import tempfile
import textwrap
import unittest

from tdd_dsl.runner import run_file


class RunnerTests(unittest.TestCase):
    def test_python_runner_imports_target_module_from_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "calculator.py").write_text(
                "def add(a, b):\n"
                "    return a + b\n",
                encoding="utf-8",
            )
            contract = _write_contract(root, expected=5)

            result = run_file(contract, "python", cwd=root)

            self.assertEqual(result.exit_code, 0, result.output)
            self.assertIn(f"{contract}: ok", result.output)

    def test_python_runner_maps_assertion_failure_back_to_dsl_case(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "calculator.py").write_text(
                "def add(a, b):\n"
                "    return a + b\n",
                encoding="utf-8",
            )
            contract = _write_contract(root, expected=6)

            result = run_file(contract, "python", cwd=root)

            self.assertNotEqual(result.exit_code, 0)
            self.assertIn(f"{contract.as_posix()}:4:1: case 'adds two numbers': generated test failed", result.output)
            self.assertIn("AssertionError", result.output)


class UnsupportedTargetTests(unittest.TestCase):
    def test_unsupported_target_returns_diagnostic(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            contract = _write_contract(root, expected=5)

            result = run_file(contract, "java", cwd=root)

            self.assertEqual(result.exit_code, 2)
            self.assertIn("unsupported run target: java", result.output)


@unittest.skipUnless(shutil.which("go"), "go toolchain not installed")
class GoRunnerTests(unittest.TestCase):
    def test_go_runner_passes_against_local_package(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _write_go_package(root)
            contract = _write_contract(root, expected=5, language="go")

            result = run_file(contract, "go", cwd=root)

            self.assertEqual(result.exit_code, 0, result.output)
            self.assertIn(f"{contract}: ok", result.output)
            self.assertEqual(list(root.glob("*_tdd_test.go")), [])

    def test_go_runner_reports_assertion_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _write_go_package(root)
            contract = _write_contract(root, expected=6, language="go")

            result = run_file(contract, "go", cwd=root)

            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("FAIL", result.output)
            self.assertEqual(list(root.glob("*_tdd_test.go")), [])


@unittest.skipUnless(shutil.which("cargo"), "cargo toolchain not installed")
class RustRunnerTests(unittest.TestCase):
    def test_rust_runner_passes_against_local_crate(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _write_rust_crate(root)
            contract = _write_contract(root, expected=5, language="rust")

            result = run_file(contract, "rust", cwd=root)

            self.assertEqual(result.exit_code, 0, result.output)
            self.assertIn(f"{contract}: ok", result.output)
            self.assertEqual(list((root / "tests").glob("tdd_dsl_*.rs")), [])

    def test_rust_runner_reports_assertion_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _write_rust_crate(root)
            contract = _write_contract(root, expected=6, language="rust")

            result = run_file(contract, "rust", cwd=root)

            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("assert", result.output.lower())
            self.assertEqual(list((root / "tests").glob("tdd_dsl_*.rs")), [])


def _write_contract(root: Path, expected: int, language: str = "python") -> Path:
    contract = root / "contract.tdd"
    contract.write_text(
        textwrap.dedent(
            f"""\
            suite "Calculator"
            target {language} "calculator"

            case "adds two numbers":
              given input:
                {{"a": 2, "b": 3}}
              when call "add"
              then equals:
                {expected}
            """
        ),
        encoding="utf-8",
    )
    return contract


def _write_go_package(root: Path) -> None:
    (root / "go.mod").write_text("module calculator\n\ngo 1.21\n", encoding="utf-8")
    (root / "calculator.go").write_text(
        textwrap.dedent(
            """\
            package calculator

            func add(input map[string]interface{}) interface{} {
                return input["a"].(int) + input["b"].(int)
            }
            """
        ),
        encoding="utf-8",
    )


def _write_rust_crate(root: Path) -> None:
    (root / "Cargo.toml").write_text(
        textwrap.dedent(
            """\
            [package]
            name = "calculator"
            version = "0.1.0"
            edition = "2021"
            """
        ),
        encoding="utf-8",
    )
    (root / "src").mkdir()
    (root / "src" / "lib.rs").write_text(
        textwrap.dedent(
            """\
            use std::collections::HashMap;

            pub fn add(input: &HashMap<&str, i32>) -> i32 {
                input["a"] + input["b"]
            }
            """
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    unittest.main()
