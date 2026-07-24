# Ruby Emitter (RSpec)

Generates idiomatic **RSpec** specs from TDD DSL contracts.

---

## Framework Overview

| Attribute | Value |
|-----------|-------|
| **Framework** | [RSpec](https://rspec.info/) |
| **Test Runner** | `rspec` |
| **File Convention** | `*_spec.rb` |
| **Assertion Style** | `expect(result).to eq(expected)` |

---

## Target Declaration

```text
target ruby "module_name"
```

The module is loaded with `require` at the top of the spec:

```ruby
require "billing_policy"
```

Calls are made as bare method calls (`quoteSubscription(...)`), so the `when call` name must resolve to a method available at the top level after the `require`.

---

## Generated Test Structure

### Minimal Example

**Input (.tdd):**
```text
suite "Calculator"
target ruby "calculator"

case "adds two numbers":
  given input:
    {"a": 2, "b": 3}
  when call "add"
  then equals:
    5
```

**Output (_spec.rb):**
```ruby
require "calculator"

RSpec.describe "Calculator" do
  # Source: tests/fixtures/valid_minimal.tdd:12
  it "adds two numbers" do
    result = add(a: 2, b: 3)
    expect(result).to eq(5)
  end
end
```

### Complex Example

**Input (.tdd):**
```text
suite "Billing policy contract"
target ruby "billing_policy"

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

**Output (_spec.rb):**
```ruby
require "billing_policy"

RSpec.describe "Billing policy contract" do
  # Source: tests/fixtures/valid_billing_policy.tdd:25
  it "flags enterprise usage before charging" do
    result = quoteSubscription(account: { plan: "team", yearsActive: 1 }, usage: { projects: 91, seats: 42 })
    expect(result).to eq({ tier: "enterprise", monthlyUsd: nil, requiresReview: true, reason: "seat_count" })
  end
end
```

---

## Naming Conventions

Ruby identifiers are never derived from names — the suite name and case names are passed verbatim as strings to `RSpec.describe` and `it`:

```ruby
RSpec.describe "Billing policy contract" do
  it "flags enterprise usage before charging" do ... end
end
```

Strings are escaped (`\\`, `\"`, `\n`, `\r`, `\t`), so any case name is safe.

---

## Input Handling

### Object Input → Keyword Arguments

When the input is an object and every key is symbol-safe (matches `[a-z_][0-9A-Za-z_]*[!?=]?` and is not a Ruby keyword), the object is expanded into keyword arguments:

```ruby
result = add(a: 2, b: 3)
```

If any key is not symbol-safe, the whole object is passed as a single hash literal instead.

### List Input

```ruby
result = process([1, 2, 3])
```

### Scalar Input

```ruby
result = getValue(42)
```

### Positional Args

When the case uses `given args`, each element is passed as a separate literal argument:

```ruby
result = add(2, 3)
```

---

## Assertions & Matchers

The emitter always generates a single equality assertion, regardless of the expected value's shape:

```ruby
expect(result).to eq(5)
expect(result).to eq([1, 2, 3])
expect(result).to eq({ tier: "enterprise", monthlyUsd: nil, requiresReview: true, reason: "seat_count" })
```

RSpec's `eq` performs value equality, so hashes and arrays are compared by contents.

### Hash Key Style

Object keys that are symbol-safe use the shorthand `key: value` syntax. Other keys (keywords, capitalized names, names with spaces) fall back to hash-rocket syntax with string keys:

```ruby
{ tier: "pro", "Full Name" => "Ada", "class" => "keyword" }
```

---

## Data Type Mapping

| JSON Type | Ruby Literal |
|-----------|--------------|
| `null` | `nil` |
| `true`/`false` | `true`/`false` |
| Number | Literal integer or float |
| String | `"escaped string"` |
| Array | `[item1, item2, ...]` |
| Object | `{ key: value, ... }` (empty: `{}`) |

---

## Keyword & Identifier Rules

The `when call` value must match `[a-z_][0-9A-Za-z_]*[!?=]?` (lowercase or underscore start; a trailing `!`, `?`, or `=` is allowed) and must not be a Ruby keyword. Otherwise the emitter raises an error:

```text
case "..." has invalid Ruby call name 'class'
```

Note that camelCase names like `quoteSubscription` are accepted; names starting with an uppercase letter are not.

---

## Running Tests

### Install RSpec

```bash
gem install rspec
```

### All Specs

```bash
rspec
```

### Single File

```bash
rspec spec/billing_policy_spec.rb
```

### Documentation Format

```bash
rspec --format documentation
```

---

## Source Map Comments

When source path is provided, each `it` block is preceded by a source location comment:

```ruby
# Source: tests/fixtures/valid_billing_policy.tdd:25
it "flags enterprise usage before charging" do ... end
```

---

## Limitations

1. **Top-Level Method Calls**: Calls have no receiver (`quoteSubscription(...)`, not `BillingPolicy.quoteSubscription(...)`). The required file must define the method at the top level, or you must adapt the spec.

2. **Keyword-Argument Expansion**: Symbol-safe object inputs are always expanded into keyword arguments, so the implementation must accept keyword args (or a trailing options hash), not a single positional hash.

3. **Symbol-Keyed Expectations**: Expected hashes use symbol keys (`tier: "pro"`), so the implementation must return symbol-keyed hashes for the `eq` comparison to pass.

4. **Uppercase Call Names Rejected**: Method names starting with an uppercase letter are invalid, even though Ruby technically allows them.

---

## See Also

- [RSpec Documentation](https://rspec.info/documentation/)
- [rspec-expectations](https://rspec.info/features/3-13/rspec-expectations/)
- [Better Specs](https://www.betterspecs.org/)
