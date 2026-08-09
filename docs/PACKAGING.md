# Packaging and Distribution

> **Status:** Ready to release, not released yet. The PyPI package, `@rosavera/tdd-dsl` npm wrapper, PyInstaller build, and `v*` binary workflow are in-repo. No PyPI publish, npm publish, or GitHub Release binaries have been cut. Use a source install or the npm Python fallback until then.

tdd-dsl has one compiler (Python) and two install surfaces for the same CLI.

| Surface | Package | Audience |
|---------|---------|----------|
| PyPI | `tdd-dsl` | Python projects, contributors |
| npm | `@rosavera/tdd-dsl` | TypeScript / Node projects |

Both expose the `tdd-dsl` command (`validate`, `emit`, `run`, `discover`, …). The npm package does **not** reimplement the compiler: it downloads a PyInstaller binary built from this repo.

## Layout

```text
pyproject.toml              # Python package + console script
npm/package.json            # @rosavera/tdd-dsl (version must match)
tdd-dsl.spec                # PyInstaller one-file spec
scripts/build_binary.py     # Rename build output to release asset names
.github/workflows/release-binaries.yml
```

## Supported binary platforms

Release assets (GitHub Releases on `Rosavera-I/tdd-dsl`):

| Asset | Host |
|-------|------|
| `tdd-dsl-linux-x64` | Linux x86_64 |
| `tdd-dsl-darwin-x64` | macOS Intel |
| `tdd-dsl-darwin-arm64` | macOS Apple Silicon |
| `tdd-dsl-win32-x64.exe` | Windows x64 |

The npm postinstall maps `process.platform` + `process.arch` to one of these assets and stores it under `npm/vendor/` (gitignored).

## Install

```bash
# Python
pip install tdd-dsl

# Node / TypeScript (no local Python required after a matching release exists)
npm install -D @rosavera/tdd-dsl
npx tdd-dsl emit --target typescript contract.tdd
```

Contributor / pre-release fallbacks for the npm wrapper:

| Variable | Effect |
|----------|--------|
| `TDD_DSL_BIN` | Path to a local binary |
| `TDD_DSL_USE_PYTHON=1` | Use `python -m tdd_dsl` |
| `TDD_DSL_PYTHON` | Python executable for that fallback |
| `TDD_DSL_SKIP_DOWNLOAD=1` | Skip postinstall download |

From a repo checkout:

```bash
npm run smoke --prefix npm
```

## One-time setup: PyPI trusted publishing

PyPI publishes happen from CI via OIDC — no API tokens exist anywhere. Unlike npm, PyPI
supports [pending publishers](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/),
so even the *first* publish can go through CI:

1. On [pypi.org → Publishing](https://pypi.org/manage/account/publishing/), add a **pending
   publisher** for project `tdd-dsl`: owner `Rosavera-I`, repository `tdd-dsl`, workflow
   `publish-pypi.yml`, environment `pypi`.
2. On GitHub (repo Settings → Environments), create an environment named `pypi`. Optionally add
   required reviewers to gate each publish behind a manual approval.
3. That's it — the first `v*` tag creates the PyPI project on publish.

## Release checklist

1. Bump **both** [`pyproject.toml`](../pyproject.toml) and [`npm/package.json`](../npm/package.json) to the same version.
2. Tag and push `vX.Y.Z` (example: `v0.1.0`).
3. CI takes over: [Release binaries](../.github/workflows/release-binaries.yml) uploads platform
   assets to the GitHub Release, and [Publish to PyPI](../.github/workflows/publish-pypi.yml)
   tests, builds sdist + wheel, and publishes via trusted publishing.
4. Publish npm from `npm/`: `npm publish --access public` (requires `@rosavera` org access; npm
   2FA session). Must come **after** step 3's binaries exist, or postinstall downloads 404.
   After the first npm publish, configure an npm trusted publisher for future CI publishes.

Invariant: no `PYPI_TOKEN` / `NPM_TOKEN` secrets exist in this repo — if a workflow ever asks
for one, something is wrong.

## Local binary build

```bash
pip install .
pip install pyinstaller
python scripts/build_binary.py
# → dist/binaries/tdd-dsl-<platform-key>[.exe]
```

Optional:

```bash
export TDD_DSL_BIN="$PWD/dist/binaries/tdd-dsl-win32-x64.exe"   # or your platform asset
node npm/bin/tdd-dsl.js validate tests/fixtures/valid_minimal.tdd
```

## Related docs

- [`RELEASING.md`](../RELEASING.md) — **operator's release handbook** (one-time setup state, exact flow, invariants, troubleshooting)
- [`npm/README.md`](../npm/README.md) — npm consumer docs
- [`GIT_HYGIENE.md`](GIT_HYGIENE.md) — ignored build/vendor paths
- Root [`README.md`](../README.md) — primary install section
