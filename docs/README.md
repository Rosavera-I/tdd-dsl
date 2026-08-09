# TDD DSL Documentation

Welcome to the **tdd-dsl** documentation — a test-driven development DSL for behavior that lives in more than one place: one contract, idiomatic tests emitted for each implementation.

## What is TDD DSL?

TDD DSL is built for a specific shape of problem: **the same behavior implemented more than once, in more than one language** — a policy duplicated across a backend and frontend, or an MCP server's protocol surface consumed by many clients. The contract is the single source of truth; emitted tests keep every copy honest. (If your logic lives in one language in one place, write the test directly — you don't need a DSL in between.)

It is a line-oriented, human-readable language for describing test contracts once and emitting executable tests for:

- **Python** (pytest)
- **TypeScript** (Vitest)
- **Java** (JUnit 5)
- **Kotlin** (JUnit 5)
- **C#** (xUnit)
- **Rust** (std test)
- **Go** (testing package)
- **Swift** (XCTest)
- **Lua** (busted)
- **Ruby** (RSpec)
- **Odin** (core:testing)
- **Zig** (std.testing)
- **Vibrissa** (MCP case JSON for `vib run`)

The same grammar also declares **HTTP mock servers** (`mock server` blocks) that lower to
canonical WireIR JSON via `tdd-dsl wire emit` — see [SPEC.md](SPEC.md#mock-servers-wire).

The DSL is designed to be:
- **LLM-friendly**: Explicit sections, stable syntax, deterministic output
- **Human-readable**: Clear structure with keywords like `suite`, `case`, `given`, `when`, `then`
- **Polyglot**: One contract, multiple language targets
- **Precise**: Validation diagnostics with line and column information

---

## Quick Start

### Installation

> **Release status:** PyPI / npm / GitHub Release binaries are **scaffolded but not published yet**. Use a source checkout until the first release.

```bash
# From a source checkout (works today)
git clone https://github.com/Rosavera-I/tdd-dsl.git
cd tdd-dsl
PYTHONPATH=src python -m tdd_dsl --help
# or: pip install -e .

# After the first publish (not available yet):
#   pip install tdd-dsl
#   npm install -D @rosavera/tdd-dsl && npx tdd-dsl --help
```

See [PACKAGING.md](PACKAGING.md) for release binaries, version lockstep, and contributor fallbacks.
### Write Your First Contract

Create a file named `calculator.tdd`:

```text
suite "Calculator"
target python "calculator"
target typescript "calculator"
target java "Calculator"
target go "calculator"
target rust "calculator"
target odin "calculator"
target csharp "Calculator"
target lua "calculator"
target ruby "calculator"

case "adds two numbers":
  given input:
    {"a": 2, "b": 3}
  when call "add"
  then equals:
    5
```

### Validate the Contract

```bash
tdd-dsl validate calculator.tdd
# or from source: PYTHONPATH=src python -m tdd_dsl validate calculator.tdd
```

### Emit Tests

```bash
# Python
tdd-dsl emit --target python calculator.tdd > test_calculator.py

# TypeScript (also: npx tdd-dsl after npm install -D @rosavera/tdd-dsl)
tdd-dsl emit --target typescript calculator.tdd > calculator.test.ts
# Java
tdd-dsl emit --target java calculator.tdd > CalculatorTest.java

# Rust
tdd-dsl emit --target rust calculator.tdd > calculator_test.rs

# Go
tdd-dsl emit --target go calculator.tdd > calculator_test.go

# Odin
tdd-dsl emit --target odin calculator.tdd > calculator_test.odin

# C#
tdd-dsl emit --target csharp calculator.tdd > CalculatorTests.cs

# Lua
tdd-dsl emit --target lua calculator.tdd > calculator_spec.lua

# Ruby
tdd-dsl emit --target ruby calculator.tdd > calculator_spec.rb
```

### Run the Tests

```bash
# Python
tdd-dsl run --target python calculator.tdd

# TypeScript (requires Vitest in working directory)
tdd-dsl run --target typescript --cwd ./my-project calculator.tdd
```

---

## Documentation Structure

| Document | Description |
|----------|-------------|
| [`SPEC.md`](SPEC.md) | Complete DSL specification, grammar, and semantics |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | System architecture and design decisions |
| [`PACKAGING.md`](PACKAGING.md) | PyPI + npm distribution, binaries, release checklist |
| [`GIT_HYGIENE.md`](GIT_HYGIENE.md) | Ignored build artifacts and vendor paths |
| [`emitters/python.md`](emitters/python.md) | Python/pytest bindings and examples |
| [`emitters/typescript.md`](emitters/typescript.md) | TypeScript/Vitest bindings and examples |
| [`emitters/java.md`](emitters/java.md) | Java/JUnit 5 bindings and examples |
| [`emitters/kotlin.md`](emitters/kotlin.md) | Kotlin/JUnit 5 bindings and examples |
| [`emitters/rust.md`](emitters/rust.md) | Rust/std test bindings and examples |
| [`emitters/go.md`](emitters/go.md) | Go/testing bindings and examples |
| [`emitters/swift.md`](emitters/swift.md) | Swift/XCTest bindings and examples |
| [`emitters/lua.md`](emitters/lua.md) | Lua/busted bindings and examples |
| [`emitters/ruby.md`](emitters/ruby.md) | Ruby/RSpec bindings and examples |
| [`emitters/odin.md`](emitters/odin.md) | Odin/core:testing bindings and examples |
| [`emitters/csharp.md`](emitters/csharp.md) | C#/xUnit bindings and examples |
| [`emitters/zig.md`](emitters/zig.md) | Zig/std.testing bindings and examples |
| [`emitters/vibrissa.md`](emitters/vibrissa.md) | Vibrissa / MCP case JSON |

---

## DSL Syntax Overview

### Suite Declaration

Every contract starts with a suite name:

```text
suite "Billing policy contract"
```

### Target Declarations

Declare one or more language targets before any cases:

```text
target python "billing_policy"
target typescript "billing-policy"
target java "com.example.BillingPolicy"
target rust "billing"
target go "github.com/user/billing"
target odin "billing"
target csharp "Billing"
```

### Case Blocks

Each test case has a name and three required steps:

```text
case "flags enterprise usage":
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
      "requiresReview": true
    }
```

---

## Emitter Comparison

| Feature | Python | TypeScript | Java | C# | Rust | Go | Odin |
|---------|--------|------------|------|-----|------|-----|------|
| **Framework** | pytest | Vitest | JUnit 5 | xUnit | std test | testing | core:testing |
| **Test Discovery** | `pytest` | `vitest run` | `mvn test` | `dotnet test` | `cargo test` | `go test` | `odin test` |
| **Assertion Style** | `assert` | `expect().toEqual` | `assertEquals` | `Assert.Equal` | `assert_eq!` | `reflect.DeepEqual` | `expect_value` |
| **Nested Objects** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Source Mapping** | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Null Handling** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

---

## CLI Reference

Obtain `tdd-dsl` from PyPI (`pip install tdd-dsl`) or npm (`npm install -D @rosavera/tdd-dsl` → `npx tdd-dsl`). See [PACKAGING.md](PACKAGING.md).

### `validate`

Check a `.tdd` file for syntax and semantic errors:

```bash
tdd-dsl validate FILE
tdd-dsl validate --format json FILE  # LSP-compatible output
```

### `emit`

Generate test code for a specific target:

```bash
tdd-dsl emit --target python|typescript|java|kotlin|csharp|go|rust|odin|swift|lua|ruby|zig|vibrissa FILE
```

### `run`

Generate and execute tests (Python, TypeScript, Go, and Rust):

```bash
tdd-dsl run --target python FILE
tdd-dsl run --target typescript --cwd DIR FILE
tdd-dsl run --target go --cwd GO_PACKAGE_DIR FILE
tdd-dsl run --target rust --cwd CARGO_CRATE_DIR FILE
```

### `wire emit`

Lower `mock server` blocks to WireIR JSON:

```bash
tdd-dsl wire emit FILE                 # print WireIR JSON per server alias
tdd-dsl wire emit --out-dir wire/ FILE # write one <alias>.wire.json per server
```

### `discover`

Find and validate multiple `.tdd` files:

```bash
tdd-dsl discover "tests/**/*.tdd"
tdd-dsl discover "contracts/*.tdd" --format json
```

---

## Advanced Example

Here's a richer contract with multiple cases and complex JSON:

```text
suite "User authentication"
target python "auth_service"
target typescript "auth-service"
target java "com.example.AuthService"
target rust "auth"
target go "example.com/auth"
target odin "auth"
target csharp "AuthService"

case "valid credentials grant access":
  given input:
    {
      "username": "alice",
      "password": "correct-horse-battery-staple",
      "mfaToken": null
    }
  when call "authenticate"
  then equals:
    {
      "success": true,
      "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",
      "permissions": ["read", "write"],
      "expiresAt": null
    }

case "invalid password rejects login":
  given input:
    {"username": "alice", "password": "wrong", "mfaToken": null}
  when call "authenticate"
  then equals:
    {"success": false, "error": "invalid_credentials", "token": null}

case "mfa required for admin accounts":
  given input:
    {"username": "admin", "password": "admin123", "mfaToken": "123456"}
  when call "authenticate"
  then equals:
    {"success": true, "token": "admin-jwt-token", "requiresMfa": false}
```

---

## Contributing

See the main [README.md](../README.md) for development setup, [ARCHITECTURE.md](ARCHITECTURE.md) for system design, and [PACKAGING.md](PACKAGING.md) for PyPI/npm release flow.

---

## License

See the project's main license file.
