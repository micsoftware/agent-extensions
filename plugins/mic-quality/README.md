# MIC Quality

This plugin bundles `agent-qa` and `review-to-resolution`. The canonical skill sources are in the repository's root `skills/` directory. Run `python scripts/build_plugins.py` from the repository root before publishing and `python scripts/build_plugins.py --check` in validation.

Install from Claude Code with `/plugin install mic-quality --marketplace micsoftware/agent-extensions`, or use the Codex and CLI commands in the repository README.

For a new project, copy `templates/docs/qa.md` into that project's `docs/qa.md`, fill in its actual test commands, URLs, roles, fixtures, and preservation rules, and add `templates/agent-instructions.md` to its agent instructions. The QA skill reads the project guide before testing. It uses an available authorized browser or native computer-use tool when UI checks are requested.

In Codex, ask `Use $agent-qa to test the sign-in flow using docs/qa.md.` In Claude Code, ask `/mic-quality:agent-qa Test the sign-in flow using docs/qa.md.` To resolve a supplied review, invoke `review-to-resolution` with the findings and the target repository.

Plugin installation does not grant credentials, access to a browser or desktop, or permission to alter live data. Those remain governed by the target project's instructions and the user's authorization.
