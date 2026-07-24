# Lua Emitter (busted)

Generates idiomatic **Lua** specs for the [busted](https://lunarmodules.github.io/busted/) test framework.

---

## Framework Overview

| Attribute | Value |
|-----------|-------|
| **Framework** | [busted](https://lunarmodules.github.io/busted/) |
| **Assertion Library** | luassert (`assert.are.same`) |
| **Test Runner** | `busted` |
| **Assertion Style** | `assert.are.same(expected, actual)` (deep equality) |

---

## Target Declaration

```text
target lua "module_name"
```

The module is loaded with `require` at the top of the spec and bound to `subject`:

```lua
local subject = require("billing_policy")
```

All calls are made as `subject.functionName(...)`, so the module must return a table of functions.

---

## Generated Test Structure

### Minimal Example

**Input (.tdd):**
```text
suite "Calculator"
target lua "calculator"

case "adds two numbers":
  given input:
    {"a": 2, "b": 3}
  when call "add"
  then equals:
    5
```

**Output (.lua):**
```lua
local subject = require("calculator")

describe("Calculator", function()
  -- Source: tests/fixtures/valid_minimal.tdd:12
  it("adds two numbers", function()
    local result = subject.add({ a = 2, b = 3 })
    assert.are.same(5, result)
  end)
end)
```

### Complex Example

**Input (.tdd):**
```text
suite "Billing policy contract"
target lua "billing_policy"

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

**Output (.lua):**
```lua
local subject = require("billing_policy")

describe("Billing policy contract", function()
  -- Source: tests/fixtures/valid_billing_policy.tdd:25
  it("flags enterprise usage before charging", function()
    local result = subject.quoteSubscription({ account = { plan = "team", yearsActive = 1 }, usage = { projects = 91, seats = 42 } })
    assert.are.same("enterprise", result.tier)
    assert.are.same(nil, result.monthlyUsd)
    assert.are.same(true, result.requiresReview)
    assert.are.same("seat_count", result.reason)
  end)
end)
```

---

## Naming Conventions

Lua identifiers are never derived from names — the suite name and case names are passed verbatim as string arguments to `describe(...)` and `it(...)`:

```lua
describe("Billing policy contract", function()
  it("flags enterprise usage before charging", function() ... end)
end)
```

Strings are escaped (`\\`, `\"`, `\n`, `\r`, `\t`), so any case name is safe.

---

## Input Handling

### Object Input (Table)

Dict inputs become a single-line Lua table literal passed directly to the call:

```lua
local result = subject.add({ a = 2, b = 3 })
```

Keys that are valid Lua identifiers use `key = value` syntax; keys that are Lua keywords or contain other characters use bracket syntax:

```lua
{ ["end"] = 1, ["with space"] = 2 }
```

### List Input

Lists become sequence-style table literals:

```lua
local result = subject.process({ 1, 2, 3 })
```

### Scalar Input

```lua
local result = subject.getValue(42)
```

### Positional Args

When the case uses `given args`, each element is passed as a separate literal argument:

```lua
local result = subject.add(2, 3)
```

---

## Assertions & Matchers

### assert.are.same

The emitter uses luassert's `assert.are.same`, which performs deep (structural) equality — appropriate for comparing tables by contents rather than identity.

### Object Expected Value

Dict expected values generate one assertion per field, using dot access for identifier keys and bracket access otherwise. Nested dicts recurse into nested field assertions:

```lua
assert.are.same("enterprise", result.tier)
assert.are.same(nil, result.monthlyUsd)
assert.are.same(42, result.usage.seats)
```

### List / Scalar Expected Value

A single deep-equality assertion is used:

```lua
assert.are.same({ 1, 2, 3 }, result)
assert.are.same(5, result)
```

---

## Data Type Mapping

| JSON Type | Lua Literal |
|-----------|-------------|
| `null` | `nil` |
| `true`/`false` | `true`/`false` |
| Number | Literal integer or float |
| String | `"escaped string"` |
| Array | `{ item1, item2, ... }` (empty: `{}`) |
| Object | `{ key = value, ... }` (empty: `{}`) |

---

## Keyword & Identifier Rules

The `when call` value must be a valid Lua identifier (`[A-Za-z_][0-9A-Za-z_]*`) and must not be a Lua keyword (`end`, `function`, `local`, etc.). Otherwise the emitter raises an error:

```text
case "..." has invalid Lua call name 'end'
```

Table keys and field accessors are keyword-safe: reserved words are automatically emitted with bracket syntax (`["end"]`).

---

## Running Tests

### Install busted

```bash
luarocks install busted
```

### All Specs

```bash
busted
```

### Single File

```bash
busted spec/billing_policy_spec.lua
```

### Verbose Output

```bash
busted --verbose
```

---

## Source Map Comments

When source path is provided, each `it` block is preceded by a source location comment:

```lua
-- Source: tests/fixtures/valid_billing_policy.tdd:25
it("flags enterprise usage before charging", function() ... end)
```

---

## Limitations

1. **Module Shape**: The target module must be `require`-able and return a table whose functions match the `when call` names.

2. **`nil` Table Fields**: A `null` value inside an input object is emitted as `key = nil`, which in Lua is indistinguishable from omitting the key entirely.

3. **Single-Line Table Literals**: Inputs are emitted as one table literal on a single line, which can get long for large inputs.

4. **Asserting `nil` Fields**: `assert.are.same(nil, result.monthlyUsd)` passes both when the field is explicitly `nil` and when it is absent — Lua cannot distinguish the two.

---

## See Also

- [busted Documentation](https://lunarmodules.github.io/busted/)
- [luassert](https://github.com/lunarmodules/luassert)
- [LuaRocks](https://luarocks.org/)
