# Two-Point Tickets

## Ticket 1: Parser, AST, CLI Validation

Acceptance:

- Parse the MVP grammar into stable AST dataclasses.
- Return diagnostics instead of tracebacks for invalid DSL.
- Provide `python -m tdd_dsl validate FILE`.
- Include valid and invalid fixtures.
- Include meta-tests proving negative fixtures and diagnostic assertions exist.

## Ticket 2: Python Pytest Emitter

Acceptance:

- Emit deterministic pytest code from a valid AST.
- Support object input as keyword args and scalar/list input as one positional arg.
- Provide `python -m tdd_dsl emit --target python FILE`.
- Include tests for generated imports, function calls, and assertions.

## Ticket 3: TypeScript Vitest Emitter

Status: done

Acceptance:

- Emit deterministic Vitest code.
- Support object input as destructured argument object or keyword-like object calls.
- Include tests for generated imports and `expect(...).toEqual(...)`.

## Ticket 4: Semantic Validator Expansion

Status: done

Acceptance:

- Detect duplicate case names.
- Detect unsupported target names.
- Detect unsupported JSON input shape per backend.
- Return all diagnostics in one pass where practical.

## Ticket 5: Golden Fixture Harness

Status: done

Acceptance:

- Add golden output files per backend.
- Add an update workflow that is explicit and opt-in.
- Ensure generated files are stable across repeated runs.

## Ticket 6: Mutation Smoke Tests

Status: done

Acceptance:

- Add simple mutation fixtures that remove `then`, corrupt JSON, and rename `when`.
- Verify each mutation fails for the intended reason.
- Document what this does and does not prove.

## Ticket 7: Project Metadata and Local Workflow

Status: done

Acceptance:

- Add Python project metadata for future packaging.
- Expose the intended `tdd-dsl` console script in metadata.
- Document the no-install local workflow that works with standard-library Python.
- Include a test that checks packaging metadata and script registration.

## Ticket 8: Artisanal Test Suite Polish

Status: done

Acceptance:

- Add a richer showcase fixture that reads like a real product contract.
- Keep golden outputs documentary enough to sell the DSL shape to humans and LLMs.
- Ensure golden fixtures prove one contract can emit to both supported ecosystems.

## Ticket 9: Duplicate Step Diagnostics

Status: done

Acceptance:

- Detect repeated `given input`, `when call`, and `then equals` steps per case.
- Report targeted diagnostics with the first declaration line.
- Include a negative fixture and meta-test coverage for duplicate-step assertions.

## Ticket 11: Multi-File Suite Discovery

Status: done

Acceptance:

- Add `tdd-dsl discover PATTERN` command that finds all `.tdd` files matching a glob pattern.
- Validate each discovered file and emit aggregated report.
- Support directory recursion (e.g., `discover "tests/**/*.tdd"`).
- Return non-zero exit code if any file fails validation.
- Include tests for discovery with nested directories and mixed valid/invalid files.

## Ticket 12: Java JUnit 5 Emitter

Status: done

Acceptance:

- Emit JUnit 5 tests from valid AST with proper imports and annotations.
- Generate @Test and @DisplayName annotations for readable test names.
- Convert test names to idiomatic camelCase method names.
- Support Map.of() for object inputs, List.of() for array inputs.
- Generate multiple assertEquals calls for object expected values.
- Add --target java support to CLI emit command.
- Include comprehensive test coverage and golden fixtures.

## Ticket 13: npm Binary Packaging (`@rosavera/tdd-dsl`)

Status: done

Acceptance:

- Add `npm/` package `@rosavera/tdd-dsl` with `tdd-dsl` bin wrapper and postinstall binary download.
- Build platform binaries with PyInstaller (`tdd-dsl.spec`, `scripts/build_binary.py`).
- Add GitHub Actions release workflow for `v*` tags uploading linux/mac/win assets.
- Keep npm `version` in lockstep with `pyproject.toml`; document release checklist in `docs/PACKAGING.md`.
- Extend packaging tests and provide a Python-fallback smoke path for pre-release use.

## Ticket 14: Wire Package Repair and Coverage

Status: done

Acceptance:

- Fix `InProcessProvider` to use the real `MockServerHarness` API (stubs tuple, `.url`, `verify()`).
- Implement `verify()` returning per-stub mismatches and unexpected-request entries.
- Validate unsupported WireIR features (fault/delay injection, non-exact matchers, query params, `ANY` method).
- Cover `wire/` (IR round-trip, manifest read/write, provider lifecycle over real HTTP) with tests.

## Ticket 15: Mock Server DSL Grammar (Wire Slice)

Status: done

Acceptance:

- Parse `mock server "name" as alias:` blocks with `stub` / `when request:` / `then return:` steps.
- Validate stub shape (HTTP method, path, headers, status) plus duplicate server/alias/stub names.
- Lower mock servers to WireIR with provenance and per-server `TDD_WIRE_<ALIAS>_URL` env vars.
- Add `tdd-dsl wire emit FILE [--out-dir DIR]` with golden fixture and stability tests.
- Function mocks, spies, and case-level `given mocks:` binding remain future work.

## Ticket 16: Test CI Workflow

Status: done

Acceptance:

- Add `.github/workflows/ci.yml` running the unittest suite on push/PR (Linux 3.11–3.13, Windows 3.13).
- Run the npm wrapper smoke (Python fallback) in CI.
- Make the README build badge point at a workflow that exists.

## Ticket 17: Go and Rust Runners

Status: done

Acceptance:

- `tdd-dsl run --target go` writes the generated test into the target package, runs `go test`, cleans up.
- `tdd-dsl run --target rust` writes a Cargo integration test, runs `cargo test --test …`, cleans up.
- Restrict `run --target` choices to targets the runner actually supports.
- Report a diagnostic (exit 2) when the toolchain is missing; skip toolchain tests when not installed.

## Ticket 18: Zig Emitter

Status: done

Acceptance:

- Emit Zig `std.testing` tests per docs/emitters/zig.md (string-literal test names, anonymous struct literals).
- Register `--target zig`, add golden fixtures (minimal + billing policy) and unit tests.
- Update docs/emitters/zig.md from "planned" to implemented with real emitted output.

## Ticket 19: Public API and Packaging Honesty

Status: done

Acceptance:

- Export `parse` / `validate` / `emit` from `tdd_dsl` matching the README Python API example, with tests.
- Add `[project.optional-dependencies].dev`, license, classifiers, and URLs to pyproject.
- Remove aspirational README badges (coverage/black/ruff) and document actual runner support per target.
