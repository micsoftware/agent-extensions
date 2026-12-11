# Install Agent Extensions

Choose either a plugin or individual skills. Plugins are available in Codex and Claude Code. The interactive installer copies skills for Codex, Claude Code, OpenCode, and GitHub Copilot CLI. Run installation commands from the project you want to use, unless you choose `--scope user`.

## Install a plugin

| Agent | Commands |
| --- | --- |
| Codex | `codex plugin marketplace add micsoftware/agent-extensions` then `codex plugin add mic-quality@micsoftware` |
| Claude Code | `claude plugin marketplace add micsoftware/agent-extensions` then `claude plugin install mic-quality@micsoftware` |

Replace `mic-quality` with `mic-delivery` or `mic-starters` for the other packages, or install more than one. The [plugin catalog](../README.md#choose-a-skill) shows their contents. Check with `codex plugin list --marketplace micsoftware` or `claude plugin list`.

## Install skills with the interactive installer

From the target project, run one of these published installers. It asks which coding agents to target and installs all seven skills by default:

```sh
npx --yes @micsoftware/agent-extensions@0.8.2 install --ref v0.8.2 --scope project
uvx --from mic-agent-extensions==0.8.2 mic-agent-extensions install --ref v0.8.2 --scope project
```

Use either npm with Node.js 18+ or PyPI with Python 3.10+. Both need Git to fetch skill content. The npm package is an installer and does not require Python. The Python package also provides the `review-loop` command. Run the npm command from the target project, not this package's source checkout.

- Add `--skill agent-qa` to install one skill; repeat `--skill` for several.
- Add `--agent codex`, `--agent claude-code`, `--agent opencode`, or `--agent github-copilot` to skip the agent picker. Repeat `--agent` to target several agents.
- `--scope project` installs into this project; `--scope user` is the default for personal installation. For automation, pass `--agent` and `--yes`.
- The package version pins the installer. `--ref v0.8.2` pins the skill content to that Git tag. Omit `--ref` to fetch the repository's latest default branch.
- An existing skill folder stops the install before files change. Use `--force` when you intend to replace it.

The installers use [the shared manifest](../install-manifest.json) and copy skills into the selected agent's directory. They do not install the coding agent, grant access to a model, or publish plugins. Personal installs stay on that machine; remote agents need their own installation or committed project skill copies.

GitHub Copilot CLI project skills go to `.github/skills/`; personal skills go to `~/.copilot/skills/`. Use `/skills reload` and `/skills list` in Copilot CLI after installing. OpenCode reads project skills from `.agents/skills/` or personal skills from `~/.agents/skills/`. [Copilot skill setup](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills), [OpenCode skill discovery](https://opencode.ai/docs/skills/)

## Other installation methods

With a recent GitHub CLI, install one skill for an agent:

```sh
gh skill install micsoftware/agent-extensions agent-qa --agent codex --scope user --pin v0.8.2
gh skill install micsoftware/agent-extensions agent-qa --agent claude-code --scope user --pin v0.8.2
```

Replace the skill or agent name as needed. Use `--scope project` for one project, `--all` for every skill, or omit `--pin` for the latest repository tag. `gh skill install --help` lists supported agents; these GitHub CLI skill commands are in preview. The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) also has an agent picker: `npx skills add micsoftware/agent-extensions`.

To install manually, copy an entire `skills/<name>` folder from this repository into your agent's user or project skills directory. Codex uses `~/.agents/skills/` or `~/.codex/skills/` depending on its installation; Claude Code uses `~/.claude/skills/`. Keep this repository as the source of truth and reinstall when it changes.

You can also run the installers from GitHub without a registry package:

```sh
uvx --from git+https://github.com/micsoftware/agent-extensions.git mic-agent-extensions install
npx --yes --package=github:micsoftware/agent-extensions mic-agent-extensions install
```

From a local checkout, preview installation into a target project:

```sh
python installer/python/mic_agent_extensions.py install --source . --agent codex --scope project --project-dir /path/to/project --dry-run
node installer/node/cli.js install --source . --agent codex --scope project --project-dir /path/to/project --dry-run
```

Remove `--dry-run` to install. For an organization-wide plugin rollout, use the [organization guide](organization-rollout.md); a marketplace catalog alone does not enable plugins for every member.

## Use a skill

Open the target project in your agent and name the skill in your request. For example, ask Codex `Use $agent-qa to test the sign-in flow using docs/qa.md`, Claude Code `/mic-quality:agent-qa Test the sign-in flow using docs/qa.md`, OpenCode `@agent-qa Test the sign-in flow using docs/qa.md`, or Copilot CLI `Use the agent-qa skill to test the sign-in flow using docs/qa.md`. See the [skill guides](../README.md#choose-a-skill) for full requests and expected results.
