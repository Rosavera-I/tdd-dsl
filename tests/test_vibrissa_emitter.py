from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tdd_dsl.emitters.vibrissa import case_to_vibrissa, emit_vibrissa, emit_vibrissa_files
from tdd_dsl.parser import parse_text


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
ALLOWED_KEYS = frozenset({"name", "tool", "args", "expect"})


class VibrissaEmitterTests(unittest.TestCase):
    def test_emit_vibrissa_array_for_fixture(self) -> None:
        result = parse_text((FIXTURES / "valid_vibrissa.tdd").read_text(encoding="utf-8"))
        assert result.document is not None

        output = emit_vibrissa(result.document)
        cases = json.loads(output)

        self.assertIsInstance(cases, list)
        self.assertEqual(len(cases), 2)
        self.assertEqual(list(cases[0].keys()), ["name", "tool", "args", "expect"])
        self.assertEqual(cases[0]["tool"], "echo")
        self.assertEqual(cases[0]["args"], {"text": "hello"})
        self.assertEqual(cases[0]["expect"]["content"][0]["text"], "hello")
        self.assertEqual(cases[1]["tool"], "GET TIME")
        for case in cases:
            self.assertTrue(ALLOWED_KEYS.issuperset(case.keys()))
            self.assertIsInstance(case["tool"], str)
            self.assertTrue(case["tool"])
            self.assertIsInstance(case["args"], dict)

    def test_emit_vibrissa_files_slug_and_collision(self) -> None:
        source = """\
suite "Slug suite"
target vibrissa "demo"

case "Echo Basic":
  given input:
    {"text": "a"}
  when call "echo"
  then equals:
    {"ok": true}

case "echo basic":
  given input:
    {"text": "b"}
  when call "echo"
  then equals:
    {"ok": true}
"""
        result = parse_text(source)
        assert result.document is not None
        files = emit_vibrissa_files(result.document)
        names = [name for name, _ in files]
        self.assertEqual(names, ["echo-basic.json", "echo-basic-2.json"])
        first = json.loads(files[0][1])
        self.assertEqual(first["name"], "Echo Basic")
        self.assertEqual(list(first.keys()), ["name", "tool", "args", "expect"])

    def test_case_to_vibrissa_maps_fields(self) -> None:
        result = parse_text((FIXTURES / "valid_vibrissa.tdd").read_text(encoding="utf-8"))
        assert result.document is not None
        payload = case_to_vibrissa(result.document.cases[0])
        self.assertEqual(payload["name"], "echo basic")
        self.assertEqual(payload["tool"], "echo")

    def test_invalid_array_input_is_rejected(self) -> None:
        result = parse_text((FIXTURES / "invalid_vibrissa_array_input.tdd").read_text(encoding="utf-8"))
        self.assertTrue(result.diagnostics)
        self.assertTrue(
            any("JSON object" in diagnostic.message for diagnostic in result.diagnostics)
        )

    def test_cli_emit_vibrissa_outputs_json_array(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "tdd_dsl",
                "emit",
                "--target",
                "vibrissa",
                str(FIXTURES / "valid_vibrissa.tdd"),
            ],
            cwd=ROOT,
            env={"PYTHONPATH": str(ROOT / "src")},
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        cases = json.loads(completed.stdout)
        self.assertEqual(cases[0]["tool"], "echo")

    def test_cli_emit_vibrissa_out_dir_writes_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "cases"
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "tdd_dsl",
                    "emit",
                    "--target",
                    "vibrissa",
                    "--out-dir",
                    str(out_dir),
                    str(FIXTURES / "valid_vibrissa.tdd"),
                ],
                cwd=ROOT,
                env={"PYTHONPATH": str(ROOT / "src")},
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
            written = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
            self.assertEqual(len(written), 2)
            echo_path = out_dir / "echo-basic.json"
            self.assertTrue(echo_path.is_file())
            payload = json.loads(echo_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["tool"], "echo")
            get_time = out_dir / "get-time-converts-timezones.json"
            self.assertTrue(get_time.is_file())
            self.assertEqual(json.loads(get_time.read_text(encoding="utf-8"))["tool"], "GET TIME")

    def test_cli_out_dir_rejected_for_other_targets(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "tdd_dsl",
                "emit",
                "--target",
                "python",
                "--out-dir",
                "tmp-out",
                str(FIXTURES / "valid_minimal.tdd"),
            ],
            cwd=ROOT,
            env={"PYTHONPATH": str(ROOT / "src")},
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("--out-dir", completed.stderr)


if __name__ == "__main__":
    unittest.main()
