import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from tdd_dsl.cli import main
from tdd_dsl.parser import parse_text


def contract(payload, step="given input"):
    given = payload if step == "given input" else "{}"
    outcome = payload if step == "then equals" else "{}"
    return ('suite "JSON boundary"\ntarget vibrissa "demo"\ncase "probe":\n'
            f'  given input:\n    {given}\n  when call "echo"\n'
            f'  then equals:\n    {outcome}\n')


class JsonPayloadTests(unittest.TestCase):
    def test_nonfinite_payloads_are_rejected_before_emission(self):
        for token in ("NaN", "Infinity", "-Infinity", "1e999", "-1e999"):
            for step in ("given input", "then equals"):
                with self.subTest(token=token, step=step):
                    result = parse_text(contract('{"nested":[{"qty":' + token + '}]}', step))
                    self.assertFalse(result.ok)
                    self.assertTrue(any("non-finite" in d.message for d in result.diagnostics))

    def test_nonzero_underflow_is_rejected(self):
        for token in ("1e-999", "-1e-999", "1E-999", "0.001e-999", "1e-324"):
            for step in ("given input", "then equals"):
                with self.subTest(token=token, step=step):
                    result = parse_text(contract('{"qty":' + token + '}', step))
                    self.assertFalse(result.ok)
                    self.assertTrue(any("underflows to zero" in d.message for d in result.diagnostics))

    def test_actual_zero_and_finite_subnormal_values_remain_valid(self):
        for token, expected in (("0e-999", 0.0), ("-0.00e-999", -0.0),
                                ("0e999", 0.0), ("5e-324", 5e-324),
                                ("-5E-324", -5e-324)):
            with self.subTest(token=token):
                result = parse_text(contract('{"qty":' + token + '}'))
                self.assertTrue(result.ok, result.diagnostics)
                self.assertEqual(result.document.cases[0].step("given_input").value["qty"], expected)

    def test_duplicate_keys_are_rejected_including_decoded_escapes(self):
        for payload in ('{"qty":-1,"qty":1}', '{"nested":[{"qty":-1,"qty":1}]}',
                        '{"qty":-1,"q\\u0074y":1}'):
            for step in ("given input", "then equals"):
                with self.subTest(payload=payload, step=step):
                    result = parse_text(contract(payload, step))
                    self.assertFalse(result.ok)
                    self.assertTrue(any("duplicate JSON object key 'qty'" in d.message for d in result.diagnostics))

    def test_other_json_blocks_use_the_same_boundary(self):
        sources = [
            contract('{}').replace('then equals:\n    {}', 'then error:\n    {"code":"InvalidParams","code":"Other"}'),
            contract('{}').replace('target vibrissa', 'target typescript').replace('given input:\n    {}', 'given args:\n    [NaN]'),
            'suite "mock"\nmock server "demo" as demo:\n  stub "probe":\n'
            '    when request:\n      {"method":"GET","method":"POST"}\n'
            '    then return:\n      {"status":200,"body":Infinity}\n',
        ]
        for source in sources:
            with self.subTest(source=source):
                result = parse_text(source)
                self.assertFalse(result.ok)
                self.assertTrue(any("invalid JSON for" in d.message for d in result.diagnostics))

    def test_valid_finite_values_and_strings_are_preserved(self):
        result = parse_text(contract('{"qty":1e308,"tiny":1e-308,"text":"NaN Infinity","nested":[{"qty":1},{"qty":2}]}'))
        self.assertTrue(result.ok, result.diagnostics)
        value = result.document.cases[0].step("given_input").value
        self.assertEqual(value["qty"], 1e308)
        self.assertEqual(value["tiny"], 1e-308)
        self.assertEqual(value["nested"], [{"qty": 1}, {"qty": 2}])

    def test_invalid_cli_payload_does_not_touch_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'invalid.tdd'
            source.write_text(contract('{"qty":NaN}'), encoding='utf-8')
            output = root / 'cases'
            output.mkdir()
            sentinel = output / 'keep.json'
            sentinel.write_bytes(b'keep existing evidence\n')
            log = io.StringIO()
            with contextlib.redirect_stdout(log):
                status = main(['emit', '--target', 'vibrissa', '--out-dir', str(output), str(source)])
            self.assertEqual(status, 1)
            self.assertIn('non-finite', log.getvalue())
            self.assertEqual(list(output.iterdir()), [sentinel])
            self.assertEqual(sentinel.read_bytes(), b'keep existing evidence\n')


if __name__ == '__main__':
    unittest.main()
