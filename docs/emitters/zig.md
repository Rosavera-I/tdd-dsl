# Zig Emitter (std.testing)

## Framework Overview

| Attribute | Value |
|-----------|-------|
| **Framework** | [Zig Standard Library](https://ziglang.org/documentation/master/std/) (`std.testing`) |
| **Test Runner** | `zig test` |
| **Minimum Zig Version** | 0.12+ recommended |
| **Assertion Style** | `try std.testing.expectEqual(expected, actual)` |

---

## Target Declaration

```text
target zig "module_name"
```

The last segment of the module path is used for the import:
- `calculator` → `const calculator = @import("calculator");`
- `my_app/utils` → `const utils = @import("utils");`

Generated calls are qualified through the module: `calculator.add(input)`.

---

## Generated Test Structure

### Minimal Example

**Input (.tdd):** `tests/fixtures/valid_minimal.tdd`
```text
suite "Calculator"
target zig "calculator"

case "adds two numbers":
  given input:
    {"a": 2, "b": 3}
  when call "add"
  then equals:
    5
```

**Output (.zig):** `tests/goldens/zig/valid_minimal.zig`
```zig
const std = @import("std");
const calculator = @import("calculator");

// Source: tests/fixtures/valid_minimal.tdd:12
test "adds two numbers" {
    // Input: {'a': 2, 'b': 3}
    const input = .{ .a = 2, .b = 3 };
    const result = calculator.add(input);

    try std.testing.expectEqual(5, result);
}
```

### Complex Example

**Input (.tdd):** `tests/fixtures/valid_billing_policy.tdd`
```text
suite "Billing policy contract"
target zig "billing_policy"

case "flags enterprise usage before charging":
  given input:
    {
      "account": {"plan": "team", "yearsActive": 1},
      "usage": {"projects": 91, "seats": 42}
    }
  when call "quoteSubscription"
  then equals:
    {
      "tier": "enterprise",
      "monthlyUsd": null,
      "requiresReview": true,
      "reason": "seat_count"
    }
```

**Output (.zig):** `tests/goldens/zig/valid_billing_policy.zig`
```zig
// Source: tests/fixtures/valid_billing_policy.tdd:25
test "flags enterprise usage before charging" {
    // Input: {'account': {'plan': 'team', 'yearsActive': 1}, 'usage': ...
    const input = .{ .account = .{ .plan = "team", .yearsActive = 1 }, .usage = .{ .projects = 91, .seats = 42 } };
    const result = billing_policy.quoteSubscription(input);

    // Expected: {'tier': 'enterprise', 'monthlyUsd': None, 'requiresRevie...
    try std.testing.expectEqualStrings("enterprise", result.tier);
    try std.testing.expectEqual(null, result.monthlyUsd);
    try std.testing.expectEqual(true, result.requiresReview);
    try std.testing.expectEqualStrings("seat_count", result.reason);
}
```

---

## Naming Conventions

### Test Names

Zig uses string literals for test names (unlike function name conventions), so
test names preserve the exact case name from the `.tdd` file. Backslashes and
double quotes are escaped:

| Case Name | Test Declaration |
|-----------|------------------|
| `adds two numbers` | `test "adds two numbers" { ... }` |
| `handles special!` | `test "handles special!" { ... }` |
| `Edge Case` | `test "Edge Case" { ... }` |
| `says "hi"` | `test "says \"hi\"" { ... }` |

### Field Names

JSON key names are preserved as-is (no snake_case conversion). Keys that are
not valid Zig identifiers, or that collide with Zig keywords, use the quoted
identifier syntax:

```zig
// JSON: {"yearsActive": 7}
const input = .{ .yearsActive = 7 };

// JSON: {"const": 1, "kebab-case": 2}
const input = .{ .@"const" = 1, .@"kebab-case" = 2 };
```

---

## Data Structures

### Anonymous Struct Literals

Zig's anonymous structs map naturally to JSON objects. Struct literals are
emitted on a single line, nesting as needed:

```zig
// JSON: {"a": 2, "b": 3}
const input = .{ .a = 2, .b = 3 };

// Nested JSON: {"user": {"name": "Alice"}}
const input = .{ .user = .{ .name = "Alice" } };
```

### Arrays

JSON arrays emit as anonymous tuple literals:

```zig
// JSON: [1, 2, 3]
const input = .{ 1, 2, 3 };
```

### Scalars

| JSON | Zig |
|------|-----|
| `"text"` | `"text"` (escaped) |
| `null` | `null` |
| `true` / `false` | `true` / `false` |
| `42` / `4.5` | `42` / `4.5` |

### Positional Arguments

`given args` emits a positional call instead of an `input` binding:

```zig
// given args: [1, 2]  /  when call "matches"
const result = match.matches(1, 2);
```

---

## Assertions

### expectEqual

Non-string expected values use a single assertion:

```zig
try std.testing.expectEqual(5, result);
```

### expectEqualStrings

String expected values use the string-specific assertion:

```zig
try std.testing.expectEqualStrings("Hello, World!", result);
```

### Field-by-Field Assertions

Object expected values generate one assertion per field, choosing
`expectEqualStrings` for strings and `expectEqual` otherwise:

```zig
try std.testing.expectEqualStrings("enterprise", result.tier);
try std.testing.expectEqual(null, result.monthlyUsd);
try std.testing.expectEqual(true, result.requiresReview);
```

---

## Source Maps

When emitted through the CLI, each test is preceded by a comment pointing back
to the originating `.tdd` case:

```zig
// Source: tests/fixtures/valid_minimal.tdd:12
```

---

## Running Tests

### Emit

```bash
tdd-dsl emit --target zig contract.tdd > calculator_test.zig
```

### Single File

```bash
zig test calculator_test.zig
```

### With Release Mode

```bash
zig test -O ReleaseSafe calculator_test.zig
```

---

## Implementation

- **Emitter**: `src/tdd_dsl/emitters/zig.py` (`emit_zig`)
- **CLI**: `tdd-dsl emit --target zig` (emit-only; not a `run` target)
- **Golden fixtures**: `tests/goldens/zig/`
- **Unit tests**: `tests/test_zig_emitter.py`

### Design Decisions

1. **Struct literals**: Anonymous structs (`.{ ... }`), leaving the concrete
   types to be inferred from the function under test.
2. **Untyped literals**: Expected values are emitted as plain literals
   (no `@as(...)` coercions); Zig's comptime coercion resolves types against
   the result.
3. **Allocators / error unions**: Not modeled; generated calls are plain
   `module.fn(input)` expressions.

---

## See Also

- [Zig Language Reference](https://ziglang.org/documentation/master/)
- [Zig Standard Library Documentation](https://ziglang.org/documentation/master/std/)
- [Zig Test Documentation](https://ziglang.org/documentation/master/#Test)
