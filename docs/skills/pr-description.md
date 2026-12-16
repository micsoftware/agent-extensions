# PR description

Use `pr-description` when you want a ready-to-paste pull request body based on the actual branch diff. It drafts text; it updates a GitHub PR only when you ask it to.

## Ask your agent

| Agent | Example request |
| --- | --- |
| Codex | `Use $pr-description to draft a PR description for this branch against main. Include the ticket link, changes, tests run, risks, and remaining verification. Use a before/after table for version changes. Professional tone, no emoji, maximum 3,000 characters.` |
| Claude Code plugin | `/mic-delivery:pr-description Draft a PR body for this branch against main. Use casual tone with a few emoji, include the story link and test evidence, and stay within a 2,000-character maximum.` |
| OpenCode standalone skill | `@pr-description Draft a PR description from this branch against main. Compare old and new behavior in a table; list tests and open verification.` |
| GitHub Copilot CLI standalone skill | `Use the pr-description skill to draft the PR body for this branch against main. Include ticket, scope, tests, risks, and references.` |

For a standalone Claude Code skill, start with `/pr-description`. Supply the ticket or story URL if it is not discoverable from the branch, commits, or project files. You can independently choose `professional` or `casual` tone, `emoji` or `no emoji`, a table, and a maximum character count. Professional text without emoji is the default.

## What the draft contains

The skill reads the branch's merge-base diff and relevant project instructions. It suggests a title and covers the reason for the change, key changes, verified tests and CI, risks, remaining checks, and relevant references. It adds migration, rollout, rollback, screenshots, or security notes when the change calls for them. It keeps required headings from a project PR template.

Tables are optional. They work well for several old/new mappings such as version changes, behavior changes, configuration keys, or API fields. Each row must come from the inspected source. The skill marks an unknown required ticket or check for the author instead of inventing it. Uncommitted work is excluded from the PR draft and called out separately.

When you set a maximum of `N` characters, the body must be **at most `N - 50`** characters. The bundled checker counts Markdown, whitespace, and emoji conservatively as UTF-16 code units:

```sh
python skills/pr-description/scripts/check_length.py --max-characters 3000 pr-body.md
```

The checker prints the body length and budget and fails if the draft is too long. A maximum of 50 or less cannot leave the required reserve. The character count covers the PR body, not the suggested title or the agent's note about the draft.

For a skill on the current repository `main` before its next release, install it with the [source install command](../install.md#install-the-pr-description-skill-from-main). The pinned v0.8.4 tag does not include this skill.
