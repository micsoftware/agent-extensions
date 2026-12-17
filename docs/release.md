# Release guide

## Scope and versions

- Release from `main` after its implementation PR and CI pass.
- Repository tags and GitHub releases use `vMAJOR.MINOR.PATCH`. Version `v0.10.0` is published; select the next version from the changes being released.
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

The first npm publication was completed interactively for `v0.8.0`. Version `v0.8.1` was published through the manual `Publish npm package` workflow and verified by a fresh registry install. Its GitHub Actions trusted publisher is configured for organization/user `micsoftware`, repository `agent-extensions`, workflow filename `publish-npm.yml` (filename only), environment `npm`, with **npm publish** allowed. Keep that registry configuration and the GitHub `npm` environment aligned. Do not put npm tokens or credentials in this repository.

For future releases, dispatch `Publish npm package` from `main` with `tag=vMAJOR.MINOR.PATCH`. It checks out the annotated tag, verifies that the tagged commit is on `main` and that npm and Python package versions match, runs tests and package checks, and publishes from GitHub's hosted runner through OIDC. The workflow waits up to 15 minutes for a public registry response and a fresh project-scoped `npx` installation from that version. It retries the install because version metadata can appear before npm's install index resolves the version. Each attempt uses a new project and npm cache. Independently confirm the registry version and package integrity after the run. If the post-publish wait or install fails, first inspect npm: the package may already be published, so do not rerun the publish job for that version. Do not dispatch the workflow for a version already published. The v0.8.2 publish step succeeded, but its first post-publish `npx` check failed during registry propagation; a later fresh registry install passed. See [the v0.8.2 evidence](releases/v0.8.2.md).

PyPI trusted publishing is configured for `mic-agent-extensions`: owner `micsoftware`, repository `agent-extensions`, workflow filename `publish-pypi.yml`, environment `pypi`. For a new tagged release, dispatch the manual `Publish Python package` workflow on `main` with `tag=vMAJOR.MINOR.PATCH`. It checks out that tag, verifies its version and annotated tag, rebuilds and tests from the tag, and publishes through PyPI's short-lived OIDC credential. Verify the PyPI version and a fresh install after success.

## Channels and limits

- GitHub release: source, notes, Python wheel/source archive, npm archive, and SHA-256 checksums.
- PyPI: Python CLI and `review-loop` entry points.
- npm: interactive skill installer CLI.
- Organization marketplace import and deployment are separate rollout steps, not release side effects.
- The live pilots verified Copilot review/fix and an OpenCode/Ollama reviewer/fixer cycle on a disposable local fixture. Claude Code authentication and the Codex child command runtime remain blocked; do not claim those paths are live verified. The local model result does not establish reliability across arbitrary projects.
