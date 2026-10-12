# Vibrissa Emitter (MCP case JSON)

Generates **Vibrissa** integration-test case JSON from TDD DSL contracts.

Vibrissa runs MCP protocol tests: spawn a server, call a tool, assert `expect`.
This emitter is **emit-only** — execute cases with `vib run`, not `tdd-dsl run`.

---

## Framework Overview

| Attribute | Value |
|-----------|-------|
| **Runner** | [Vibrissa](https://github.com/JMoak/vibrissa) (`vib` / `vib-test`) |
| **Output** | JSON array (stdout) or one `.json` file per case (`--out-dir`) |
| **Assertion Style** | Vibrissa matchers (`expect`, optional `$partial` / `$regex` / …) |

---

## Target Declaration

```text
target vibrissa "server-label"
```

The quoted module is a **docs / server label only** (not written into case JSON).
Example: `target vibrissa "chrono-mcp"`.

Use **vibrissa-only** contracts for MCP tool names (including spaces, e.g. `"GET TIME"`).
Do not dual-target the same file with TypeScript when `when call` is not a valid export identifier.

---

## Field Mapping

| `.tdd` | Vibrissa case |
|--------|----------------|
| case name | `name` |
| `when call "..."` | `tool` |
| `given input: {...}` | `args` (must be a JSON **object**) |
| `then equals: ...` | `expect` (pass-through; author the real MCP result shape) |

---

## Minimal Example

**Input (.tdd):**

```text
suite "Echo MCP contract"
target vibrissa "echo-server"

case "echo basic":
  given input:
    {"text": "hello"}
  when call "echo"
  then equals:
    {
      "content": [{"type": "text", "text": "hello"}]
    }
```

**Stdout (`tdd-dsl emit --target vibrissa file.tdd`):**

```json
[
  {
    "name": "echo basic",
    "tool": "echo",
    "args": {
      "text": "hello"
    },
    "expect": {
      "content": [
        {
          "type": "text",
          "text": "hello"
        }
      ]
    }
  }
]
```

**Files (`--out-dir`):**

```bash
tdd-dsl emit --target vibrissa --out-dir tests/integration/cases contract.tdd
# prints one relative path per written file, e.g. tests/integration/cases/echo-basic.json
```

`--out-dir` is valid **only** with `--target vibrissa`.

---

## Expect authoring

`then equals` is matched against the **full MCP `tools/call` result** (not a bare business value).
Prefer recording once with Vibrissa (`vib record`) and pasting the result into `then equals`.
Use `"$partial": true` when the SDK may add extra top-level fields.

---

## Layers (ecosystem)

| Layer | Authoring | Runner | CI |
|-------|-----------|--------|-----|
| Library / handler units | Vitest / pytest / `.tdd` → language emitters | unit runner | language toolchain |
| MCP protocol | `.tdd` → `vibrissa` | `vib run` | Node + Vibrissa + built server |

Do **not** install Python / tdd-dsl in an MCP server CI gate. Commit generated case JSON and regenerate locally when contracts change (`pip install tdd-dsl`, `npm install -D @rosavera/tdd-dsl`, or a source checkout). See [PACKAGING.md](../PACKAGING.md).

---

## Protocol errors

Vibrissa-only contracts support a mutually exclusive `then error:` outcome:

```text
case "rejects an unknown vendor":
  given input:
    {"vendors": ["not_configured"]}
  when call "offer_search"
  then error:
    {"code": "InvalidParams", "message": "Vendor not configured"}
```

This emits `expectError` instead of `expect`. Supply `code`, `message`, or both as nonempty strings. Codes can be Vibrissa names (such as `InvalidParams`) or numeric codes written as strings. Messages match exactly; preserve meaningful diagnostics rather than weakening expectations just to avoid changes.

Empty objects, unknown keys, matcher objects, duplicate outcomes and simultaneous `then equals`/`then error` are rejected. Contracts using `then error` must declare only Vibrissa targets; this feature does not introduce exception assertions into the other language emitters. Multi-step response bindings remain outside this slice.

## JSON payload integrity

DSL JSON blocks reject duplicate object keys (including equivalent escaped keys) and non-finite numbers. `NaN`, `Infinity`, `-Infinity`, and floating-point overflow such as `1e999` fail validation before emission. Repeated keys must be corrected in the source rather than silently keeping the last value. Finite numbers and strings containing these words are unaffected. These parsing rules apply to all DSL JSON blocks, including mock requests and responses.

Nonzero floating-point literals that underflow to zero (for example, `1e-999`) are rejected rather than silently changing an input or expectation. Actual zero literals with large exponents and finite subnormal values remain valid. Normal finite floating-point rounding is unchanged.
