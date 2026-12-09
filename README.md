# agent-extensions

A source repository for reusable agent skills, plugins, and MCP servers. Its first component is the Codex QA skill in `skills/agent-qa`. That skill's plugin packaging is deferred until it has been used in several projects.

## Use in a project

1. Copy `templates/docs/qa.md` to the project's `docs/qa.md` and replace the prompts with verified project facts.
2. Add the text in `templates/agent-instructions.md` to the project's agent instructions.
3. Install `skills/agent-qa` into your global Codex skills directory as `agent-qa`. Reinstall after changing the repository copy.

The project guide records commands, URLs, roles, fixtures, and data preservation rules. The skill reads it before testing and reports each check as passed, failed, blocked, or untested, with evidence and a synthetic or live verification label.

## Validate

```powershell
python C:\Users\micha\.codex\skills\.system\skill-creator\scripts\quick_validate.py .\skills\agent-qa
```

The validator checks skill structure; a QA walkthrough must also check the behavior described in the skill.
