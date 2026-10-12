import json
import unittest

from tdd_dsl.parser import parse_text
from tdd_dsl.emitters.vibrissa import emit_vibrissa, emit_vibrissa_files


def source(expectation, targets='target vibrissa "demo"'):
    return f'''suite "Error contracts"
{targets}
case "reject invalid quantity":
  given input:
    {{"qty": -1}}
  when call "receive"
  then error:
    {json.dumps(expectation)}
'''


class VibrissaErrorTests(unittest.TestCase):
    def test_emits_error_expectation_without_success_expectation(self):
        expected = {"code": "InvalidParams", "message": "Invalid quantity"}
        parsed = parse_text(source(expected))
        self.assertTrue(parsed.ok, parsed.diagnostics)
        case = json.loads(emit_vibrissa(parsed.document))[0]
        self.assertEqual(case, {"name": "reject invalid quantity", "tool": "receive", "args": {"qty": -1}, "expectError": expected})
        files = emit_vibrissa_files(parsed.document)
        self.assertEqual(json.loads(files[0][1]), case)

    def test_accepts_code_or_message_and_preserves_escaped_text(self):
        for expected in ({"code": "-32602"}, {"message": 'line1\n"quoted"\\path'}):
            with self.subTest(expected=expected):
                parsed = parse_text(source(expected))
                self.assertTrue(parsed.ok, parsed.diagnostics)
                self.assertEqual(json.loads(emit_vibrissa(parsed.document))[0]["expectError"], expected)

    def test_rejects_weak_or_malformed_error_expectations(self):
        for value in ({}, [], None, {"typo": "ignored"}, {"code": -32602}, {"code": True}, {"code": ""}, {"code": "   "}, {"message": "  "}, {"message": {"typo": "ignored"}}):
            with self.subTest(value=value):
                parsed = parse_text(source(value))
                self.assertFalse(parsed.ok)
                self.assertTrue(any("then error" in d.message for d in parsed.diagnostics))

    def test_rejects_mixed_or_duplicate_outcomes(self):
        base = source({"code": "InvalidParams"})
        for extra in ('  then equals:\n    {"ok":true}\n', '  then error:\n    {"code":"InternalError"}\n'):
            parsed = parse_text(base + extra)
            self.assertFalse(parsed.ok)
            self.assertTrue(any("both then" in d.message or "duplicate then error" in d.message for d in parsed.diagnostics))

    def test_rejects_non_vibrissa_and_mixed_targets(self):
        for targets in ('target typescript "demo"', 'target vibrissa "demo"\ntarget python "demo"'):
            parsed = parse_text(source({"code": "InvalidParams"}, targets))
            self.assertFalse(parsed.ok)
            self.assertTrue(any("vibrissa-only" in d.message for d in parsed.diagnostics))


if __name__ == "__main__":
    unittest.main()
