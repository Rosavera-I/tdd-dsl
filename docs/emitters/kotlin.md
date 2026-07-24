# Kotlin Emitter (JUnit 5)

Generates idiomatic **Kotlin** test classes using JUnit 5 with `kotlin.test` assertions.

---

## Framework Overview

| Attribute | Value |
|-----------|-------|
| **Framework** | [JUnit 5](https://junit.org/junit5/) (Jupiter) |
| **Assertion Library** | `kotlin.test` (`assertEquals`) |
| **Build Tools** | Gradle or Maven |
| **Test Discovery** | `gradle test`, `mvn test`, or IDE runner |
| **Assertion Style** | `assertEquals(expected, actual)` |

---

## Target Declaration

```text
target kotlin "ClassName"
target kotlin "com.example.ClassName"
```

The module is interpreted as:
- Simple name: `Calculator` → class name `CalculatorTest`, no package declaration
- Full class path: `com.example.BillingPolicy` → `package com.example` declaration, class name derived from the last segment

Method calls always use the simple class name (last segment): `BillingPolicy.quoteSubscription(...)`.

---

## Generated Test Structure

### Minimal Example

**Input (.tdd):**
```text
suite "Calculator"
target kotlin "Calculator"

case "adds two numbers":
  given input:
    {"a": 2, "b": 3}
  when call "add"
  then equals:
    5
```

**Output (.kt):**
```kotlin
import org.junit.jupiter.api.Test
import kotlin.test.assertEquals

class CalculatorTest {

    // Source: tests/fixtures/valid_minimal.tdd:12
    @Test
    fun `adds two numbers`() {
        // Input: {'a': 2, 'b': 3}
        val input = mapOf("a" to 2, "b" to 3)
        val result = Calculator.add(input)
        assertEquals(5, result)
    }

}
```

### Complex Example with Package

**Input (.tdd):**
```text
suite "Billing policy contract"
target kotlin "com.example.BillingPolicy"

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

**Output (.kt):**
```kotlin
package com.example

import org.junit.jupiter.api.Test
import kotlin.test.assertEquals

class BillingpolicyTest {

    // Source: tests/fixtures/valid_billing_policy.tdd:22
    @Test
    fun `flags enterprise usage before charging`() {
        // Input: {'account': {'plan': 'team', 'yearsActive': 1}, 'usage': ...
        val input = mapOf("account" to mapOf("plan" to "team", "yearsActive" to 1), "usage" to mapOf("projects" to 91, "seats" to 42))
        val result = BillingPolicy.quoteSubscription(input)
        // Expected: {'tier': 'enterprise', 'monthlyUsd': None, 'requiresRevie...
        assertEquals("enterprise", result.tier)
        assertEquals(null, result.monthlyUsd)
        assertEquals(true, result.requiresReview)
        assertEquals("seat_count", result.reason)
    }

}
```

---

## Naming Conventions

### Test Method Names

Case names are preserved verbatim inside backticks (Kotlin allows spaces and most characters in backtick-quoted method names):

| Case Name | Method Name |
|-----------|-------------|
| `adds two numbers` | `` `adds two numbers` `` |
| `flags enterprise usage before charging` | `` `flags enterprise usage before charging` `` |

Sanitization rules applied to the name:
- Backticks are replaced with single quotes (so the wrapper isn't broken)
- Newlines are replaced with spaces
- Runs of whitespace collapse to a single space
- An empty name falls back to `test`

### Test Class Names

The class name is the PascalCase form of the last module segment plus `Test`. Note that PascalCase conversion splits on `_`/`-` and capitalizes each part, which lowercases interior capitals:

| Target Declaration | Class Name |
|--------------------|------------|
| `target kotlin "Calculator"` | `CalculatorTest` |
| `target kotlin "billing_policy"` | `BillingPolicyTest` |
| `target kotlin "com.example.BillingPolicy"` | `BillingpolicyTest` |

---

## Input Handling

### Object Input (Map)

Dict inputs become a `mapOf()` literal on a single line, preceded by a comment showing the original value (truncated at 60 characters):

```kotlin
// Input: {'a': 2, 'b': 3}
val input = mapOf("a" to 2, "b" to 3)
val result = Calculator.add(input)
```

### List Input

```kotlin
// Input: [1, 2, 3]
val input = listOf(1, 2, 3)
val result = Calculator.process(input)
```

### Scalar Input

Scalars are passed inline without an `input` variable:

```kotlin
val result = Calculator.getValue(42)
```

### Positional Args

When the case uses `given args` instead of `given input`, each element is passed as a separate literal argument:

```kotlin
val result = Calculator.add(2, 3)
```

---

## Assertions & Matchers

### Object Expected Value

Dict expected values generate one `assertEquals` per top-level field, preceded by a truncated `// Expected:` comment. Field access uses property syntax when the key is a valid Kotlin identifier, and indexing otherwise:

```kotlin
// Expected: {'tier': 'pro', 'monthlyUsd': 49, 'requiresReview': False}
assertEquals("pro", result.tier)
assertEquals(49, result.monthlyUsd)
assertEquals(false, result.requiresReview)
```

Keys that are Kotlin keywords or contain non-identifier characters fall back to `result["key"]`. Nested dict values are compared as `mapOf()` literals against the top-level field.

### List Expected Value

```kotlin
assertEquals(listOf(1, 2, 3), result)
```

### Scalar Expected Value

```kotlin
assertEquals(5, result)
```

---

## Data Type Mapping

| JSON Type | Kotlin Literal |
|-----------|----------------|
| `null` | `null` |
| `true`/`false` | `true`/`false` |
| Number | Literal integer or float |
| String | `"escaped string"` (`\\`, `\"`, `\n`, `\r`, `\t` escaped) |
| Array | `listOf(...)` (empty: `listOf()`) |
| Object | `mapOf("k" to v, ...)` (empty: `mapOf()`) |

---

## Keyword & Identifier Rules

The `when call` value must be a valid Kotlin identifier (`[A-Za-z_][A-Za-z0-9_]*`) and must not be a Kotlin keyword (`fun`, `val`, `when`, etc.). Otherwise the emitter raises an error:

```text
case "..." has invalid Kotlin call name 'when'
```

---

## Running Tests

### With Gradle

```bash
gradle test
```

### With Maven

```bash
mvn test
```

### Single Test Class

```bash
gradle test --tests CalculatorTest
```

---

## Gradle Configuration

### build.gradle.kts

```kotlin
dependencies {
    testImplementation(kotlin("test"))
    testImplementation("org.junit.jupiter:junit-jupiter:5.10.0")
}

tasks.test {
    useJUnitPlatform()
}
```

---

## Source Map Comments

When source path is provided, each test method is preceded by a source location comment:

```kotlin
// Source: tests/fixtures/valid_billing_policy.tdd:22
@Test
fun `flags enterprise usage before charging`() { ... }
```

---

## Limitations

1. **Property Accessor Assumption**: For dict expected values, the emitter assumes the result object exposes properties matching the field names (e.g., `result.tier` for `"tier"`).

2. **Static-Style Calls**: The emitter generates `ClassName.method(...)` calls. The target must be an `object`, a companion-object member, or otherwise callable on the class name.

3. **Class Name Flattening**: PascalCase conversion lowercases interior capitals in the module name (`BillingPolicy` → `BillingpolicyTest`). The class under test keeps its original spelling in call sites.

4. **Single-Line Map Literals**: Nested inputs are emitted as one `mapOf(...)` line, which can get long for large inputs.

---

## See Also

- [JUnit 5 User Guide](https://junit.org/junit5/docs/current/user-guide/)
- [kotlin.test API](https://kotlinlang.org/api/latest/kotlin.test/)
- [Testing in Kotlin with Gradle](https://kotlinlang.org/docs/gradle-configure-project.html#test-frameworks)
