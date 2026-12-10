# agent-extensions

A public source repository for reusable agent skills, plugins, and MCP servers from MIC Software. The skills follow the [Agent Skills format](https://agentskills.io/) and work with skills-compatible coding agents. The skills are available individually or through three plugin packages.

## Skills

| Skill | Use it for |
| --- | --- |
| [`agent-qa`](skills/agent-qa/SKILL.md) | Automated, browser, and native desktop QA with evidence reporting. |
| [`review-to-resolution`](skills/review-to-resolution/SKILL.md) | Resolve supplied review findings with reproductions, fixes, and a finding ledger. |
| [`release-evidence`](skills/release-evidence/SKILL.md) | Trace a release from intended source through CI, artifact, runtime, and acceptance. |
| [`release-orchestrator`](skills/release-orchestrator/SKILL.md) | Prepare and publish versioned Git tags, releases, and artifacts. |
| [`docs-handoff-sync`](skills/docs-handoff-sync/SKILL.md) | Reconcile Help, design docs, trackers, and handoff notes with verified work. |
| [`app-scaffold`](skills/app-scaffold/SKILL.md) | Start SaaS, web, Windows desktop, or AI workflow projects with selected components. |

Project-specific operations and protected data rules belong in the project repository, not this public collection.

## Plugins

| Plugin | Bundled skills |
| --- | --- |
| [`mic-quality`](plugins/mic-quality) | `agent-qa`, `review-to-resolution` |
| [`mic-delivery`](plugins/mic-delivery) | `release-orchestrator`, `release-evidence`, `docs-handoff-sync` |
| [`mic-starters`](plugins/mic-starters) | `app-scaffold` |

Plugin skill copies and QA project templates are generated from the root `skills/` and `templates/` folders. Keep those root folders as the source of truth:

```sh
python scripts/build_plugins.py
python scripts/build_plugins.py --check
```

To install the plugin in Codex from this repository's [marketplace](.agents/plugins/marketplace.json):

```sh
codex plugin marketplace add micsoftware/agent-extensions
codex plugin add mic-quality@micsoftware
codex plugin add mic-delivery@micsoftware
codex plugin add mic-starters@micsoftware
```

For Claude Code, use its [marketplace](.claude-plugin/marketplace.json):

```sh
claude plugin marketplace add micsoftware/agent-extensions
claude plugin install mic-quality@micsoftware
claude plugin install mic-delivery@micsoftware
claude plugin install mic-starters@micsoftware
```

Then invoke the skill by name in Codex (for example, `$agent-qa`) or by plugin and skill in Claude Code (for example, `/mic-quality:agent-qa`). Each plugin folder includes a short usage guide. The standalone `gh skill install` instructions below remain available if you want one skill without its plugin.

For organization rollout, a ChatGPT workspace admin can import the GitHub repository under **Admin → Plugins → Add → Import marketplace**, review the imported entries, and assign role access. Claude Code admins can add this repository to managed `extraKnownMarketplaces` and enable the desired `plugin@micsoftware` entries. These are separate organization settings; committing the catalog does not turn the plugins on for every member. These coding plugins require a local executor for repository work; web-only ChatGPT sessions cannot run local builds or desktop QA.

See [the organization rollout guide](docs/organization-rollout.md) for the exact admin steps, a Claude Code managed-settings example, and verification commands.

## Install the skill

With a recent GitHub CLI, install the skill for your agent. Use `--scope project` instead of `--scope user` to install only in the current project.

```sh
gh skill install micsoftware/agent-extensions agent-qa --agent codex --scope user
gh skill install micsoftware/agent-extensions agent-qa --agent claude-code --scope user
```

Replace `agent-qa` with another skill name above. To install every public skill instead:

```sh
gh skill install micsoftware/agent-extensions --all --agent codex --scope user
gh skill install micsoftware/agent-extensions --all --agent claude-code --scope user
```

Run only the command for the agent you use. `gh skill install --help` lists other supported agents. The GitHub CLI skill commands are currently in preview.

For a manual install, clone this repository and copy the entire chosen `skills/<name>` folder into your agent's personal skills directory. On Windows, this example installs `agent-qa` from the repository in PowerShell:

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

For the other skills, ask Codex with `$review-to-resolution`, `$release-orchestrator`, `$release-evidence`, `$docs-handoff-sync`, or `$app-scaffold`. In Claude Code use the corresponding `/skill-name` command for standalone skills, or `/plugin-name:skill-name` when installed through a plugin. Each skill reads the target project's own instructions and evidence before acting.

## Cut a release

Copy the [release guide template](skills/release-orchestrator/assets/release.md) into the target project's `docs/release.md` and record its real version files, tag pattern, commands, CI, artifacts, and publish gates. Then ask Codex, `Use $release-orchestrator to prepare and publish the next preview release of this project using docs/release.md.` In Claude Code with the plugin, use `/mic-delivery:release-orchestrator`. The skill builds and checks the intended release, creates its project-formatted tag and release when requested, and verifies the remote result. `release-evidence` remains available for verification-only work.

## Start an application

Install `app-scaffold` using the commands above, replacing `agent-qa` with `app-scaffold`. Then ask, for example, `Use $app-scaffold to create a SaaS starter with an ASP.NET Core API, React frontend, PostgreSQL, and a worker. Prepare an Azure deployment plan, but do not provision resources.` For a Windows app, ask for an Avalonia starter; for an agent app, describe its workflow and tool permissions. The skill selects a coherent first journey, generates the chosen components, and records what remains unimplemented.

The bundled local starter generator supports common web combinations without cloud access:

```sh
python skills/app-scaffold/scripts/scaffold.py MyApp ./MyApp --type web
python skills/app-scaffold/scripts/scaffold.py MyAgent ./MyAgent --type agent-workflow --worker
```

It requires .NET 10 to build the API and worker, and Node.js/npm to install and build the React frontend. Its `--database` option records the intended SQL Server or PostgreSQL choice; the skill still needs to implement a real data model and migration for a data-backed project. The generator creates a new folder and refuses to overwrite an existing one. Azure infrastructure, identity, tenant isolation, and real model integration are project-specific and are not generated by that local starter.

## Validate

```sh
gh skill publish --dry-run
```

The dry run checks Agent Skills structure. For any agent, also review a QA report to confirm that synthetic checks are not presented as live acceptance and blocked or untested checks are not reported as passed.

## License

MIT. See [LICENSE](LICENSE).
