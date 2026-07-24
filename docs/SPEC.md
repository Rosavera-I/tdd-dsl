# DSL Spec

## Grammar Sketch

```text
document      = suite (target | mock-server | case)+
suite         = "suite" quoted
target        = "target" identifier quoted
case          = "case" quoted ":" step+
step          = given-input | given-args | when-call | then-equals
given-input   = indent "given input:" json-block
given-args    = indent "given args:" json-array-block
when-call     = indent "when call" quoted
then-equals   = indent "then equals:" json-block
mock-server   = "mock server" quoted "as" identifier ":" stub+
stub          = indent "stub" quoted ":" when-request then-return
when-request  = indent "when request:" json-block
then-return   = indent "then return:" json-block
json-block    = one-or-more indented lines parsed as JSON
json-array-block = json-block that must parse as a JSON array
quoted        = JSON string literal
identifier    = [A-Za-z_][A-Za-z0-9_-]*
```

A document requires at least one target and at least one case; mock servers are optional.

## Example

```text
suite "Billing policy contract"
target python "billing_policy"
target typescript "billing-policy"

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

Multi-arg positional calls use `given args`:

```text
case "matches equal objects":
  given args:
    [{"a": 1}, {"a": 1}]
  when call "matches"
  then equals:
    true
```

## Semantics

- A file must declare exactly one suite before any cases.
- A file must declare at least one target before any cases.
- A case must contain exactly one of `given input` or `given args`, plus exactly one `when call` and one `then equals`.
- `given input` and `given args` are mutually exclusive.
- `given args` must be a JSON array; each element becomes one positional call argument in order. An empty array means a zero-argument call.
- A JSON array under `given input` remains a single list argument (it is not expanded).
- JSON payloads must parse successfully.
- `given input` may be any JSON value, but emitters can restrict what they support.
- `then equals` may be any JSON value.
- Vibrissa targets require `given input` as a JSON object and reject `given args`.

## Mock Servers (Wire)

`mock server` blocks declare HTTP test doubles alongside the behavioral contract. Each block lowers to a
[WireIR](TEST_DOUBLES_ARCHITECTURE.md) JSON document via `tdd-dsl wire emit`:

```text
mock server "payment_gateway" as gateway:
  stub "successful payment":
    when request:
      {"method": "POST", "path": "/api/charge", "body": {"amount": 100, "currency": "USD"}}
    then return:
      {"status": 200, "body": {"id": "ch_123", "status": "succeeded"}}
```

- `when request` must be a JSON object with a valid HTTP `method` and a `path` starting with `/`; optional
  `headers` (object of strings) and `body` (exact-match JSON).
- `then return` must be a JSON object; optional `status` (HTTP status code, default 200), `headers`, and `body`.
- Stub names must be unique within a server; server names and aliases must be unique within a document.
- Each server gets a service URL environment variable `TDD_WIRE_<ALIAS>_URL` for tests to read.
- The lowered WireIR can be served by the in-process provider (`tdd_dsl.wire.InProcessProvider`) — no Docker
  required — or handed to any external provider that consumes WireIR JSON.

Case-level mock binding (`given mocks:`), function mocks, and spies from the
[test doubles architecture](TEST_DOUBLES_ARCHITECTURE.md) are not yet implemented.

## Source Compatibility

The parser should preserve line and column for every diagnostic. Future AST spans can extend this without changing emitted JSON field names.

## Validation Output

`validate` defaults to human-readable diagnostics:

```text
tests/fixtures/invalid_missing_then.tdd:4:1: case 'adds two numbers' requires then equals
```

`validate --json` is reserved for the parsed AST of valid documents.

`validate --format json` is reserved for editor and tool diagnostics. It emits a stable LSP-compatible payload:

```json
{
  "uri": "file:///workspace/tests/fixtures/invalid_missing_then.tdd",
  "diagnostics": [
    {
      "range": {
        "start": {"line": 3, "character": 0},
        "end": {"line": 3, "character": 1}
      },
      "severity": 1,
      "source": "tdd-dsl",
      "message": "case 'adds two numbers' requires then equals"
    }
  ]
}
```

Valid files return the same envelope with an empty `diagnostics` array. Parser diagnostics use one-based line and column values internally. The JSON diagnostics convert those locations to LSP's zero-based `line` and `character` fields.

## CLI Commands

```bash
tdd-dsl validate [--json] [--format text|json] FILE
tdd-dsl emit --target python|typescript|java|…|vibrissa [--out-dir DIR] FILE
tdd-dsl run --target python|typescript|go|rust [--cwd DIR] FILE
tdd-dsl discover PATTERN [--format text|json]
tdd-dsl wire emit [--out-dir DIR] FILE
```

Install the CLI from PyPI (`pip install tdd-dsl`) or npm (`npm install -D @rosavera/tdd-dsl`, then `npx tdd-dsl …`). The npm package ships a platform binary wrapper; see [PACKAGING.md](PACKAGING.md).

`--out-dir` is only valid with `--target vibrissa`; it writes one Vibrissa case JSON file per case.
`vibrissa` is emit-only — run cases with Vibrissa (`vib run`), not `tdd-dsl run`.

The Python runner writes a temporary generated test file, prepends `--cwd` to
`PYTHONPATH`, and maps generated assertion failures back to the nearest DSL case
line. The TypeScript runner shells out to `npx vitest run` and expects Vitest to
be available in the selected working directory.

The Go runner writes `<stem>_tdd_test.go` into `--cwd` (which must be a Go
package directory with a `go.mod`), runs `go test`, and removes the generated
file afterwards. The Rust runner writes `tests/tdd_dsl_<stem>.rs` into `--cwd`
(which must be a Cargo crate), runs `cargo test --test tdd_dsl_<stem>`, and
removes the generated file afterwards. Both return exit code 2 with a diagnostic
when the toolchain is not on PATH. All other targets are emit-only.

## Java Output

The Java emitter generates JUnit 5 tests with idiomatic naming:

```java
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.DisplayName;
import static org.junit.jupiter.api.Assertions.assertEquals;

import com.example.BillingPolicy;

public class BillingPolicyTest {

    @Test
    @DisplayName("flags enterprise usage before charging")
    public void testFlagsEnterpriseUsageBeforeCharging() {
        var input = java.util.Map.of(
            "account", java.util.Map.of("plan", "team", "yearsActive", 1),
            "usage", java.util.Map.of("projects", 91, "seats", 42)
        );
        var result = BillingPolicy.quoteSubscription(input);
        assertEquals("enterprise", result.getTier());
        assertEquals(null, result.getMonthlyUsd());
        assertEquals(true, result.getRequiresReview());
        assertEquals("seat_count", result.getReason());
    }
}
```
