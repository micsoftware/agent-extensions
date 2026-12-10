# MIC Delivery

Install in Claude Code with `/plugin install mic-delivery --marketplace micsoftware/agent-extensions`. Codex installation is documented in the repository README.

This plugin contains `release-evidence` and `docs-handoff-sync`. Ask Codex to use `$release-evidence` or `$docs-handoff-sync`; in Claude Code, use `/mic-delivery:release-evidence` or `/mic-delivery:docs-handoff-sync`. Supply the target project, intended release or change, and relevant evidence. The skills distinguish verified facts from missing evidence and do not grant deployment permission.

The canonical skill folders are in the repository root. Run `python scripts/build_plugins.py` before publishing and `python scripts/build_plugins.py --check` to detect drift.
