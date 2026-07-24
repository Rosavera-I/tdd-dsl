"""Tests for the Zig test emitter."""

import subprocess
import sys
import tempfile
import os
import unittest
from pathlib import Path

from tdd_dsl.emitters.zig import emit_zig
from tdd_dsl.parser import parse_text

ROOT = Path(__file__).parent.parent
FIXTURES = ROOT / "tests" / "fixtures"


class ZigEmitterTests(unittest.TestCase):
    """Test suite for Zig test code generation."""

    def test_emits_std_and_module_imports(self) -> None:
        """Emitted code imports std and the target module."""
        source = '''
suite "Calculator"
target zig "calculator"

case "adds two numbers":
  given input:
    {"a": 1, "b": 2}
  when call "add"
  then equals:
    3
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn('const std = @import("std");', output)
        self.assertIn('const calculator = @import("calculator");', output)

    def test_emits_test_block_with_raw_case_name(self) -> None:
        """Zig test names are the raw case name as a string literal."""
        source = '''
suite "Calculator"
target zig "calc"

case "adds two numbers":
  given input:
    1
  when call "add"
  then equals:
    3
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn('test "adds two numbers" {', output)

    def test_escapes_quotes_in_test_names(self) -> None:
        """Quotes and backslashes in case names are escaped."""
        source = '''
suite "Escaper"
target zig "escaper"

case "handles \\"quoted\\" names":
  given input:
    1
  when call "handle"
  then equals:
    1
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn('test "handles \\"quoted\\" names" {', output)

    def test_emits_expect_equal_call(self) -> None:
        """Assertions use try std.testing.expectEqual()."""
        source = '''
suite "Calculator"
target zig "calc"

case "returns constant":
  given input:
    5
  when call "get_value"
  then equals:
    42
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn("try std.testing.expectEqual(42, result);", output)

    def test_emits_expect_equal_strings_for_string_expected(self) -> None:
        """String expected values use expectEqualStrings."""
        source = '''
suite "Greeter"
target zig "greeter"

case "returns greeting":
  given input:
    "World"
  when call "greet"
  then equals:
    "Hello, World!"
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn('greeter.greet("World")', output)
        self.assertIn('try std.testing.expectEqualStrings("Hello, World!", result);', output)

    def test_emits_anonymous_struct_literal_for_dict_input(self) -> None:
        """Dict inputs use Zig anonymous struct literal syntax."""
        source = '''
suite "Calculator"
target zig "calc"

case "adds two numbers":
  given input:
    {"a": 1, "b": 2}
  when call "add"
  then equals:
    3
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn("const input = .{ .a = 1, .b = 2 };", output)
        self.assertIn("calc.add(input)", output)

    def test_preserves_json_key_names(self) -> None:
        """camelCase JSON keys are preserved as-is in struct literals."""
        source = '''
suite "Billing"
target zig "billing"

case "quotes a plan":
  given input:
    {"yearsActive": 7, "planName": "legacy"}
  when call "quote"
  then equals:
    1
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn('.yearsActive = 7', output)
        self.assertIn('.planName = "legacy"', output)

    def test_quotes_keyword_and_invalid_field_names(self) -> None:
        """Keys that are Zig keywords or invalid identifiers use .@"key" syntax."""
        source = '''
suite "Fields"
target zig "fields"

case "handles awkward field names":
  given input:
    {"const": 1, "kebab-case": 2}
  when call "handle"
  then equals:
    1
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn('.@"const" = 1', output)
        self.assertIn('.@"kebab-case" = 2', output)

    def test_emits_array_literal_for_list_input(self) -> None:
        """List inputs use Zig anonymous tuple literal syntax."""
        source = '''
suite "Sorter"
target zig "sorter"

case "sorts numbers":
  given input:
    [3, 1, 2]
  when call "sort"
  then equals:
    [1, 2, 3]
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn("const input = .{ 3, 1, 2 };", output)
        self.assertIn("try std.testing.expectEqual(.{ 1, 2, 3 }, result);", output)

    def test_handles_null_values(self) -> None:
        """Null values emit as Zig null."""
        source = '''
suite "Maybe"
target zig "maybe"

case "returns null":
  given input:
    null
  when call "do_nothing"
  then equals:
    null
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn("maybe.do_nothing(null)", output)
        self.assertIn("try std.testing.expectEqual(null, result);", output)

    def test_handles_boolean_values(self) -> None:
        """Boolean values emit as true/false."""
        source = '''
suite "Checker"
target zig "checker"

case "returns true":
  given input:
    true
  when call "is_valid"
  then equals:
    true
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn("checker.is_valid(true)", output)
        self.assertIn("try std.testing.expectEqual(true, result);", output)

    def test_handles_complex_module_paths(self) -> None:
        """Module paths with slashes use the last segment."""
        source = '''
suite "Calculator"
target zig "my_app/utils"

case "adds":
  given input:
    1
  when call "add"
  then equals:
    2
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn('const utils = @import("utils");', output)
        self.assertIn("utils.add(1)", output)

    def test_emits_field_assertions_for_dict_expected(self) -> None:
        """Dict expected values generate field-by-field assertions."""
        source = '''
suite "User"
target zig "user"

case "creates user":
  given input:
    {"name": "Alice", "age": 30}
  when call "create_user"
  then equals:
    {"name": "Alice", "active": true}
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")

        self.assertIn('try std.testing.expectEqualStrings("Alice", result.name);', output)
        self.assertIn("try std.testing.expectEqual(true, result.active);", output)

    def test_raises_for_missing_target(self) -> None:
        """Emitting without a zig target raises ValueError."""
        source = '''
suite "Calculator"
target python "calculator"

case "adds":
  given input:
    1
  when call "add"
  then equals:
    2
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        with self.assertRaises(ValueError):
            emit_zig(result.document, target_name="zig")

    def test_emits_source_map_comment(self) -> None:
        """Source path produces // Source: path:line comments."""
        source = '''
suite "Calculator"
target zig "calc"

case "adds":
  given input:
    1
  when call "add"
  then equals:
    2
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig", source_path="tests/fixtures/example.tdd")

        self.assertIn("// Source: tests/fixtures/example.tdd:", output)

    def test_cli_emits_zig(self) -> None:
        """CLI supports --target zig for emit command."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.tdd', delete=False) as f:
            f.write('''suite "Calculator"
target zig "calculator"

case "adds two numbers":
  given input:
    1
  when call "add"
  then equals:
    3
''')
            temp_path = f.name

        try:
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "tdd_dsl",
                    "emit",
                    "--target",
                    "zig",
                    temp_path,
                ],
                cwd=ROOT,
                env={"PYTHONPATH": str(ROOT / "src")},
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn('const std = @import("std");', completed.stdout)
            self.assertIn('test "adds two numbers" {', completed.stdout)
            self.assertIn("try std.testing.expectEqual(3, result);", completed.stdout)
        finally:
            os.unlink(temp_path)

    def test_emits_given_args_as_positional(self) -> None:
        source = '''
suite "Matcher"
target zig "match"

case "matches equal objects":
  given args:
    [1, 2]
  when call "matches"
  then equals:
    true
'''
        result = parse_text(source)
        self.assertIsNotNone(result.document)
        output = emit_zig(result.document, target_name="zig")
        self.assertIn("const result = match.matches(1, 2);", output)
        self.assertIn("try std.testing.expectEqual(true, result);", output)


if __name__ == "__main__":
    unittest.main()
