# Swift Emitter (XCTest)

Generates idiomatic **Swift** test classes using the XCTest framework.

---

## Framework Overview

| Attribute | Value |
|-----------|-------|
| **Framework** | [XCTest](https://developer.apple.com/documentation/xctest) |
| **Test Runner** | `swift test` (SPM) or Xcode |
| **Class Style** | `final class ... : XCTestCase` |
| **Assertion Style** | `XCTAssertEqual(actual, expected)` |

---

## Target Declaration

```text
target swift "ModuleName"
target swift "MyKit.MyClass"
```

The first dot-separated segment becomes the testable import:

```swift
@testable import BillingPolicy
```

Unlike most emitters, the test class name is derived from the **suite** name, not the module:
- `suite "Calculator"` → `CalculatorTests`
- `suite "Billing policy contract"` → `BillingPolicyContractTests`

---

## Generated Test Structure

### Minimal Example

**Input (.tdd):**
```text
suite "Calculator"
target swift "calculator"

case "adds two numbers":
  given input:
    {"a": 2, "b": 3}
  when call "add"
  then equals:
    5
```

**Output (.swift):**
```swift
import XCTest
@testable import calculator

final class CalculatorTests: XCTestCase {

    // Source: tests/fixtures/valid_minimal.tdd:12
    func testAddsTwoNumbers() throws {
        // Input: {'a': 2, 'b': 3}
        let input = Add(a: 2, b: 3)
        let result = add(input: input)
        XCTAssertEqual(result, 5)
    }

}
```

### Complex Example

**Input (.tdd):**
```text
suite "Billing policy contract"
target swift "BillingPolicy"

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

**Output (.swift):**
```swift
import XCTest
@testable import BillingPolicy

final class BillingPolicyContractTests: XCTestCase {

    // Source: tests/fixtures/valid_billing_policy.tdd:25
    func testFlagsEnterpriseUsageBeforeCharging() throws {
        // Input: {'account': {'plan': 'team', 'yearsActive': 1}, 'usage': ...
        let input = Quotesubscription(account: ["plan": "team", "yearsActive": 1], usage: ["projects": 91, "seats": 42])
        let result = quotesubscription(input: input)
        // Expected: {'tier': 'enterprise', 'monthlyUsd': None, 'requiresRevie...
        XCTAssertEqual(result.tier, "enterprise")
        XCTAssertEqual(result.monthlyusd, nil)
        XCTAssertEqual(result.requiresreview, true)
        XCTAssertEqual(result.reason, "seat_count")
    }

}
```

---

## Naming Conventions

### Test Method Names

Case names are converted to camelCase with a `test` prefix; special characters are stripped:

| Case Name | Method Name |
|-----------|-------------|
| `adds two numbers` | `testAddsTwoNumbers` |
| `flags enterprise usage before charging` | `testFlagsEnterpriseUsageBeforeCharging` |
| `123 starts numeric` | `testCase123StartsNumeric` |

Additional rules:
- A digit immediately after `test` is prefixed with `Case` (`testCase123...`)
- Names that sanitize to nothing become `testExample`
- Duplicate method names within a suite get a numeric suffix (`testAddsTwoNumbers_2`)

### Identifier Flattening

Call names and expected-value keys are passed through a camelCase normalizer whose first word is lowercased *in full*. As a result, names that are already camelCase are flattened to lowercase:

| DSL Name | Swift Identifier |
|----------|------------------|
| `add` | `add` |
| `quoteSubscription` | `quotesubscription` |
| `monthlyUsd` (key) | `monthlyusd` |
| `quote_subscription` | `quoteSubscription` |

Identifiers that collide with Swift keywords are escaped with backticks.

---

## Input Handling

### Object Input → Struct Literal

Dict inputs are emitted as a **struct literal** rather than a dictionary. The struct name is derived from the call name (with `make`/`create`/`build` stripped, first letter capitalized), and each key becomes an argument label. Nested objects become Swift dictionary literals:

```swift
// Input: {'account': {'plan': 'team', 'yearsActive': 1}, 'usage': ...
let input = Quotesubscription(account: ["plan": "team", "yearsActive": 1], usage: ["projects": 91, "seats": 42])
let result = quotesubscription(input: input)
```

The function is always called with an `input:` argument label.

### List Input

```swift
// Input: [1, 2, 3]
let input = [1, 2, 3]
let result = process(input: input)
```

### Scalar Input

Scalars are passed inline without a label:

```swift
let result = getValue(42)
```

### Positional Args

When the case uses `given args`, each element is passed as an unlabeled literal argument:

```swift
let result = add(2, 3)
```

---

## Assertions & Matchers

### Object Expected Value

Dict expected values generate one `XCTAssertEqual` per top-level field, using property access with the flattened key (see Identifier Flattening above), preceded by a truncated `// Expected:` comment:

```swift
// Expected: {'tier': 'pro', 'monthlyUsd': 49, 'requiresReview': False}
XCTAssertEqual(result.tier, "pro")
XCTAssertEqual(result.monthlyusd, 49)
XCTAssertEqual(result.requiresreview, false)
```

### List Expected Value

```swift
XCTAssertEqual(result, [1, 2, 3])
```

### Scalar Expected Value

```swift
XCTAssertEqual(result, 5)
```

---

## Data Type Mapping

| JSON Type | Swift Literal |
|-----------|---------------|
| `null` | `nil` |
| `true`/`false` | `true`/`false` |
| Number | Literal integer or float |
| String | `"escaped string"` (`\\`, `\"`, `\n`, `\r`, `\t` escaped) |
| Array | `[item1, item2, ...]` (empty: `[]`) |
| Object | `["key": value, ...]` (empty: `[:]`) — top-level inputs become struct literals |

---

## Keyword & Identifier Rules

The `when call` value must be a valid Swift identifier (`[A-Za-z_][A-Za-z0-9_]*`) and must not be a Swift keyword (`func`, `class`, `nil`, etc.). Otherwise the emitter raises an error:

```text
case "..." has invalid Swift call name 'func'
```

---

## Running Tests

### With Swift Package Manager

```bash
swift test
```

### Single Test

```bash
swift test --filter BillingPolicyContractTests/testFlagsEnterpriseUsageBeforeCharging
```

### With Xcode

```bash
xcodebuild test -scheme MyScheme
```

---

## Source Map Comments

When source path is provided, each test method is preceded by a source location comment:

```swift
// Source: tests/fixtures/valid_billing_policy.tdd:25
func testFlagsEnterpriseUsageBeforeCharging() throws { ... }
```

---

## Limitations

1. **Struct Assumption**: Object inputs assume a struct with a memberwise initializer named after the call (`Quotesubscription(account:usage:)`). You must define this type, or adapt the generated code.

2. **`input:` Label Assumption**: Object and list inputs are always passed to a free function with an `input:` argument label; scalar inputs are passed unlabeled.

3. **camelCase Flattening**: camelCase call names and result keys are lowercased entirely (`quoteSubscription` → `quotesubscription`, `monthlyUsd` → `monthlyusd`). Use snake_case names in the contract if you want camelCase Swift identifiers.

4. **Free Functions Only**: Calls are not qualified with a type name — the target must be a top-level function visible via `@testable import`.

---

## See Also

- [XCTest Documentation](https://developer.apple.com/documentation/xctest)
- [Swift Package Manager — Testing](https://www.swift.org/documentation/package-manager/)
- [XCTAssertEqual](https://developer.apple.com/documentation/xctest/xctassertequal)
