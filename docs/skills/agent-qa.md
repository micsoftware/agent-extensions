# Agent QA

Use `agent-qa` to test a feature, bug fix, website journey, or native desktop flow. It selects relevant automated and UI checks, follows the project's permissions, and reports what it observed. It uses an available, authorized browser or computer-use tool; installing the skill does not install a browser or desktop driver.

## Before you ask

Add the project's real test commands, URLs or desktop launch command, roles, fixtures, and data-preservation rules to [`docs/qa.md`](../../templates/docs/qa.md) in that project. The skill creates a guide with unknowns marked when it is absent. Fill in unknown permissions and data rules before affected live checks. Add the [agent instruction snippet](../../templates/agent-instructions.md) to `AGENTS.md` or `CLAUDE.md` so later agents read the guide first. Keep credentials and personal data out of the guide.

## Ask your agent

| Agent | Example request |
| --- | --- |
| Codex | `Use $agent-qa to test the sign-in and password-reset flows. Read docs/qa.md first; test its roles and mobile widths. Report evidence for each check.` |
| Claude Code plugin | `/mic-quality:agent-qa Test the Windows app's keyboard navigation and narrow-window layout using the fixture in docs/qa.md.` |
| OpenCode standalone skill | `@agent-qa Test the sign-in flow using the roles and mobile widths in docs/qa.md. Report synthetic and live checks separately.` |
| GitHub Copilot CLI standalone skill | `Use the agent-qa skill to test keyboard navigation in the Windows app. Read docs/qa.md and report blocked checks as blocked.` |

For a standalone Claude Code skill, start with `/agent-qa`. For desktop QA, record the app build, OS, launch method, safe fixture, and permitted interactions in the project guide. Ask for keyboard navigation, resizing, native dialogs, or other specific behavior. Browser-only evidence does not verify a native desktop app.

## Read the result

Each check is **passed**, **failed**, **blocked**, or **untested**, with the build or URL, role, command or steps, observation, and evidence. The report distinguishes synthetic checks from live verification. Browser checks should include relevant console or network failures; desktop checks should identify the OS, window, build, and safe interactions. A passing local test does not prove an authenticated live role, real provider action, native dialog, or production flow that was not exercised. If a required UI tool is unavailable, independent checks can still run and the unreachable check is **blocked**.

The [skill instructions](../../skills/agent-qa/SKILL.md) define its full workflow.
