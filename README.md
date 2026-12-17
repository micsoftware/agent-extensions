# Agent Extensions

Reusable coding-agent skills and plugins from MIC Software. The nine skills in this source tree follow the [Agent Skills format](https://agentskills.io/) and work with Codex, Claude Code, OpenCode, and GitHub Copilot CLI. This repository is the source of truth for their skill files and plugin packages. Published v0.9.0 contains eight skills; `pr-create` awaits the next release.

## Start in a project

Run the installer from the project where you want the skills. It asks which coding agent to target and installs all eight skills by default:

```sh
npx --yes @micsoftware/agent-extensions@0.9.0 install --ref v0.9.0 --scope project
```

Use `--skill agent-qa` to install one skill. The Python equivalent is `uvx --from mic-agent-extensions==0.9.0 mic-agent-extensions install --ref v0.9.0 --scope project`. Both installers need Git; the npm command needs Node.js, while the Python command needs Python. These commands copy skill files. To run `review-loop`, also install its Python command with `python -m pip install mic-agent-extensions==0.9.0`. The package version pins the installer and `--ref` pins the skill content. See [all installation options](docs/install.md) for plugins, user-wide installs, and agent-specific commands.

**Already installed an older version?** If you use `review-loop` with a project skill, [run both update commands](docs/install.md#using-review-loop-with-a-codex-project-skill-run-both-commands): one updates the skill files and the other updates the Python executable. Other install methods have their own steps in the [update guide](docs/install.md#update-an-existing-installation).

Then open the project in your agent and ask it to use a skill. For example:

| Agent | Request |
| --- | --- |
| Codex | `Use $agent-qa to test this project. Read docs/qa.md first.` |
| Claude Code plugin | `/mic-quality:agent-qa Test this project. Read docs/qa.md first.` |
| OpenCode standalone skill | `@agent-qa Test this project. Read docs/qa.md first.` |
| GitHub Copilot CLI standalone skill | `Use the agent-qa skill to test this project. Read docs/qa.md first.` |

The [agent-qa guide](docs/skills/agent-qa.md) has fuller requests and explains its evidence report. Each other skill has a guide below.

## Choose a skill

| Skill | Use it when you need to… | Guide | Plugin |
| --- | --- | --- | --- |
| `agent-qa` | Test a feature, website, or desktop app and report evidence. | [QA](docs/skills/agent-qa.md) | `mic-quality` |
| `review-to-resolution` | Fix a supplied review or finding list. | [Resolve findings](docs/skills/review-to-resolution.md) | `mic-quality` |
| `review-loop` | Alternate reviewer and fixer runs on a local branch. | [Review loop](docs/skills/review-loop.md) | `mic-quality` |
| `release-orchestrator` | Prepare or publish a versioned release. | [Release workflow](docs/skills/release-orchestrator.md) | `mic-delivery` |
| `release-evidence` | Verify source, CI, artifact, runtime, and acceptance. | [Release evidence](docs/skills/release-evidence.md) | `mic-delivery` |
| `docs-handoff-sync` | Bring project docs and handoff notes in line with verified work. | [Documentation sync](docs/skills/docs-handoff-sync.md) | `mic-delivery` |
| `pr-description` | Draft a PR body from the branch diff with optional tables, style, and character budget. | [PR description](docs/skills/pr-description.md) | `mic-delivery` |
| `pr-create` | Create or update a GitHub or Azure DevOps PR with labels or tags, reviewers, and linked work items. Source only until the next release. | [Create a PR](docs/skills/pr-create.md) | `mic-delivery` |
| `app-scaffold` | Start a SaaS, web, Windows, or AI workflow project. | [Application scaffold](docs/skills/app-scaffold.md) | `mic-starters` |

Each guide has copyable requests for all four supported agents, prerequisites, and expected results. The canonical skill instructions are in [`skills/`](skills/); generated plugin copies are in [`plugins/`](plugins/).

## Install a plugin instead

Codex and Claude Code can install the three plugin packages from this repository's marketplace:

| Agent | Add marketplace | Install a package |
| --- | --- | --- |
| Codex | `codex plugin marketplace add micsoftware/agent-extensions` | `codex plugin add mic-quality@micsoftware` |
| Claude Code | `claude plugin marketplace add micsoftware/agent-extensions` | `claude plugin install mic-quality@micsoftware` |

Replace `mic-quality` with `mic-delivery` or `mic-starters` as needed. OpenCode and Copilot CLI use the skill installer above. [Installation guide](docs/install.md) covers personal and project scopes, selecting agents and skills, verification, and organization rollout.

## Set up the target project

For QA and review, fill the project's `docs/qa.md` with its safe test commands, URLs or desktop launch instructions, roles, fixtures, and data-preservation rules. Start with the [QA guide template](templates/docs/qa.md), then add the [agent instruction snippet](templates/agent-instructions.md) to its `AGENTS.md` or `CLAUDE.md`. The QA skill and review-loop controller can create a missing guide, but they mark unknown facts for you to verify before live testing.

Commit the project guide and project-specific agent instructions. Project-scoped copies of reusable skills can be installed during setup; a cloud agent needs its own install step or committed skill copies. Keep credentials and private data out of public guides.

## Develop this collection

Edit the root [`skills/`](skills/) and [`templates/`](templates/) folders. Rebuild plugin copies and check for drift:

```sh
python scripts/build_plugins.py
python scripts/build_plugins.py --check
python -m unittest discover -s tests -q
```

Maintainers publishing a release should follow the [release runbook](docs/release.md). For workspace and Claude Code administration, see the [organization rollout guide](docs/organization-rollout.md). The [review-loop pilot](docs/review-loop-pilot.md) records which agent and model paths have been exercised. To validate skill structure before publishing, run `gh skill publish --dry-run`.

## License

MIT. See [LICENSE](LICENSE).
