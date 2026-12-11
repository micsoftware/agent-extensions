# Release guide

## Scope and versions

- Release from `main` after its implementation PR and CI pass.
- Repository tags and GitHub releases use `vMAJOR.MINOR.PATCH`. Version `v0.8.0` is published; select the next version from the changes being released.
- Keep `package.json` and `pyproject.toml` at the same version as the repository tag. The plugin manifests have their own version history and are changed only when that plugin changes.
- Do not reuse or move a published tag. A correction after publication needs a new version.

## Required checks

1. `python scripts/build_plugins.py --check`
2. `python -m unittest discover -s tests -q`
3. `node --check installer/node/cli.js`
4. `python -m build --sdist --no-isolation` followed by `python -m build --wheel --no-isolation`
5. `npm pack --dry-run --json`
6. The `CI` workflow must pass on the implementation PR and merged `main` commit. Do not tag a failed or pending commit.

The generated plugin copies must match their root skills. Inspect the Python wheel and source archive and npm package contents before publishing. Test installation from the built wheel and npm archive in disposable directories. Record artifact hashes.

## Publication order

1. Merge the reviewed implementation PR into `main` after CI passes. Confirm the resulting `main` commit and clean working tree.
2. Create and push the annotated `vMAJOR.MINOR.PATCH` tag on that exact commit. Verify the remote tag target.
3. Create a GitHub release from the tag with release notes and verified distribution artifacts. Verify its URL and attached file hashes.
4. Publish `mic-agent-extensions` to PyPI and `@micsoftware/agent-extensions` to npm only after their trusted publishers are configured. A GitHub release alone does not publish either registry package. Verify each registry version and a fresh install afterward.

The first npm publication was completed interactively for `v0.8.0`. The manual `Publish npm package` workflow is prepared for later releases, but its trusted publisher has not been configured or live verified. Before the next npm release, a package owner must open the [npm package settings](https://www.npmjs.com/package/@micsoftware/agent-extensions), add a GitHub Actions trusted publisher with organization/user `micsoftware`, repository `agent-extensions`, workflow filename `publish-npm.yml` (filename only), environment `npm`, and allow **npm publish**. Configure it when a new release is ready: npm requires the first successful publish within two days of creating a trusted publisher. The GitHub `npm` environment must match the npm setting; add deployment protection rules there if desired. Do not put npm tokens or credentials in this repository.

After that registry setup, dispatch `Publish npm package` from `main` with `tag=vMAJOR.MINOR.PATCH`. It checks out the annotated tag, verifies that the tagged commit is on `main` and that npm and Python package versions match, runs tests and package checks, and publishes from GitHub's hosted runner through OIDC. Confirm the workflow succeeded, the npm registry serves the version, and a fresh `npx` install works. Do not dispatch the workflow for a version already published.

PyPI trusted publishing is configured for `mic-agent-extensions`: owner `micsoftware`, repository `agent-extensions`, workflow filename `publish-pypi.yml`, environment `pypi`. For a new tagged release, dispatch the manual `Publish Python package` workflow on `main` with `tag=vMAJOR.MINOR.PATCH`. It checks out that tag, verifies its version and annotated tag, rebuilds and tests from the tag, and publishes through PyPI's short-lived OIDC credential. Verify the PyPI version and a fresh install after success.

## Channels and limits

- GitHub release: source, notes, Python wheel/source archive, npm archive, and SHA-256 checksums.
- PyPI: Python CLI and `review-loop` entry points.
- npm: interactive skill installer CLI.
- Organization marketplace import and deployment are separate rollout steps, not release side effects.
- The live pilot verified Copilot review/fix and OpenCode/Ollama review with a Copilot fixer. Claude Code authentication and the Codex child command runtime remain blocked; do not claim those paths are live verified.
