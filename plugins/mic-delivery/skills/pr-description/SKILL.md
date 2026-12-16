---
name: pr-description
description: Draft or update an evidence-based pull request description from a branch diff, with optional comparison tables, tone, emoji, and a strict character budget. Use when asked for a PR body or title; do not run a review or publish a PR unless requested.
license: MIT
---

# PR description

Draft a PR body that lets a reviewer understand the change, its verification, and what still needs attention. Use `main` as the base unless the user names another branch or the existing PR targets a different base. Read the project's agent instructions and any PR template or contribution guide before drafting. For an open PR, use its actual head and base; if local and remote refs differ, say which source the draft covers.

Inspect the merge-base diff (including renamed files), relevant commits, and any user-provided task or review evidence. Include only committed changes that would appear in the PR. If working-tree changes are excluded, mention that outside the proposed body. Do not infer a passing test from an added test file, a CI configuration, or a model's claim. Record commands, outcomes, and environment only when observed in output or trustworthy run evidence; otherwise mark the check untested.

Write a concise summary of why the change exists and what it does. Include relevant implementation details, user-facing behavior, and before/after or old/new facts. Add a Markdown comparison table only when the user requests one or several concrete mappings make the change easier to scan. Keep cells short; verify both sides of every row. For version changes, identify the component and old and new versions. Do not make a table for a single fact merely to fill a format.

Cover these PR concerns where applicable: linked ticket, task, story, or issue; acceptance criteria or scope; tests and CI; breaking changes; data or configuration migration; deployment or rollback steps; permissions and security effects; screenshots or recordings for UI changes; risks and remaining verification. Use a `References` section for verified links to issues, designs, related PRs, or documentation. Preserve an existing PR template's required headings. Never invent links, ticket IDs, test results, or a claim that risk is zero. If a required field is unknown, mark it clearly for the author to fill in; omit optional empty sections.

Default to professional language without emoji. If the user asks for casual tone, use plain conversational wording; add restrained emoji only when requested. Treat tone and emoji as independent options. Keep facts, severity, and verification status the same in every style.

If a maximum character count is supplied, reserve **at least 50 characters** below it: the PR body must measure no more than `max - 50`. Count the final body, including Markdown and whitespace, with `scripts/check_length.py --max-characters N BODY.md`. The script uses UTF-16 code units, conservatively counting emoji and Windows line endings. Revise complete sentences and sections until it passes; never truncate mid-sentence or drop an unresolved risk to fit. If `max <= 50`, or essential facts cannot fit inside the budget, explain the conflict and request a larger limit. Report the measured body length outside the PR body.

Return a suggested title and the ready-to-paste body. Drafting does not create or update a PR. If the user asks to write to an existing PR, preserve manually written content and verify the target PR before updating it. Do not push, merge, approve, or post comments as a side effect of drafting.
