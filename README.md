# agent-extensions

A public source repository for reusable agent skills, plugins, and MCP servers from MIC Software. Its first component is the `agent-qa` skill in `skills/agent-qa`. The skill follows the [Agent Skills format](https://agentskills.io/) and works with skills-compatible coding agents. Plugin packaging is deferred until the skill has been used in several projects.

## Install the skill

With a recent GitHub CLI, install the skill for your agent. Use `--scope project` instead of `--scope user` to install only in the current project.

```sh
gh skill install micsoftware/agent-extensions agent-qa --agent codex --scope user
gh skill install micsoftware/agent-extensions agent-qa --agent claude-code --scope user
```

Run only the command for the agent you use. `gh skill install --help` lists other supported agents. The GitHub CLI skill commands are currently in preview.

For a manual install, clone this repository and copy the entire `skills/agent-qa` folder into your agent's personal skills directory. On Windows, from this repository in PowerShell:

```powershell
$sourceSkill = (Resolve-Path .\skills\agent-qa).Path
foreach ($agentSkillDir in @((Join-Path $HOME '.codex\skills\agent-qa'), (Join-Path $HOME '.claude\skills\agent-qa'))) {
    New-Item -ItemType Directory -Path $agentSkillDir -Force | Out-Null
    Copy-Item -Path (Join-Path $sourceSkill '*') -Destination $agentSkillDir -Recurse -Force
}
```

Codex uses `~/.agents/skills/` or `~/.codex/skills/` depending on the installation; Claude Code uses `~/.claude/skills/`. The repository copy is the source of truth. Reinstall after changes. Personal installations apply to local sessions on that machine; a remote or cloud agent needs its own installation.

## Set up a project

1. Copy [the QA guide template](templates/docs/qa.md) to the project's `docs/qa.md` and replace the prompts with verified project facts.
2. Add [the agent instruction snippet](templates/agent-instructions.md) to the project's `AGENTS.md`. Claude Code can also use `AGENTS.md`; if the project already uses `CLAUDE.md`, add the same QA instruction there.
3. Keep the guide current when commands, URLs, roles, fixtures, or preservation rules change.

The project guide records commands, URLs, desktop app builds, roles, fixtures, and data preservation rules. The skill reads it before testing and reports each check as passed, failed, blocked, or untested, with evidence and a synthetic or live verification label.

## Run QA

- **Codex:** Ask, `Use $agent-qa to test the sign-in flow. Read docs/qa.md first and report synthetic and live checks separately.`
- **Claude Code:** Ask, `/agent-qa Test the sign-in flow. Read docs/qa.md first and report synthetic and live checks separately.`

Skills-compatible agents may also select the skill automatically for relevant QA requests. The skill does not supply project URLs, credentials, or permission to change live data; those come from the project's guide and the user's instructions. If your agent lacks automatic skill discovery, point it at `skills/agent-qa/SKILL.md` and the project's `docs/qa.md` explicitly.

For desktop QA, describe the app, build, OS, launch method, safe fixtures, and permitted interactions in `docs/qa.md`. Ask, for example, `Use agent-qa to test keyboard navigation and resize behavior in the desktop app.` The agent uses an available, authorized computer-use tool; the skill does not install or grant one. Browser-only checks do not count as native desktop verification.

## Validate

```sh
gh skill publish --dry-run
```

The dry run checks Agent Skills structure. For any agent, also review a QA report to confirm that synthetic checks are not presented as live acceptance and blocked or untested checks are not reported as passed.

## License

MIT. See [LICENSE](LICENSE).
