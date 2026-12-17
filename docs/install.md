# Install Agent Extensions

Choose either a plugin or individual skills. Plugins are available in Codex and Claude Code. The interactive installer copies skills for Codex, Claude Code, OpenCode, and GitHub Copilot CLI. Run installation commands from the project you want to use, unless you choose `--scope user`.

## Install a plugin

| Agent | Commands |
| --- | --- |
| Codex | `codex plugin marketplace add micsoftware/agent-extensions` then `codex plugin add mic-quality@micsoftware` |
| Claude Code | `claude plugin marketplace add micsoftware/agent-extensions` then `claude plugin install mic-quality@micsoftware` |

Replace `mic-quality` with `mic-delivery` or `mic-starters` for the other packages, or install more than one. The [plugin catalog](../README.md#choose-a-skill) shows their contents. Check with `codex plugin list --marketplace micsoftware` or `claude plugin list`.

## Install skills with the interactive installer

From the target project, run one of these published installers. It asks which coding agents to target and installs all eight skills by default:

```sh
npx --yes @micsoftware/agent-extensions@0.9.0 install --ref v0.9.0 --scope project
uvx --from mic-agent-extensions==0.9.0 mic-agent-extensions install --ref v0.9.0 --scope project
```

Use either npm with Node.js 18+ or PyPI with Python 3.10+. Both need Git to fetch skill content. These commands copy **skill files only**. The npm package does not install the Python `review-loop` command. If you plan to run `review-loop`, install its Python package as well: `python -m pip install mic-agent-extensions==0.9.0`. Run the npm command from the target project, not this package's source checkout.

- Add `--skill agent-qa` to install one skill; repeat `--skill` for several.
- Add `--agent codex`, `--agent claude-code`, `--agent opencode`, or `--agent github-copilot` to skip the agent picker. Repeat `--agent` to target several agents.
- `--scope project` installs into this project; `--scope user` is the default for personal installation. For automation, pass `--agent` and `--yes`.
- The package version pins the installer. `--ref v0.9.0` pins the skill content to that Git tag. Omit `--ref` to fetch the repository's latest default branch.
- An existing skill folder stops the install before files change. Use `--force` when you intend to replace it.

The installers use [the shared manifest](../install-manifest.json) and copy skills into the selected agent's directory. They do not install the coding agent, grant access to a model, or publish plugins. Personal installs stay on that machine; remote agents need their own installation or committed project skill copies.

### Install just the PR description skill

To install only `pr-description`, select it with `--skill` (change `--agent` or `--scope` to match your project):

```sh
npx --yes @micsoftware/agent-extensions@0.9.0 install --ref v0.9.0 --skill pr-description --scope project --agent codex --yes
```

You can also use `python installer/python/mic_agent_extensions.py install --source <path-to-this-checkout> --skill pr-description --scope project --agent codex --yes` from a local checkout. The [skill guide](skills/pr-description.md) has requests for all four agents.

### Install the PR creation skill from source

The new `pr-create` skill creates GitHub or Azure DevOps PRs with requested labels or PR tags, reviewers, and work item links. Published v0.9.0 does not contain it yet. From this repository checkout, run `python installer/python/mic_agent_extensions.py install --source . --skill pr-create --scope project --project-dir <target-project> --agent codex --yes`. After this change merges, a published installer can fetch it with `--ref main --skill pr-create`; that ref follows current source rather than a fixed release. See the [PR creation guide](skills/pr-create.md).

GitHub Copilot CLI project skills go to `.github/skills/`; personal skills go to `~/.copilot/skills/`. Use `/skills reload` and `/skills list` in Copilot CLI after installing. OpenCode reads project skills from `.agents/skills/` or personal skills from `~/.agents/skills/`. [Copilot skill setup](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills), [OpenCode skill discovery](https://opencode.ai/docs/skills/)

## Update an existing installation

### Using `review-loop` with a Codex project skill? Run both commands

From the project directory in PowerShell, update the skill files **and** the Python command:

```powershell
npx --yes @micsoftware/agent-extensions@0.9.0 install --ref v0.9.0 --scope project --agent codex --force --yes
python -m pip install --upgrade mic-agent-extensions==0.9.0
```

The first command replaces the project's Codex skill files. It does **not** update `review-loop.exe`. The second command updates that executable in the Python environment used by `python`. Check with `python -m pip show mic-agent-extensions` and `review-loop run --help`; the help includes `--resume-from`. On a future release, change the version in both commands **and** the Git tag after `--ref`.

If you use only skills such as `agent-qa`, run just the first command. If you use only the standalone Python `review-loop` command, run just the second. For other agents, installation scopes, plugins, and Python environments, use the paths below.

Run project-scoped commands from the target project and keep the same `--agent` and `--scope` choices you used to install. Review local edits to installed skill folders before replacing them; `--force` overwrites those files.

### Standalone skills from this repository's installer

To update standalone skill files, run **one** of these installer commands from that project. Neither command upgrades a persistent Python `review-loop` executable. Replace `--scope project` with `--scope user` for a personal install. Supply `--agent` so the installer updates the intended agent without prompting; repeat it for each agent you use. Add `--skill NAME` if you installed only selected skills.

```sh
npx --yes @micsoftware/agent-extensions@0.9.0 install --ref v0.9.0 --scope project --agent codex --force --yes
uvx --from mic-agent-extensions==0.9.0 mic-agent-extensions install --ref v0.9.0 --scope project --agent codex --force --yes
```

The package version selects the installer code; `--ref` selects the skill files. Change **both** pins when moving to a newer release. A newly invoked `npx` or `uvx` command uses the requested package version; it does not upgrade an older package installed separately. The same commands work for Claude Code, OpenCode, or Copilot CLI by changing `--agent`. If you intentionally pin a project to an older release, update its setup script or documentation when the team is ready, then run the project's normal checks.

If you installed with `gh skill install`, run `gh skill list --scope project` (or `--scope user`) to inspect it. `gh skill update --dry-run` previews updates, but **pinned skills are skipped**. To retain a version pin, reinstall a chosen skill with `gh skill install micsoftware/agent-extensions agent-qa --agent codex --scope project --pin v0.9.0 --force`, changing the skill, agent, and scope to match your install. To switch to automatic latest-version updates, use `gh skill update --unpin`; this clears the pin. Manually copied skills must be recopied from the new tag.

### Plugins

For Claude Code, refresh the marketplace and update each installed plugin, then restart Claude Code:

```sh
claude plugin marketplace update micsoftware
claude plugin update mic-quality@micsoftware
```

Repeat the second command for `mic-delivery` or `mic-starters` if installed. For Codex, refresh the marketplace snapshot, check the installed version with `codex plugin list --marketplace micsoftware`, and replace an older plugin with the current marketplace version:

```sh
codex plugin marketplace upgrade micsoftware
codex plugin remove mic-quality@micsoftware
codex plugin add mic-quality@micsoftware
```

Repeat the last two commands for other installed plugins as needed, then restart the agent. Preserve any local plugin configuration before removal. Plugin versions are independent of the npm and PyPI installer versions; v0.9.0 includes `mic-delivery` 0.3.0 and `mic-quality` 0.2.4, while `mic-starters` did not change.

### Python `review-loop` command

If you installed the command persistently with pip, upgrade it in the same Python environment where you run it. If you installed it as a uv tool, upgrade that tool instead:

```sh
python -m pip install --upgrade mic-agent-extensions==0.9.0
uv tool upgrade mic-agent-extensions
```

Check with `python -m pip show mic-agent-extensions` or `uv tool list`, then run `review-loop run --help`. A `uvx --from mic-agent-extensions==0.9.0 ...` invocation selects that version for one run; it does not upgrade a persistent pip or uv-tool install. Updating the Python command does not refresh skill folders or plugins, so update those separately if you use them.

## Other installation methods

With a recent GitHub CLI, install one skill for an agent:

```sh
gh skill install micsoftware/agent-extensions agent-qa --agent codex --scope user --pin v0.9.0
gh skill install micsoftware/agent-extensions agent-qa --agent claude-code --scope user --pin v0.9.0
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
