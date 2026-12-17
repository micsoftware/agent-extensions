---
name: pr-create
description: Create or update a GitHub or Azure DevOps pull request with an evidence-based title and description, labels or PR tags, reviewers, and linked work items when requested.
license: MIT
---

# Create a pull request

Use this skill when the user asks to create a PR, or to update its title, description, labels, reviewers, or linked work items. If the user wants only a draft of the text, use `pr-description` instead. Read the project's agent instructions, PR template, contribution guide, and repository conventions first.

Identify the hosting service from the repository remote or the user's link. Check the source branch, target branch, merge-base diff, commits, working tree, remote tracking state, and whether an open PR already exists for that source and target. Do not create a duplicate PR. Include only changes pushed to the PR branch in the body; call out uncommitted or unpushed changes separately. If the branch needs pushing to create the requested PR, inspect the destination and push that branch. Do not force-push, merge, enable auto-complete, or bypass policies as a side effect.

Draft a concise title and body from verified changes. Use `pr-description` when available for its evidence and optional character-budget rules. Include tests actually run, risks, remaining verification, and known issue or story links. Preserve required PR-template headings. Do not invent test results, ticket links, reviewers, tags, or labels.

Choose metadata from the user's request and repository conventions. Treat labels or tags, required and optional reviewers, assignees, milestones, draft state, and linked work items as distinct fields. Check the intended title, base and head, body, and metadata before creating or changing the PR. Omit unknown optional metadata and mark missing required information. If a requested label or reviewer cannot be resolved, report it rather than silently dropping it.

## GitHub

Use an available GitHub connector or `gh`. `gh pr create` supports title, body, base, head, draft, labels, reviewers, assignees, milestones, and projects; check the installed CLI's help before using an option. For multiline bodies, write the exact text to a temporary file and pass `--body-file`. Verify the created PR's URL, head/base, title, body, requested labels, and other requested metadata. For an existing PR, inspect its current content and preserve manually written sections when updating it.

## Azure DevOps

Use an available Azure DevOps connector, `az repos pr`, or its REST API. On Azure Repos, PR **tags** are also called **labels**. They are attached to a PR; linked Azure Boards work items and their own tags are separate changes. PR label names share the organization's or collection's tag-name pool with work item tags, so use exact requested or established names and avoid inventing new categories.

For Azure DevOps Services, `az repos pr create` accepts `--title`, `--description`, `--source-branch`, `--target-branch`, `--draft`, `--labels`, required or optional reviewers, and `--work-items`. Pass a multiline description as one argument from a file or variable, and quote label names containing spaces. The Azure DevOps CLI is not supported for Azure DevOps Server; use its available browser or API workflow there. When updating an existing PR, `az repos pr update` does not expose `--labels`; add a PR label with the [Pull Request Labels API](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pull-request-labels/create?view=azure-devops-rest-7.1) or the Azure Repos UI. Do not change a work item's tags to label a PR.

After creation or update, read back the PR and report its URL and ID, actual title, base/head, draft state, labels or PR tags, reviewers, linked work items, and any metadata that remained blocked. Distinguish observed CI from pending or untested checks. Creating a PR does not imply it is ready to merge.
