# Organization plugin rollout

The source repository is `https://github.com/micsoftware/agent-extensions`. It contains three plugins: `mic-quality`, `mic-delivery`, and `mic-starters`. `mic-delivery` includes `release-orchestrator` for version changes, tags, and publication, plus `release-evidence`, `docs-handoff-sync`, `pr-description`, and `pr-create`. Their canonical skill sources are in root `skills/`; run `python scripts/build_plugins.py --check` before release. The Codex and Claude Code marketplaces are `.agents/plugins/marketplace.json` and `.claude-plugin/marketplace.json`.

## ChatGPT and Codex workspace

A workspace admin with a GitHub account that can read this repository can open **Admin → Plugins → Add → Import marketplace**. Enter the repository URL `https://github.com/micsoftware/agent-extensions`, leave Path empty, and choose the intended branch or release tag. Review the three imported entries and make only the approved plugins available to the intended workspace roles. New entries are configured as **Available**, so importing the catalog does not automatically install them for everyone. Check the import report for entry-level errors. Use **Sync now** after a reviewed release; otherwise new marketplaces sync daily. [OpenAI admin guide](https://learn.chatgpt.com/docs/enterprise/plugin-management).

These coding plugins declare `requires_local_executor`. Repository tests, local scripts, native desktop checks, and builds require a supported local execution surface and project permissions. The plugins contain no MCP server and grant no credentials or access to an external system.

## Claude Code organization

Host the GitHub repository as the Claude Code marketplace. An administrator can distribute managed settings with an approved marketplace and selected enabled plugins. Start with a small pilot group, then expand the policy after confirming installation and skill invocation. Example managed settings for the quality pilot:

```json
{
  "extraKnownMarketplaces": {
    "micsoftware": {
      "source": { "source": "github", "repo": "micsoftware/agent-extensions" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": {
    "mic-quality@micsoftware": true
  }
}
```

Add `mic-delivery@micsoftware` and `mic-starters@micsoftware` to `enabledPlugins` when those packages are approved for the same group. If the organization restricts marketplace sources with `strictKnownMarketplaces`, include this repository in its allowlist. [Claude organization guide](https://code.claude.com/docs/en/plugins/org).

## Local verification

Without organization admin settings, a developer can test the published catalog:

```sh
codex plugin marketplace add micsoftware/agent-extensions
codex plugin add mic-quality@micsoftware
codex plugin list --marketplace micsoftware

claude plugin marketplace add micsoftware/agent-extensions
claude plugin install mic-quality@micsoftware
claude plugin details mic-quality@micsoftware
```

Run one QA request in a project; the skill should create `docs/qa.md` from the template when it is absent. Confirm that the report distinguishes synthetic and live checks and does not present blocked or untested checks as passed. In a disposable local branch, invoke `review-loop run --dry-run` to verify configuration, then run a bounded reviewer/fixer pilot with known safe checks. Confirm that `mic-quality` lists `agent-qa`, `review-to-resolution`, and `review-loop`; verify their packaged scripts and references are present. For the other packages, verify that Claude lists five skills in the source `mic-delivery` plugin and one in `mic-starters`. Draft a PR body with `pr-description` and check that a requested character cap leaves 50 characters of headroom. Pilot `pr-create` against a disposable GitHub or Azure DevOps PR and verify saved labels or tags. Published v0.9.0 still has four `mic-delivery` skills. Local installation does not establish workspace-wide distribution.

For OpenCode, install the desired `SKILL.md` folder under `~/.agents/skills/` or `.agents/skills/` and test `@review-loop` discovery. The controller accepts `runner: opencode`; a local OpenCode/Ollama reviewer/fixer pilot passed on a disposable calculator fixture. Repeat with each pilot team's chosen model and safe project checks before broader rollout. See [the pilot record](review-loop-pilot.md).
