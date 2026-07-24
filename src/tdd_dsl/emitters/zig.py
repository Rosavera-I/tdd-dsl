"""Zig test emitter for tdd-dsl.

Generates idiomatic Zig tests using the std.testing framework with:
- `test "name"` string-literal test declarations preserving raw case names
- Anonymous struct literals (`.{ .a = 2 }`) preserving JSON key names
- `try std.testing.expectEqual(...)` for value assertions
- `try std.testing.expectEqualStrings(...)` for string assertions
- Field-by-field assertions for object expected values
"""

from __future__ import annotations

import re

from pathlib import Path

from tdd_dsl.ast import Case, Document, Target
from tdd_dsl.emitters.call_args import call_arg_values, has_given_args


_ZIG_KEYWORDS = {
    "addrspace", "align", "allowzero", "and", "anyframe", "anytype", "asm",
    "async", "await", "break", "callconv", "catch", "comptime", "const",
    "continue", "defer", "else", "enum", "errdefer", "error", "export",
    "extern", "fn", "for", "if", "inline", "linksection", "noalias",
    "noinline", "nosuspend", "opaque", "or", "orelse", "packed", "pub",
    "resume", "return", "struct", "suspend", "switch", "test", "threadlocal",
    "try", "union", "unreachable", "usingnamespace", "var", "volatile",
    "while",
    # Reserved literal / primitive-value identifiers
    "true", "false", "null", "undefined",
}


def emit_zig(document: Document, target_name: str = "zig", source_path: str | Path | None = None) -> str:
    """Emit Zig test file from a TDD DSL document."""
    target = _find_target(document, target_name)
    module_name = _zig_module_name(target.module)

    lines = [
        'const std = @import("std");',
        f'const {module_name} = @import("{module_name}");',
        "",
    ]

    for case in document.cases:
        if source_path is not None:
            lines.append(_source_map_comment(source_path, case))
        lines.append(f'test {_zig_string(case.name)} {{')
        lines.extend(_test_body(case, module_name))
        lines.append("}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _find_target(document: Document, language: str) -> Target:
    for target in document.targets:
        if target.language == language:
            return target
    raise ValueError(f"document does not declare target {language!r}")


def _zig_module_name(module: str) -> str:
    """Extract a valid Zig identifier for the imported module.

    Handles:
    - Simple names: "calculator" -> "calculator"
    - Paths with slashes: "my_app/utils" -> "utils"
    - Dotted paths: "my.lib.calculator" -> "calculator"
    """
    parts = re.split(r"[/\.]", module)
    name = parts[-1] if parts else module

    # Sanitize to a valid Zig identifier
    name = re.sub(r"[^A-Za-z0-9_]", "_", name)

    if name and name[0].isdigit():
        name = "mod_" + name

    if name in _ZIG_KEYWORDS or name == "std":
        name = name + "_module"

    if not name or not _is_valid_zig_identifier(name):
        name = "main"

    return name


def _test_body(case: Case, module_name: str) -> list[str]:
    """Generate the body of a Zig test block."""
    lines: list[str] = []

    expected_step = case.step("then_equals")
    call_name = _call_name(case)

    if expected_step is None:
        raise ValueError(f"case {case.name!r} is missing then equals")

    expected_value = expected_step.value

    if has_given_args(case):
        args = ", ".join(_zig_literal(value) for value in call_arg_values(case))
        lines.append(f"    const result = {module_name}.{call_name}({args});")
    else:
        input_value = call_arg_values(case)[0]
        if isinstance(input_value, dict):
            if input_value:
                lines.append(f"    // Input: {_zig_comment_repr(input_value)}")
                lines.append(f"    const input = {_zig_struct_literal(input_value)};")
                input_arg = "input"
            else:
                input_arg = ".{}"
        elif isinstance(input_value, (list, tuple)):
            if input_value:
                lines.append(f"    // Input: {_zig_comment_repr(input_value)}")
                lines.append(f"    const input = {_zig_array_literal(input_value)};")
                input_arg = "input"
            else:
                input_arg = ".{}"
        elif input_value is None:
            input_arg = "null"
        else:
            input_arg = _zig_literal(input_value)
        lines.append(f"    const result = {module_name}.{call_name}({input_arg});")
    lines.append("")

    if isinstance(expected_value, dict) and expected_value:
        lines.append(f"    // Expected: {_zig_comment_repr(expected_value)}")
        for key, val in expected_value.items():
            field_accessor = f"result.{_zig_field_name(str(key))}"
            if isinstance(val, str):
                lines.append(f"    try std.testing.expectEqualStrings({_zig_string(val)}, {field_accessor});")
            else:
                lines.append(f"    try std.testing.expectEqual({_zig_literal(val)}, {field_accessor});")
    elif isinstance(expected_value, str):
        lines.append(f"    try std.testing.expectEqualStrings({_zig_string(expected_value)}, result);")
    else:
        lines.append(f"    try std.testing.expectEqual({_zig_literal(expected_value)}, result);")

    return lines


def _call_name(case: Case) -> str:
    step = case.step("when_call")
    if step is None:
        raise ValueError(f"case {case.name!r} is missing when call")
    value = str(step.value)
    if not _is_valid_zig_identifier(value) or value in _ZIG_KEYWORDS:
        raise ValueError(f"case {case.name!r} has invalid Zig call name {value!r}")
    return value


def _is_valid_zig_identifier(value: str) -> bool:
    """Check if a string is a valid (bare) Zig identifier."""
    if not value:
        return False
    return bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value))


def _zig_field_name(key: str) -> str:
    """Return a Zig field name, quoting with @"..." when necessary.

    JSON key names are preserved as-is; keys that are not valid Zig
    identifiers (or that collide with Zig keywords) use the quoted
    identifier syntax: .@"key".
    """
    if _is_valid_zig_identifier(key) and key not in _ZIG_KEYWORDS:
        return key
    return f'@{_zig_string(key)}'


def _zig_literal(value: object) -> str:
    """Convert a Python value to a Zig literal."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return str(value)
    if isinstance(value, str):
        return _zig_string(value)
    if isinstance(value, (list, tuple)):
        return _zig_array_literal(value)
    if isinstance(value, dict):
        return _zig_struct_literal(value)
    return str(value)


def _zig_string(value: str) -> str:
    """Return a Zig string literal with proper escaping."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    escaped = escaped.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    return f'"{escaped}"'


def _zig_array_literal(value: list | tuple) -> str:
    """Convert a list to a Zig anonymous tuple literal."""
    if not value:
        return ".{}"
    items = ", ".join(_zig_literal(item) for item in value)
    return f".{{ {items} }}"


def _zig_struct_literal(value: dict) -> str:
    """Convert a dict to a Zig anonymous struct literal.

    JSON key names are preserved as-is; invalid or keyword field names use
    the quoted identifier syntax (.@"key").
    """
    if not value:
        return ".{}"
    pairs = ", ".join(f".{_zig_field_name(str(k))} = {_zig_literal(v)}" for k, v in value.items())
    return f".{{ {pairs} }}"


def _zig_comment_repr(value: object) -> str:
    """Return a truncated string representation for comments."""
    s = repr(value)
    if len(s) > 60:
        s = s[:57] + "..."
    return s


def _source_map_comment(source_path: str | Path, case: Case) -> str:
    return f"// Source: {Path(source_path).as_posix()}:{case.line}"
