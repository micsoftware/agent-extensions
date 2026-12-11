# Release evidence

Use `release-evidence` to verify that an intended source commit produced the expected build and artifact, that the intended artifact is running, and that acceptance checks have evidence. It can report missing links without publishing or changing a deployment.

## Ask your agent

Give it the tag or version, target environment, project release runbook, and available CI, artifact, runtime, or acceptance links.

| Agent | Example request |
| --- | --- |
| Codex | `Use $release-evidence to verify v1.4.0 in staging. Trace the tag to CI, package checksum, deployed version, and smoke tests. State any missing link.` |
| Claude Code plugin | `/mic-delivery:release-evidence Check whether production runs the approved release artifact. Report the evidence chain and gaps.` |
| OpenCode standalone skill | `@release-evidence Verify v1.4.0 in staging. Trace source, CI, artifact, runtime version, and acceptance evidence; mark missing links untested.` |
| GitHub Copilot CLI standalone skill | `Use the release-evidence skill to verify v1.4.0 in staging. Report each evidence link and whether the release is ready.` |

For a standalone Claude Code skill, start with `/release-evidence`.

## Read the result

The chain is **source → build and CI → artifact → runtime → acceptance**. Each applicable link gets an identifier, evidence location, and **passed**, **failed**, **blocked**, or **untested** status. The decision is ready, not ready, or evidence incomplete, with the exact remaining gate. Synthetic tests, agent-run live checks, and user-reported acceptance remain distinct. A healthy endpoint does not prove the intended artifact is running; a green build does not prove deployment.

Tagging, publishing, deploying, migration, and rollback are separate actions. See the [skill instructions](../../skills/release-evidence/SKILL.md).
