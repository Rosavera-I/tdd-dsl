# Releasing tdd-dsl

One compiler (Python), two install surfaces (PyPI `tdd-dsl`, npm `@rosavera/tdd-dsl`), one
binary channel (GitHub Releases) feeding the npm wrapper. Everything publishes without stored
tokens. This doc is the operator's handbook — an assistant or human picking this up cold should
need nothing else.

## State of the world (update this section every release)

_As of 2026-08-09 (evening):_

- **PyPI `tdd-dsl` 0.1.0 is LIVE** — published via trusted publishing (pending publisher →
  first publish straight from CI, account `rosavera`). Verified with a clean-venv
  `pip install tdd-dsl`.
- **GitHub Release `v0.1.0` is LIVE with all four working binaries** — the tag was
  force-moved twice on release day: first for the retired `macos-13` runner
  (→ `macos-15-intel`), then for a PyInstaller entry-point bug that broke every binary
  (relative import in `__main__.py`; fixed via `scripts/pyinstaller_entry.py`). Final
  binaries verified by running the npm postinstall download + `validate` + `emit` locally.
- **npm `@rosavera/tdd-dsl` 0.1.0 is LIVE** (published 2026-08-10 by the `rosavera` npm
  account — the user scope, no org needed; 2FA enrolled during release). Verified from a
  scratch consumer: install → postinstall downloads the Release binary (byte-exact) →
  `npx tdd-dsl validate` / `emit` work. Future publishes: from `npm/`, with 2FA OTP, or
  configure an npm trusted publisher when a CI publish job is added.
- Repo: `Rosavera-I/tdd-dsl` (Rosie's org; all in-repo URLs point here — keep it that way).
- GitHub environment `pypi` exists, no secrets (correct — OIDC only).
- Sister project: `@jmoak/vibrissa` (JMoak/vibrissa) is live on npm and is the runner for
  this repo's `target vibrissa` emitter. Separate publish chain; no ordering dependency.
- Known gap: `release-binaries.yml` builds but never *executes* a binary — that's how the
  entry-point bug shipped. Add a post-build smoke step (`dist/binaries/tdd-dsl-* validate`
  on a fixture) before the next release.

## One-time setup (done once, then delete-or-check-off)

- [x] **PyPI pending publisher** — done 2026-08-09; now a regular trusted publisher on the
      live project: owner `Rosavera-I`, repository `tdd-dsl`, workflow `publish-pypi.yml`,
      environment `pypi`. (Pending publishers let the *first* publish go through CI — PyPI
      needs no manual bootstrap, unlike npm.)
- [x] **GitHub environment `pypi`** — repo Settings → Environments. Optional but recommended:
      add a required reviewer so every PyPI publish pauses for human approval in the Actions
      UI (the PyPI analog of npm staged publishing).
- [ ] **npm `@rosavera` scope** — create the org on npmjs.com (or use Rosie's account if the
      username matches). Needed only by release step 4.
- [ ] **npm trusted publisher** (after the first npm publish exists): package Settings →
      Trusted Publisher: GitHub Actions, owner `Rosavera-I`, repo `tdd-dsl`, workflow filename
      of whatever CI publish job gets added later. Until then, npm publishes stay manual.

## Release flow

1. **Bump versions in lockstep** — `pyproject.toml` `version` and `npm/package.json`
   `version` must be identical. The npm wrapper derives its binary-download URL from its own
   version (`v<version>` tag), so a mismatch means postinstall 404s.
2. **Commit and push to `master`** (the human handles all commits/tags/pushes in this shop).
3. **Tag and push the tag:**

   ```bash
   git tag vX.Y.Z
   git push origin vX.Y.Z
   ```

   One push triggers two workflows:
   - `release-binaries.yml` — PyInstaller binaries for linux-x64 / darwin-x64 / darwin-arm64 /
     win32-x64 → attached to a GitHub Release.
   - `publish-pypi.yml` — full test suite → sdist + wheel → PyPI via OIDC trusted publishing.
     If the `pypi` environment has required reviewers, approve the run in the Actions tab.
4. **npm publish — only after the GitHub Release has all four binaries** (postinstall
   downloads them):

   ```bash
   cd npm
   npm login            # account with @rosavera access; 2FA session
   npm publish --access public
   ```
5. **Verify:**

   ```bash
   pip install tdd-dsl && tdd-dsl --help        # fresh venv
   npm i -D @rosavera/tdd-dsl && npx tdd-dsl --help   # scratch dir; exercises binary download
   ```

## Invariants

- **No `PYPI_TOKEN` / `NPM_TOKEN` secrets exist anywhere in this repo.** The `pypi`
  environment is intentionally empty — trusted publishing authenticates via OIDC workflow
  identity. If a workflow or doc ever asks for a token secret, something is wrong.
- All GitHub Actions are **SHA-pinned** with a `# vX.Y.Z` comment. When bumping, pin to a
  verified SHA from the GitHub API, staying within the same major unless intentionally
  upgrading.
- Workflows carry **least-privilege permissions**: top-level `contents: read`, with
  `contents: write` (release upload) and `id-token: write` (PyPI OIDC) granted only to the
  specific jobs that need them.
- Version lockstep (pyproject ↔ npm/package.json ↔ git tag) is release step 1, always.

## Troubleshooting

- **PyPI job fails with `invalid-publisher`** — the pending/trusted publisher fields don't
  match the workflow's identity. Check owner (`Rosavera-I`), repo, filename
  (`publish-pypi.yml`), and environment (`pypi`) character-for-character.
- **npm postinstall 404s** — the GitHub Release for that exact `v<version>` tag is missing an
  asset, or versions drifted out of lockstep. `TDD_DSL_USE_PYTHON=1` is the consumer
  workaround while you fix the release.
- **Registry shows 404 right after publish** — replication lag; public API can trail the
  owner's web view by a minute or two. Poll before diagnosing (learned on vibrissa's first
  publish).
- **Fresh-package npm OIDC quirks** — when a CI npm publish is added later, note
  npm/cli#8976 (spurious E404 on OIDC publish, mostly scoped packages): re-run the job.

## Related

- [`docs/PACKAGING.md`](docs/PACKAGING.md) — package layout, platforms, consumer fallbacks
- Vibrissa's `RELEASING.md` (JMoak/vibrissa) — the npm-side playbook this repo's npm steps
  mirror (changesets + npm trusted publishing + staged publishing), useful when CI npm
  publishing gets added here
