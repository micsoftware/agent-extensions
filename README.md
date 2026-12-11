# agent-extensions

A public source repository for reusable agent skills, plugins, and MCP servers from MIC Software. The skills follow the [Agent Skills format](https://agentskills.io/) and work with skills-compatible coding agents. The skills are available individually or through three plugin packages.

## Get started

Install the **mic-quality** plugin for QA and code review. Run the commands for your coding agent in a terminal:

| Coding agent | Install |
| --- | --- |
| Codex | `codex plugin marketplace add micsoftware/agent-extensions` then `codex plugin add mic-quality@micsoftware` |
| Claude Code | `claude plugin marketplace add micsoftware/agent-extensions` then `claude plugin install mic-quality@micsoftware` |

For OpenCode or GitHub Copilot, run the published installer from your project directory. It asks which agent to target and installs all seven skills by default:

```sh
npx --yes @micsoftware/agent-extensions@0.8.2 install --ref v0.8.2 --scope project
```

The Python equivalent is `uvx --from mic-agent-extensions==0.8.2 mic-agent-extensions install --ref v0.8.2 --scope project`. Both commands need Git to download the skills. Add `--skill agent-qa` to install just one skill. Omit `--ref v0.8.2` to install skills from the latest `main` branch. The package version pins the installer; `--ref` pins the skill content.

Check the installation with `codex plugin list --marketplace micsoftware`, `claude plugin list`, or `gh skill list --scope project`, as appropriate. In Codex, ask **“Use the agent-qa skill to test this project; read docs/qa.md first.”** In Claude Code with the plugin, use `/mic-quality:agent-qa Test this project; read docs/qa.md first.` See [project setup](#set-up-a-project) and [more examples](#use-the-skills).

## Skills

| Skill | Use it for | Usage guide |
| --- | --- | --- |
| [`agent-qa`](skills/agent-qa/SKILL.md) | Automated, browser, and native desktop QA with evidence reporting. | [Run project QA](#run-project-qa) |
| [`review-to-resolution`](skills/review-to-resolution/SKILL.md) | Resolve supplied review findings with reproductions, fixes, and a finding ledger. | [Resolve review findings](#resolve-review-findings) |
| [`review-loop`](skills/review-loop/SKILL.md) | Alternate local reviewer and fixer runs on a branch until a configurable review policy is met. | [Run a local review loop](#run-a-local-review-loop) |
| [`release-evidence`](skills/release-evidence/SKILL.md) | Trace a release from intended source through CI, artifact, runtime, and acceptance. | [Verify release evidence](#verify-release-evidence) |
| [`release-orchestrator`](skills/release-orchestrator/SKILL.md) | Prepare and publish versioned Git tags, releases, and artifacts. | [Cut a release](#cut-a-release) |
| [`docs-handoff-sync`](skills/docs-handoff-sync/SKILL.md) | Reconcile Help, design docs, trackers, and handoff notes with verified work. | [Sync documentation and handoff](#sync-documentation-and-handoff) |
| [`app-scaffold`](skills/app-scaffold/SKILL.md) | Start SaaS, web, Windows desktop, or AI workflow projects with selected components. | [Start an application](#start-an-application) |

Project-specific operations and protected data rules belong in the project repository, not this public collection.

## Plugins

| Plugin | Bundled skills |
| --- | --- |
| [`mic-quality`](plugins/mic-quality) | `agent-qa`, `review-to-resolution`, `review-loop` |
| [`mic-delivery`](plugins/mic-delivery) | `release-orchestrator`, `release-evidence`, `docs-handoff-sync` |
| [`mic-starters`](plugins/mic-starters) | `app-scaffold` |

Plugin skill copies and QA project templates are generated from the root `skills/` and `templates/` folders. Keep those root folders as the source of truth:

```sh
python scripts/build_plugins.py
python scripts/build_plugins.py --check
```

## Installer details

The installers ask which coding agents to target, then copy the selected skills to each agent's user or project directory. They support Codex, Claude Code, OpenCode, and GitHub Copilot. The Python and npm CLIs read the same [`install-manifest.json`](install-manifest.json) and fetch this Git repository as their skill source; Git is required for a remote install. They do not install agent executables or publish plugins. Remote installs use the repository's current default branch unless `--ref` selects a tag or branch.

From a local checkout, try either installer without changing your user setup:

```sh
python installer/python/mic_agent_extensions.py install --source . --agent codex --scope project --project-dir /path/to/project --dry-run
node installer/node/cli.js install --source . --agent codex --scope project --project-dir /path/to/project --dry-run
```

Remove `--dry-run` to install. Omit `--agent` in an interactive terminal to choose agents from a menu. Use repeated `--agent` or `--skill` flags for precise selection, `--scope user` (the default) for a personal install, and `--force` to replace an existing skill folder. Without `--force`, an existing folder stops the install before any files are changed. For CI, pass `--agent` and `--yes`.

Choose `--agent github-copilot` for Copilot. Personal skills go to `~/.copilot/skills/`; project skills go to `.github/skills/`. Copilot CLI can reload newly installed skills with `/skills reload` and show them with `/skills list`. Commit project skills if Copilot runs remotely against the repository; a personal installation stays on your machine. [GitHub Copilot skill locations and commands](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)

You can also run the installers directly from GitHub:

```sh
uvx --from git+https://github.com/micsoftware/agent-extensions.git mic-agent-extensions install
npx --yes --package=github:micsoftware/agent-extensions mic-agent-extensions install
```

The v0.8.2 release uses [PyPI](https://pypi.org/project/mic-agent-extensions/0.8.2/) and [npm](https://www.npmjs.com/package/@micsoftware/agent-extensions/v/0.8.2). These pinned commands work after both registries publish the version. From your target project, run either installer:

```sh
uvx --from mic-agent-extensions==0.8.2 mic-agent-extensions install --ref v0.8.2
npx --yes @micsoftware/agent-extensions@0.8.2 install --ref v0.8.2
```

Omit the package version pin to use the latest installer release, and omit `--ref` to install skill content from the current default branch. Both installers prompt for target coding agents in an interactive terminal. Installing the Python package also provides `review-loop`. The npm installer runs on Node.js and does not require Python; `review-loop` remains a separate Python command. Run the npm command from the target project, not this package's source checkout.

For skills only, the existing [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) also offers an agent picker: `npx skills add micsoftware/agent-extensions`. For Codex and Claude Code plugin features, use the native plugin marketplace commands below.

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

Then ask Codex to use the skill by name (for example, “Use the agent-qa skill”) or invoke it by plugin and skill in Claude Code (for example, `/mic-quality:agent-qa`). Each plugin folder includes a short usage guide. The standalone `gh skill install` instructions below remain available if you want one skill without its plugin.

OpenCode can load the same `SKILL.md` folders from `~/.agents/skills/` or a project's `.agents/skills/`. Copy the desired `skills/<name>` folder there, then mention it as `@<name>` in OpenCode (for example, `@review-loop`). The local review-loop controller also accepts `runner: opencode`; this does not require publishing a separate OpenCode plugin. [OpenCode skill discovery](https://opencode.ai/docs/skills/)

For organization rollout, a ChatGPT workspace admin can import the GitHub repository under **Admin → Plugins → Add → Import marketplace**, review the imported entries, and assign role access. Claude Code admins can add this repository to managed `extraKnownMarketplaces` and enable the desired `plugin@micsoftware` entries. These are separate organization settings; committing the catalog does not turn the plugins on for every member. These coding plugins require a local executor for repository work; web-only ChatGPT sessions cannot run local builds or desktop QA.

See [the organization rollout guide](docs/organization-rollout.md) for the exact admin steps, a Claude Code managed-settings example, and verification commands.

## Install a standalone skill

With a recent GitHub CLI, install the skill for your agent. Use `--scope project` instead of `--scope user` to install only in the current project.

```sh
gh skill install micsoftware/agent-extensions agent-qa --agent codex --scope user --pin v0.8.2
gh skill install micsoftware/agent-extensions agent-qa --agent claude-code --scope user --pin v0.8.2
```

Replace `agent-qa` with another skill name above. To install every public skill instead:

```sh
gh skill install micsoftware/agent-extensions --all --agent codex --scope user --pin v0.8.2
gh skill install micsoftware/agent-extensions --all --agent claude-code --scope user --pin v0.8.2
```

Run only the command for the agent you use. `gh skill install --help` lists other supported agents. Remove `--pin` to install the latest repository tag. The GitHub CLI skill commands are currently in preview.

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

1. The QA skill or review-loop controller creates `docs/qa.md` from [the QA guide template](templates/docs/qa.md) when missing. Replace the prompts with verified project facts.
2. Add [the agent instruction snippet](templates/agent-instructions.md) to the project's `AGENTS.md`. Claude Code can also use `AGENTS.md`; if the project already uses `CLAUDE.md`, add the same QA instruction there.
3. Keep the guide current when commands, URLs, roles, fixtures, or preservation rules change.

The project guide records commands, URLs, desktop app builds, roles, fixtures, and data preservation rules. The skill reads it before testing and reports each check as passed, failed, blocked, or untested, with evidence and a synthetic or live verification label.

## Use the skills

After installing `mic-quality`, try a QA request in the project you want to test:

| Agent and installation | Example request |
| --- | --- |
| Codex plugin or standalone skill | `Use the agent-qa skill to test the sign-in flow. Read docs/qa.md first and report synthetic and live checks separately.` |
| Claude Code plugin | `/mic-quality:agent-qa Test the sign-in flow. Read docs/qa.md first and report synthetic and live checks separately.` |
| Claude Code standalone skill | `/agent-qa Test the sign-in flow. Read docs/qa.md first and report synthetic and live checks separately.` |
| OpenCode standalone skill | `@agent-qa Test the sign-in flow. Read docs/qa.md first and report synthetic and live checks separately.` |
| GitHub Copilot CLI standalone skill | `Use the agent-qa skill to test the sign-in flow. Read docs/qa.md first and report synthetic and live checks separately.` |

Skills-compatible agents may also select the skill automatically for relevant QA requests. The skill does not supply project URLs, credentials, or permission to change live data; those come from the project's guide and the user's instructions. If your agent lacks automatic skill discovery, point it at `skills/agent-qa/SKILL.md` and the project's `docs/qa.md` explicitly.

For desktop QA, describe the app, build, OS, launch method, safe fixtures, and permitted interactions in `docs/qa.md`. Ask, for example, `Use agent-qa to test keyboard navigation and resize behavior in the desktop app.` The agent uses an available, authorized computer-use tool; the skill does not install or grant one. Browser-only checks do not count as native desktop verification.

For another workflow, name its skill in your request: `review-to-resolution` for supplied findings, `review-loop` for iterative review, `release-orchestrator` for a release, `release-evidence` for verification, `docs-handoff-sync` for documentation, or `app-scaffold` for a new project. In Claude Code use `/skill-name` for a standalone skill or `/plugin-name:skill-name` for a plugin skill. Each skill reads the target project's instructions and evidence before acting.

## Run project QA

Use `agent-qa` when you want evidence for a feature, bug fix, website journey, or native desktop flow. It chooses relevant tests and UI checks; it is not a test framework or a browser/desktop driver by itself. The agent uses whichever authorized browser or computer-use tool is available. If one is missing, it can still run independent checks and marks the unreachable UI check **blocked**.

Before the first QA run, put the project's real commands, URLs or desktop launch command, test roles, fixtures, and data-preservation rules in `docs/qa.md` using [the template](templates/docs/qa.md). If that file is missing, the skill creates it with unknowns marked; verify the missing facts before affected tests. Add [the agent instruction snippet](templates/agent-instructions.md) to `AGENTS.md` or `CLAUDE.md` so future agents read the guide first. Keep secrets and personal data out of the guide.

Example requests from the target project:

```text
Codex: Use agent-qa to test the sign-in and password-reset journeys in the local web app. Read docs/qa.md first; test the roles and mobile widths it names. Report evidence for each check.
Claude Code: /mic-quality:agent-qa Test the Windows app's keyboard navigation and narrow-window layout using the synthetic fixture in docs/qa.md.
OpenCode: @agent-qa Test the sign-in journey using the roles and mobile widths in docs/qa.md. Report synthetic and live checks separately.
GitHub Copilot CLI: Use the agent-qa skill to test keyboard navigation in the Windows app. Read docs/qa.md and report blocked checks as blocked.
```

The report gives each check **passed**, **failed**, **blocked**, or **untested**, with the build or URL, role, steps or command, observation, and evidence. Synthetic tests and live verification are labelled separately. A passing local test does not establish a live provider call, authenticated role, native dialog, or real-data flow that was not exercised. Browser checks should include relevant console or network failures; desktop checks should name the OS, window, build, and safe interactions. The guide controls whether fixture writes, account changes, capture, external sends, installation, or production data access are allowed.

## Resolve review findings

Use `review-to-resolution` when you already have a review, issue list, or product finding to address. Supply the findings or link to their local report, identify the branch, and include any reproduction steps. For a new open-ended review that should keep alternating reviewer and fixer, use [`review-loop`](#run-a-local-review-loop) instead.

```text
Codex: Use review-to-resolution on findings R1-R4 in docs/review.md. Check each against the current branch, fix confirmed defects, run the relevant tests, and return a finding ledger.
Claude Code: /mic-quality:review-to-resolution Resolve the supplied review comments on this branch. Preserve unrelated work and report any finding that needs a product decision.
OpenCode: @review-to-resolution Resolve findings R1-R4 in docs/review.md against the current branch. Verify each finding and report fixes, checks, and open decisions.
GitHub Copilot CLI: Use the review-to-resolution skill on findings R1-R4 in docs/review.md. Verify each finding before editing and return a finding ledger with test evidence.
```

The skill checks current source before accepting a reviewer's proposed cause, reproduces where practical, makes bounded fixes, and runs focused and project-required checks. Its ledger marks each finding **fixed**, **already resolved**, **not reproduced**, **blocked**, or **requires decision**. Test results use **passed**, **failed**, **blocked**, or **untested** with evidence. A source fix, built artifact, running app, and live acceptance are separate claims; the skill reports only what was observed. It does not replay real provider calls, imports, permission grants, or deployments solely to reproduce a finding.

## Run a local review loop

The `review-loop` skill can invoke its bundled Python controller. For a shell command available in any project, install it with `python -m pip install mic-agent-extensions==0.8.2` after publication, or install from this checkout with `python -m pip install .`. Python 3.10 or later, Git, and the selected Codex, Claude Code, OpenCode, or GitHub Copilot CLI are required. Hosted models also need their provider credentials. The controller runs locally and can prepare a GitHub PR in an isolated checkout.

```sh
review-loop run                # review and fix the current branch using defaults
review-loop init               # optional guided .review-loop.yaml setup
review-loop run --dry-run      # inspect resolved settings without agent calls
```

From your coding agent's chat in the target project's feature branch, paste this request. The agent uses the skill to run the controller; you do not have to prompt the reviewer and fixer separately:

```text
Use $review-loop to review and fix my current branch against main. Read the project agent instructions and docs/qa.md first. Use the reviewer, fixer, severity policy, and safe checks in .review-loop.yaml if it exists. Show the resolved settings with a dry run, then run the loop. Report each round's findings by severity, the changes made, check results with synthetic or live labels, the report path, and any remaining merge gate. Do not push or merge.
```

Use the invocation below in place of `Use $review-loop` for another agent; keep the rest of the request:

| Agent | Invocation |
| --- | --- |
| Codex | `Use $review-loop` |
| Claude Code plugin | `/mic-quality:review-loop` |
| Claude Code standalone skill | `/review-loop` |
| OpenCode standalone skill | `@review-loop` |
| GitHub Copilot CLI standalone skill | `Use the review-loop skill` |

If `.review-loop.yaml` is missing, the skill can create it when the project guide supplies verified safe check commands. Otherwise the controller runs with defaults and reports checks **untested** rather than recommending a merge. The loop creates `docs/qa.md` when missing and marks unknown project facts. By default both roles use Codex's configured model. Use [`.review-loop.yaml`](skills/review-loop/references/configuration.md) to pick different runners or models, set High/Medium as blocking, accept Low/Very Low with a recorded reason, and list safe checks. CLI flags can override models for one run. `run` does not commit, push, merge, or perform browser, desktop, or live provider checks automatically.

Put portable commands in the YAML: run them from the project root, use `pwsh -NoProfile -File ...` when a Windows script needs PowerShell 7, and move machine-specific fixture paths into a project QA script with a documented environment variable. Review untracked files before using a hosted model, since the reviewer prompt can include bounded excerpts of them. The controller verifies edits and check exit codes; a fixer's explanation alone cannot clear a finding.

For a GitHub PR, run the loop from a local repository checkout. The PR number or URL identifies the exact head and base commits. The controller clones an isolated checkout, runs there, records required GitHub checks, and prints the report and result paths:

```sh
review-loop run --pr 123 --reviewer-runner github-copilot --fixer-runner codex
review-loop run --pr 123 --dry-run  # read PR metadata without cloning or model calls
```

Inspect the isolated checkout and report before any remote write. `publish` rechecks the PR head and base; its options are explicit, and `--yes` is required:

```sh
review-loop publish --result /path/to/result.json --push-fixes --post-report --yes
```

`--push-fixes` commits and pushes reviewed local changes only from a ready result. `--post-report` posts one final PR comment and can be used alone. Neither option approves or merges the PR. See the [PR workflow guide](skills/review-loop/references/pr-workflow.md). A [manual GitHub Actions template](templates/github/review-loop-pr.yml) runs the PR loop with Copilot CLI without publishing changes; it requires an organization policy that permits Copilot CLI requests from Actions.

To use an Ollama model for either role, start Ollama, install a suitable local model, and set that role's `provider: ollama` and `model: <installed-model>` in YAML. Set `runner: codex`, `runner: claude-code`, `runner: opencode`, or `runner: github-copilot` independently for each role. Copilot uses a configured `local/<installed-model>` ID. A one-off Claude Code reviewer override is `review-loop run --reviewer-runner claude-code --reviewer-provider ollama --reviewer-model <installed-model>`. The other role can use a different local model or its runner's default provider.

OpenCode is also available as `runner: opencode` for either role, including Ollama models. For example, use `review-loop run --reviewer-runner opencode --reviewer-provider ollama --reviewer-model <installed-model>`. The controller creates project-local OpenCode agent profiles on first use. They give the reviewer read access and the fixer file-edit access; both leave shell checks to the controller. Existing profiles with different content are not overwritten.

GitHub Copilot CLI is available as `runner: github-copilot` for either role. For example, run `review-loop run --reviewer-runner github-copilot --fixer-runner github-copilot`. The reviewer receives read-only tools; the fixer receives file-edit tools. Both have shell and URL tools denied, and the controller runs configured checks. Copilot CLI must be installed and authenticated. See the [live pilot record](docs/review-loop-pilot.md) for what has and has not been verified in this workspace. [Copilot CLI automation](https://docs.github.com/en/copilot/how-tos/copilot-cli/automate-copilot-cli/run-cli-programmatically)

Run `review-loop run` from a normal terminal when either role uses Claude Code. An active Claude Code session may reject nested `claude -p` calls; the controller detects that context and gives a clear error. The Claude Code plugin can still guide setup and run a loop with Codex roles from within its session.

## Cut a release

Use `release-orchestrator` to prepare a version bump, tag, GitHub release, package, or other project-defined publication. It follows the target project's release order rather than assuming every repository publishes the same way. Copy the [release guide template](skills/release-orchestrator/assets/release.md) to that project's `docs/release.md` and fill in its authoritative version files, branch, tag format, required CI, package commands, artifact names, approvals, and recovery rules. The skill reads that guide and the project's agent instructions before changing a version.

```text
Codex: Use release-orchestrator to prepare the next preview release using docs/release.md. Update the versions and notes, build the package, and report the exact tag and publication gates.
Claude Code: /mic-delivery:release-orchestrator Publish the approved v1.4.0 release using docs/release.md, then verify the remote tag, CI run, and artifact checksums.
OpenCode: @release-orchestrator Prepare the next preview release using docs/release.md. Run its required checks and report the version, artifacts, and publication gates.
GitHub Copilot CLI: Use the release-orchestrator skill to prepare the next preview release using docs/release.md. Report the version, CI evidence, and remaining publication steps.
```

Be precise about scope: **prepare** can stop before a remote publication; **publish** includes the authorized tag, release, and package steps in the guide. The result should identify the version, commit, tag, CI result, release URL and state, artifact names and hashes, and any remaining gate. The skill checks that tags do not already exist, verifies the intended source and fresh artifacts, and does not move or reuse a published tag. Deployment, store submission, data migration, and changing access policy need their own scope. For a verification-only request, use `release-evidence` below.

## Verify release evidence

Use `release-evidence` when you need to know whether a build or deployment actually corresponds to the intended commit and has passed its acceptance checks. Give it the target version or tag, environment, release runbook, and available CI, artifact, or runtime links. It starts with read-only sources and can report incomplete evidence without publishing anything.

```text
Codex: Use release-evidence to verify v1.4.0 in staging. Trace the tag to CI, the package checksum, the deployed version, and the smoke-test results. State any missing link.
Claude Code: /mic-delivery:release-evidence Check whether the production deployment is running the approved release artifact; report the evidence chain and gaps.
OpenCode: @release-evidence Verify v1.4.0 in staging. Trace source, CI, artifact, runtime version, and acceptance evidence; mark missing links untested.
GitHub Copilot CLI: Use the release-evidence skill to verify v1.4.0 in staging. Report each evidence link and whether the release is ready.
```

Its report covers **source → build/CI → artifact → runtime → acceptance**. Each applicable link gets an identifier, evidence location, and **passed**, **failed**, **blocked**, or **untested** status, followed by a decision of ready, not ready, or evidence incomplete. A green CI run or healthy endpoint alone does not prove which artifact is running. Synthetic tests, agent-run live checks, and user-reported acceptance remain distinct. Tagging, publishing, deploying, migrating, and rollback are separate actions.

## Sync documentation and handoff

Use `docs-handoff-sync` after implementation or review when the project's Help, API/design docs, roadmap, status notes, or handoff no longer match observed code and test results. Supply the changed branch or diff, test evidence, runtime state, and any decision already made. It edits only documents whose claims changed and preserves dated history.

```text
Codex: Use docs-handoff-sync after this settings change. Compare the branch diff and test results with Help, docs/architecture.md, and the roadmap; update stale claims and record what remains untested.
Claude Code: /mic-delivery:docs-handoff-sync Reconcile the release handoff with the final artifact, CI run, and live verification. Preserve previous entries and mark superseded claims.
OpenCode: @docs-handoff-sync Compare this branch and its test evidence with Help, docs/architecture.md, and the roadmap. Update claims that changed and leave unknowns explicit.
GitHub Copilot CLI: Use the docs-handoff-sync skill to reconcile the release handoff with the final artifact, CI run, and live verification. Preserve dated history.
```

Expect a concise handoff naming the documents changed, source and test evidence, whether the running app was refreshed, any data or configuration effects, and unresolved gaps. If evidence for a claim is missing, it leaves the claim unresolved rather than inventing a result. It checks links, paths, dates, and versions and keeps sensitive project details out of public docs.

## Start an application

Install `mic-starters` or the standalone `app-scaffold` skill when creating a **new** project. Tell it the product's first user journey, preferred stack, target folder, database, worker, and hosting needs. It can inspect reference projects you name for architecture patterns, while keeping their code and data private. It records implemented and deferred choices in `docs/architecture.md` and should leave one runnable vertical slice with setup and verification commands.

```text
Codex: Use app-scaffold to create a SaaS starter in ./CustomerPortal with an ASP.NET Core API, React frontend, PostgreSQL, and a worker. Make the first journey runnable locally and prepare an Azure deployment plan without provisioning resources.
Claude Code: /mic-starters:app-scaffold Create a Windows Avalonia app in ./DeskApp with one working screen and keyboard acceptance checks.
OpenCode: @app-scaffold Create a SaaS starter in ./CustomerPortal with an ASP.NET Core API, React frontend, PostgreSQL, and a worker. Make one journey runnable locally.
GitHub Copilot CLI: Use the app-scaffold skill to create a Windows Avalonia app in ./DeskApp with one working screen, setup instructions, and keyboard acceptance checks.
Codex: Use app-scaffold to create an AI workflow app with typed job state, a worker, explicit tool permissions, and a human approval point. Show what is still a stub.
```

The bundled local starter generator supports common web combinations without cloud access:

```sh
python skills/app-scaffold/scripts/scaffold.py MyApp ./MyApp --type web --database postgres
python skills/app-scaffold/scripts/scaffold.py MySaaS ./MySaaS --type saas --database sqlserver --worker
python skills/app-scaffold/scripts/scaffold.py MyAgent ./MyAgent --type agent-workflow --worker
```

The generator creates a new folder and refuses to overwrite one. `--type` accepts `web`, `saas`, or `agent-workflow`; `--database` accepts `none`, `postgres`, or `sqlserver`; `--worker` adds a local .NET worker. Use the skill for Windows desktop: it follows the [Avalonia guidance](skills/app-scaffold/references/desktop.md) rather than treating `windows` as a generator flag. The generated web starter needs .NET 10 to build the API and worker and Node.js/npm for the React frontend.

The generator records the database choice but does not invent a domain schema or migrations. The skill adds those when the project requires real persistence. Azure topology, identity, tenant isolation, billing, durable queues, and model integration need explicit design and implementation. A deployment plan or generated skeleton does not prove a production-ready or deployed service; the skill reports which components were actually built and exercised.

## Validate

```sh
gh skill publish --dry-run
```

The dry run checks Agent Skills structure. For any agent, also review a QA report to confirm that synthetic checks are not presented as live acceptance and blocked or untested checks are not reported as passed.

## License

MIT. See [LICENSE](LICENSE).
