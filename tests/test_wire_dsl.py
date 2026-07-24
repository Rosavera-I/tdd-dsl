import io
import json
import unittest
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path

from tdd_dsl.cli import main
from tdd_dsl.parser import parse_text
from tdd_dsl.wire import InProcessProvider, document_to_wire_irs

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
GOLDENS = ROOT / "tests" / "goldens"


def _parse_fixture(name: str):
    return parse_text((FIXTURES / name).read_text(encoding="utf-8"))


_MINIMAL_DOC = """suite "s"
target python "m"

mock server "api" as api:
  stub "ok":
    when request:
      {"method": "GET", "path": "/ok"}
    then return:
      {"status": 200}

case "c":
  given input:
    {"x": 1}
  when call "f"
  then equals:
    1
"""


class MockServerParserTests(unittest.TestCase):
    def test_parses_mock_server_block(self) -> None:
        result = _parse_fixture("valid_wire.tdd")

        self.assertTrue(result.ok, msg=str(result.diagnostics))
        self.assertEqual(len(result.document.mocks), 1)
        mock = result.document.mocks[0]
        self.assertEqual(mock.name, "payment_gateway")
        self.assertEqual(mock.alias, "gateway")
        self.assertEqual([stub.name for stub in mock.stubs], ["successful payment", "insufficient funds"])
        self.assertEqual(mock.stubs[0].request["method"], "POST")
        self.assertEqual(mock.stubs[0].response["status"], 200)

    def test_documents_without_mocks_still_parse(self) -> None:
        result = _parse_fixture("valid_minimal.tdd")

        self.assertTrue(result.ok)
        self.assertEqual(result.document.mocks, ())

    def test_stub_missing_then_return_is_diagnosed(self) -> None:
        result = _parse_fixture("invalid_wire_missing_return.tdd")

        self.assertIsNone(result.document)
        self.assertTrue(any("requires then return" in d.message for d in result.diagnostics))

    def test_stub_missing_when_request_is_diagnosed(self) -> None:
        source = _MINIMAL_DOC.replace(
            '    when request:\n      {"method": "GET", "path": "/ok"}\n', ""
        )
        result = parse_text(source)

        self.assertTrue(any("requires when request" in d.message for d in result.diagnostics))

    def test_mock_server_without_stubs_is_diagnosed(self) -> None:
        source = """suite "s"
target python "m"

mock server "api" as api:

case "c":
  given input:
    {"x": 1}
  when call "f"
  then equals:
    1
"""
        result = parse_text(source)

        self.assertTrue(any("requires at least one stub" in d.message for d in result.diagnostics))

    def test_unexpected_line_inside_mock_server_is_diagnosed(self) -> None:
        source = _MINIMAL_DOC.replace('  stub "ok":', '  banana:\n  stub "ok":')
        result = parse_text(source)

        self.assertTrue(any("expected 'stub" in d.message for d in result.diagnostics))

    def test_duplicate_when_request_is_diagnosed(self) -> None:
        source = _MINIMAL_DOC.replace(
            '    when request:\n      {"method": "GET", "path": "/ok"}\n',
            '    when request:\n      {"method": "GET", "path": "/ok"}\n'
            '    when request:\n      {"method": "GET", "path": "/other"}\n',
        )
        result = parse_text(source)

        self.assertTrue(any("duplicate when request" in d.message for d in result.diagnostics))


class MockServerValidatorTests(unittest.TestCase):
    def test_duplicate_server_alias_is_diagnosed(self) -> None:
        block = """
mock server "other" as api:
  stub "ok2":
    when request:
      {"method": "GET", "path": "/ok"}
    then return:
      {"status": 200}
"""
        result = parse_text(_MINIMAL_DOC + block)

        self.assertTrue(any("duplicate mock server alias 'api'" in d.message for d in result.diagnostics))

    def test_invalid_method_is_diagnosed(self) -> None:
        result = parse_text(_MINIMAL_DOC.replace('"method": "GET"', '"method": "YEET"'))

        self.assertTrue(any("valid HTTP method" in d.message for d in result.diagnostics))

    def test_relative_path_is_diagnosed(self) -> None:
        result = parse_text(_MINIMAL_DOC.replace('"path": "/ok"', '"path": "ok"'))

        self.assertTrue(any("path starting with '/'" in d.message for d in result.diagnostics))

    def test_non_object_request_is_diagnosed(self) -> None:
        result = parse_text(_MINIMAL_DOC.replace('{"method": "GET", "path": "/ok"}', '"nope"'))

        self.assertTrue(any("when request must be a JSON object" in d.message for d in result.diagnostics))

    def test_bad_status_is_diagnosed(self) -> None:
        result = parse_text(_MINIMAL_DOC.replace('{"status": 200}', '{"status": 42}'))

        self.assertTrue(any("status must be an HTTP status code" in d.message for d in result.diagnostics))


class WireLoweringTests(unittest.TestCase):
    def test_lowers_fixture_to_wire_ir(self) -> None:
        result = _parse_fixture("valid_wire.tdd")
        wire_irs = document_to_wire_irs(result.document, source_path="tests/fixtures/valid_wire.tdd")

        self.assertEqual(list(wire_irs), ["gateway"])
        ir = wire_irs["gateway"]
        self.assertEqual(ir.scenario_name, "Payment processing: payment_gateway")
        self.assertEqual(ir.service_url_env_var, "TDD_WIRE_GATEWAY_URL")
        self.assertEqual(len(ir.stubs), 2)
        self.assertEqual(ir.stubs[0].request.method, "POST")
        self.assertEqual(ir.stubs[0].source_line, 5)
        self.assertEqual(json.loads(ir.stubs[0].request.body_pattern), {"amount": 100, "currency": "USD"})

    def test_lowered_ir_runs_on_inprocess_provider(self) -> None:
        result = _parse_fixture("valid_wire.tdd")
        ir = document_to_wire_irs(result.document)["gateway"]
        provider = InProcessProvider()
        self.assertEqual(provider.validate(ir), [])

        url = provider.start(ir)
        try:
            request = urllib.request.Request(
                f"{url}/api/charge",
                data=json.dumps({"amount": 100, "currency": "USD"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request) as response:
                payload = json.loads(response.read())
        finally:
            provider.stop()

        self.assertEqual(payload, {"id": "ch_123", "status": "succeeded"})


class WireEmitCliTests(unittest.TestCase):
    def test_wire_emit_matches_golden(self) -> None:
        import os

        stdout = io.StringIO()
        previous_cwd = os.getcwd()
        os.chdir(ROOT)
        try:
            with redirect_stdout(stdout):
                exit_code = main(["wire", "emit", "tests/fixtures/valid_wire.tdd"])
        finally:
            os.chdir(previous_cwd)

        self.assertEqual(exit_code, 0)
        golden = (GOLDENS / "wire" / "valid_wire.json").read_text(encoding="utf-8")
        self.assertEqual(stdout.getvalue().replace("\r\n", "\n"), golden.replace("\r\n", "\n"))

    def test_wire_emit_is_stable_across_repeated_emits(self) -> None:
        outputs = []
        for _ in range(2):
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                main(["wire", "emit", str(FIXTURES / "valid_wire.tdd")])
            outputs.append(stdout.getvalue())

        self.assertEqual(outputs[0], outputs[1])

    def test_wire_emit_reports_diagnostics(self) -> None:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            exit_code = main(["wire", "emit", str(FIXTURES / "invalid_wire_missing_return.tdd")])

        self.assertEqual(exit_code, 1)
        self.assertIn("requires then return", stdout.getvalue())

    def test_wire_emit_without_mocks_fails(self) -> None:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            exit_code = main(["wire", "emit", str(FIXTURES / "valid_minimal.tdd")])

        self.assertEqual(exit_code, 1)
        self.assertIn("no mock server blocks", stdout.getvalue())

    def test_wire_emit_out_dir_writes_one_file_per_server(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as temp_dir:
            out_dir = Path(temp_dir) / "wire"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                exit_code = main([
                    "wire", "emit", str(FIXTURES / "valid_wire.tdd"), "--out-dir", str(out_dir),
                ])

            self.assertEqual(exit_code, 0)
            written = out_dir / "gateway.wire.json"
            self.assertTrue(written.exists())
            data = json.loads(written.read_text(encoding="utf-8"))
            self.assertEqual(data["serviceUrlEnvVar"], "TDD_WIRE_GATEWAY_URL")


if __name__ == "__main__":
    unittest.main()
