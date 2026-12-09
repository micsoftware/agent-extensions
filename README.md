# agent-extensions

A source repository for reusable agent skills, plugins, and MCP servers. Its first component is the `agent-qa` skill in `skills/agent-qa`, shared by Codex and Claude Code. Plugin packaging is deferred until the skill has been used in several projects.

## Install the skill

From this repository in PowerShell, copy the skill to each agent's personal skills folder:

```powershell
$sourceSkill = (Resolve-Path .\skills\agent-qa).Path
foreach ($agentSkillDir in @((Join-Path $HOME '.codex\skills\agent-qa'), (Join-Path $HOME '.claude\skills\agent-qa'))) {
    New-Item -ItemType Directory -Path $agentSkillDir -Force | Out-Null
    Copy-Item -Path (Join-Path $sourceSkill '*') -Destination $agentSkillDir -Recurse -Force
}
```

The repository copy is the source of truth. Recopy it after changes. These personal installations apply to local sessions on this machine; a remote or cloud agent needs its own installation.

## Set up a project

1. Copy `templates/docs/qa.md` to the project's `docs/qa.md` and replace the prompts with verified project facts.
2. Add `templates/agent-instructions.md` to the project's `AGENTS.md`. Claude Code can also use `AGENTS.md`; if the project already uses `CLAUDE.md`, add the same QA instruction there.
3. Keep the guide current when commands, URLs, roles, fixtures, or preservation rules change.

The project guide records commands, URLs, roles, fixtures, and data preservation rules. The skill reads it before testing and reports each check as passed, failed, blocked, or untested, with evidence and a synthetic or live verification label.

## Run QA

- **Codex:** Ask, `Use $agent-qa to test the sign-in flow. Read docs/qa.md first and report synthetic and live checks separately.`
- **Claude Code:** Ask, `/agent-qa Test the sign-in flow. Read docs/qa.md first and report synthetic and live checks separately.`

Both agents may also select the skill automatically for relevant QA requests. The skill does not supply project URLs, credentials, or permission to change live data; those come from the project's guide and the user's instructions.

## Validate

```powershell
python C:\Users\micha\.codex\skills\.system\skill-creator\scripts\quick_validate.py .\skills\agent-qa
```

The validator checks skill structure. For either agent, also review a QA report to confirm that synthetic checks are not presented as live acceptance and blocked or untested checks are not reported as passed.
