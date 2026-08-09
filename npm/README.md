# `@rosavera/tdd-dsl`

TypeScript-friendly CLI wrapper for [tdd-dsl](https://github.com/Rosavera-I/tdd-dsl) — a DSL for behavior that's implemented in more than one place (backend + frontend, MCP server + clients), emitting each side's tests from one contract. This package installs a platform binary from GitHub Releases so you can emit Vitest (and other) tests without a local Python toolchain.

> **Status:** Package layout is ready, but **not published to npm yet**, and no GitHub Release binaries exist until the first `v*` tag. Until then, use this tree from the monorepo with `TDD_DSL_USE_PYTHON=1` / `npm run smoke`, or `pip install -e .` from the repo root.

The compiler remains Python; this package only resolves and runs the matching release binary. Full distribution notes: [docs/PACKAGING.md](../docs/PACKAGING.md).

## Install

```bash
# After the first publish (not available yet):
npm install -D @rosavera/tdd-dsl
```

## Usage

```bash
npx tdd-dsl validate contract.tdd
npx tdd-dsl emit --target typescript contract.tdd
```

Supported binary platforms: `linux-x64`, `darwin-x64`, `darwin-arm64`, `win32-x64`.

Emitted tests are ordinary Vitest files. You can commit them and regenerate when contracts change so CI only needs Vitest.

## Dev fallbacks

Before a matching release asset exists (or on unsupported platforms):

| Variable | Effect |
|----------|--------|
| `TDD_DSL_BIN` | Path to a local `tdd-dsl` binary (or script) |
| `TDD_DSL_USE_PYTHON=1` | Shell out to `python -m tdd_dsl` |
| `TDD_DSL_PYTHON` | Python executable when using the Python fallback (default `python`) |
| `TDD_DSL_SKIP_DOWNLOAD=1` | Skip postinstall download |

Example:

```bash
TDD_DSL_USE_PYTHON=1 npx tdd-dsl validate ../tests/fixtures/valid_minimal.tdd
```

From this repo checkout (sets `PYTHONPATH` to `src/`):

```bash
npm run smoke --prefix npm
```

## Versioning

Keep this package `version` in lockstep with the root `pyproject.toml`. Release flow:

1. Bump both versions.
2. Tag `vX.Y.Z` and push — CI builds and uploads platform binaries.
3. `npm publish --access public` from this `npm/` directory.

See [docs/PACKAGING.md](../docs/PACKAGING.md) for the full checklist.
