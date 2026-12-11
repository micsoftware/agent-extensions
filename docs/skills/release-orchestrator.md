# Release orchestrator

Use `release-orchestrator` to prepare or publish a project-defined release: version changes, tests, packages, Git tag, release notes, and distribution artifacts. It follows the project's release order rather than assuming all repositories use the same workflow.

## Before you ask

Fill the project's `docs/release.md` with its authoritative version files, release branch, tag format, required CI, build and package commands, artifact names, publication channels, approvals, and recovery rules. Start from the [release guide template](../../skills/release-orchestrator/assets/release.md). The skill reads this guide and the project's agent instructions before changing a version.

## Ask your agent

| Agent | Example request |
| --- | --- |
| Codex | `Use $release-orchestrator to prepare the next preview release using docs/release.md. Update versions and notes, build the package, and report the exact tag and publication gates.` |
| Claude Code plugin | `/mic-delivery:release-orchestrator Publish the approved v1.4.0 release using docs/release.md. Verify the remote tag, CI run, and artifact checksums.` |
| OpenCode standalone skill | `@release-orchestrator Prepare the next preview release using docs/release.md. Run required checks and report the version, artifacts, and publication gates.` |
| GitHub Copilot CLI standalone skill | `Use the release-orchestrator skill to prepare the next preview release using docs/release.md. Report the version, CI evidence, and remaining publication steps.` |

For a standalone Claude Code skill, start with `/release-orchestrator`. Say **prepare** when you want a reviewable result before publication; say **publish** when the requested release includes the authorized tag and channels.

## Read the result

The handoff should identify the version, commit, tag, CI result, release URL and state, artifact names and hashes, and any remaining gate. A published tag is not moved or reused to correct a release. Deployment, store submission, data migration, and access-policy changes require their own scope. For read-only verification, use [release-evidence](release-evidence.md). See the [skill instructions](../../skills/release-orchestrator/SKILL.md).
