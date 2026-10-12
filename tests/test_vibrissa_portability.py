import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from tdd_dsl.cli import main
from tdd_dsl.emitters.vibrissa import emit_vibrissa_files
from tdd_dsl.parser import parse_text


def contract(names):
    return 'suite "portable"\ntarget vibrissa "demo"\n' + ''.join(
        f'case {json.dumps(name)}:\n  given input:\n    {{}}\n'
        '  when call "test"\n  then error:\n    {"code":"InvalidParams"}\n'
        for name in names
    )


class VibrissaPortabilityTests(unittest.TestCase):
    def test_slug_suffixes_never_overwrite_literal_case_names(self):
        for names in (['a', 'a!', 'a-2'], ['a-2', 'a', 'a!'],
                      ['case', 'case-2', '!?', '漢字'],
                      ['x' * 85, 'x' * 80, 'x' * 78 + '-2']):
            with self.subTest(names=names):
                parsed = parse_text(contract(names))
                self.assertTrue(parsed.ok, parsed.diagnostics)
                files = emit_vibrissa_files(parsed.document)
                self.assertEqual(len({name for name, _ in files}), len(names))
                self.assertEqual([json.loads(text)['name'] for _, text in files], names)

    def test_windows_device_names_are_portable_regular_filenames(self):
        names = ['CON', 'prn', 'AUX', 'nul', 'COM1', 'LPT9', 'console']
        parsed = parse_text(contract(names))
        files = emit_vibrissa_files(parsed.document)
        reserved = {'con', 'prn', 'aux', 'nul', 'com1', 'lpt9'}
        self.assertFalse({Path(name).stem for name, _ in files} & reserved)
        self.assertIn('console.json', [name for name, _ in files])

    def test_cli_preserves_every_case(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source.tdd'
            source.write_text(contract(['a', 'a!', 'a-2']), encoding='utf-8')
            output = root / 'cases'
            with contextlib.redirect_stdout(io.StringIO()):
                result = main(['emit', '--target', 'vibrissa', '--out-dir', str(output), str(source)])
            self.assertEqual(result, 0)
            files = list(output.glob('*.json'))
            self.assertEqual(len(files), 3)
            self.assertEqual({json.loads(p.read_text(encoding='utf-8'))['name'] for p in files}, {'a', 'a!', 'a-2'})

    def test_cli_writes_canonical_lf(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source.tdd'
            source.write_text(contract(['single']), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(['emit', '--target', 'vibrissa', '--out-dir', str(root / 'out'), str(source)]), 0)
            self.assertNotIn(b'\r', (root / 'out' / 'single.json').read_bytes())


if __name__ == '__main__':
    unittest.main()
