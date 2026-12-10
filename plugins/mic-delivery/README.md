# MIC Delivery

Install in Claude Code with `/plugin install mic-delivery --marketplace micsoftware/agent-extensions`. Codex installation is documented in the repository README.

This plugin contains `release-orchestrator`, `release-evidence`, and `docs-handoff-sync`. Ask Codex to use `$release-orchestrator` to cut a release, `$release-evidence` to verify one, or `$docs-handoff-sync` to update project documentation. In Claude Code, use `/mic-delivery:<skill-name>`. Supply the target project, intended release or change, and relevant evidence. Copy `skills/release-orchestrator/assets/release.md` into a target project's `docs/release.md` and fill in its actual policy before running a release. A release request does not grant permission for unrelated deployment or data migration.

The canonical skill folders are in the repository root. Run `python scripts/build_plugins.py` before publishing and `python scripts/build_plugins.py --check` to detect drift.
