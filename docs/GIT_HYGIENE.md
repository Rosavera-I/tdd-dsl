# Git Hygiene

## Artifact Policy

Generated build outputs and dependency installs must stay out of Git.

Ignored paths:

- `dist/` (Python builds and PyInstaller output, including `dist/binaries/`)
- `build/` (PyInstaller workdir)
- `*.egg-info/`
- `node_modules/`
- `npm/node_modules/`
- `npm/vendor/` (downloaded GitHub Release binaries from `@rosavera/tdd-dsl` postinstall)
- Python cache files and pytest cache directories

Tracked packaging sources (do commit these):

- `npm/package.json`, `npm/bin/`, `npm/lib/`, `npm/scripts/`, `npm/README.md`
- `tdd-dsl.spec`, `scripts/build_binary.py`
- `.github/workflows/release-binaries.yml`

## Cleanup Verification

Checked on 2026-06-24:

- `git ls-files | rg '(^|/)(node_modules|dist)(/|$)'` returned no tracked paths.
- `find . -type d \( -name node_modules -o -name dist \) -prune -print` found no local artifact directories.
- `git log --oneline --all --name-only -- '**/node_modules/**' '**/dist/**'` returned no matching history entries in this clone.

Because no tracked `node_modules/` or `dist/` paths were present in the current index or visible history, no index removal or history rewrite was performed.

If artifact paths appear later, remove them from the index without deleting local files:

```bash
git rm -r --cached node_modules dist build npm/vendor
```

See [PACKAGING.md](PACKAGING.md) for how vendor binaries and release assets are produced.
