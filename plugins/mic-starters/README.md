# MIC Starters

Install in Claude Code with `/plugin install mic-starters --marketplace micsoftware/agent-extensions`. Codex installation is documented in the repository README.

This plugin contains `app-scaffold`. Ask Codex to use `$app-scaffold` or Claude Code to use `/mic-starters:app-scaffold`. Name the desired archetype, stack, first user journey, database, worker, and deployment needs. The skill records implemented and deferred components; its bundled generator creates a local ASP.NET Core and React starter when those defaults fit.

See the [application scaffold guide](https://github.com/micsoftware/agent-extensions/blob/main/docs/skills/app-scaffold.md) for agent-specific prompts, generator commands, and verification limits.

With the standalone skill installed in OpenCode, ask `@app-scaffold Create a SaaS starter in ./CustomerPortal with an ASP.NET Core API, React frontend, PostgreSQL, and one runnable customer journey.` In GitHub Copilot CLI, ask `Use the app-scaffold skill to create a SaaS starter in ./CustomerPortal with an ASP.NET Core API, React frontend, PostgreSQL, and one runnable customer journey.` Name any worker or Azure planning needs explicitly.

The canonical skill folder is in the repository root. Run `python scripts/build_plugins.py` before publishing and `python scripts/build_plugins.py --check` to detect drift.
