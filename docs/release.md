# Release guide

## Scope and versions

- Release from `main` after its implementation PR and CI pass.
- Repository tags and GitHub releases use `vMAJOR.MINOR.PATCH`. The next release after `v0.7.0` is `v0.8.0` because it adds the review loop and installable CLIs.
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
2. Create and push the annotated `v0.8.0` tag on that exact commit. Verify the remote tag target.
3. Create a GitHub release from the tag with release notes and verified distribution artifacts. Verify its URL and attached file hashes.
4. Publish `mic-agent-extensions` to PyPI and `@micsoftware/agent-extensions` to npm only with the registry owner's authorization and configured credentials or trusted publishing. A GitHub release alone does not publish either registry package. Verify each registry version and a fresh install afterward.

The first npm publication requires an account with rights to the `@micsoftware` scope; verify its login immediately before publishing. For future automated releases, prefer registry trusted publishing rather than persistent tokens; configure the registry side before enabling a publishing workflow. PyPI supports a pending trusted publisher for a first release. Do not put credentials in this repository.

For the first PyPI release, register a **pending trusted publisher** in the PyPI account that should own `mic-agent-extensions`: owner `micsoftware`, repository `agent-extensions`, workflow filename `publish-pypi.yml`, environment `pypi`. Once that registry registration is confirmed, dispatch the manual `Publish Python package` workflow on `main` with `tag=v0.8.0`. It checks out that tag, verifies its version and annotated tag, rebuilds and tests from the tag, and publishes through PyPI's short-lived OIDC credential. Verify the PyPI version and install from PyPI after success. Do not dispatch before the pending publisher is registered.

## Channels and limits

- GitHub release: source, notes, Python wheel/source archive, npm archive, and SHA-256 checksums.
- PyPI: Python CLI and `review-loop` entry points.
- npm: interactive skill installer CLI.
- Organization marketplace import and deployment are separate rollout steps, not release side effects.
- The live pilot verified Copilot review/fix and OpenCode/Ollama review with a Copilot fixer. Claude Code authentication and the Codex child command runtime remain blocked; do not claim those paths are live verified.
