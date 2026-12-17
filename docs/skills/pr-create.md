# Create a pull request

Use `pr-create` to create or update a pull request on GitHub or Azure DevOps. It drafts the title and body from the branch diff, applies the labels or PR tags and other metadata you name, then reads the PR back to verify what was saved. Use [`pr-description`](pr-description.md) when you want text only.

## Ask your agent

| Agent | Example request |
| --- | --- |
| Codex | `Use $pr-create to create a draft PR from this branch into main. Include the ticket, tests, risks, and remaining verification. Add labels feature and needs-qa, request review from @teammate, and verify the saved PR.` |
| Claude Code plugin | `/mic-delivery:pr-create Create a PR for this branch against main. Use the project PR template, add the requested reviewers, and report its URL and metadata.` |
| OpenCode standalone skill | `@pr-create Create a PR from this branch against main. Add the repository's established labels and link the supplied work item. Verify the resulting PR.` |
| GitHub Copilot CLI standalone skill | `Use the pr-create skill to create a draft PR for this branch, with verified tests, risks, labels, and reviewers.` |

For a standalone Claude Code skill, start with `/pr-create`. The skill first checks the remote and current branch, then uses the appropriate host. It checks for an existing PR with the same head and base to avoid duplicates. Supply exact label or tag names, reviewer identities, and ticket or work item IDs when they are not available from project conventions. Ask for a draft PR if you do not want it marked ready for review.

## Azure DevOps PR tags

Azure DevOps calls PR tags **labels** in its CLI and API. For example, ask: `Use $pr-create to create a draft PR in Azure Repos from this branch to main. Add PR tags "Feature" and "Needs QA", link work item 1234, and request review from the specified team.` The work item link and PR tags are separate. The skill will not modify tags on the work item.

On Azure DevOps Services, `az repos pr create` supports `--labels` and `--work-items`; see the [Azure Repos CLI reference](https://learn.microsoft.com/en-us/cli/azure/repos/pr?view=azure-cli-latest). To add labels to an existing PR, use the [PR Labels API](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pull-request-labels/create?view=azure-devops-rest-7.1) or Azure Repos UI because `az repos pr update` does not have a labels option. Azure DevOps Server needs an available browser or API workflow because the Azure DevOps CLI is not supported there.

## What it reports

The result includes the PR URL and ID, title, source and target branches, draft state, saved labels or tags, requested reviewers, linked work items, and any metadata it could not apply. It separates passed CI from pending or untested checks. It never merges the PR as part of creation.

Published v0.9.0 installers and the `mic-delivery` 0.3.0 plugin do not include this skill. From a local checkout, install it with `python installer/python/mic_agent_extensions.py install --source . --skill pr-create --scope project --agent codex --yes`. After merge, you can install it from `main` with a published installer and `--ref main` until the next tagged release.
