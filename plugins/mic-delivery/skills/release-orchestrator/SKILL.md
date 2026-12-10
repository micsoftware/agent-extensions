---
name: release-orchestrator
description: Prepare and execute a project release, including version changes, Git tag, CI, release notes, and published artifacts. Use when asked to cut or publish a release; use release-evidence for a verification-only request.
license: MIT
---

# Release orchestrator

Read the project's agent instructions and `docs/release.md` before changing a version or creating a tag. The guide defines the release branch, version sources, tag format, build commands, artifacts, channels, and publication gates. If it is absent, inspect the repository and existing releases to establish these facts; resolve material ambiguity before an irreversible step. The [project guide template](assets/release.md) can be copied into a target project. Use the [CueMind pattern](references/cuemind-pattern.md) only when working on CueMind or a project that explicitly follows it.

## Prepare

1. Establish the requested release scope and authorization: version bump only, local package, draft release, published release, deployment, or store submission. A request to cut/publish a release authorizes its routine steps; it does not authorize unrelated deployment, data migration, or changing access policy.
2. Read current branch, working tree, remote, latest reachable tags and releases, version files, changelog, and project release guide. Preserve unrelated work. Determine the next version from project policy and the actual changes; never infer a patch bump solely from the previous tag. Check that the proposed tag and release do not already exist locally or remotely.
3. Update every project-defined version source and release note. Keep application, installer, package, documentation, and artifact names consistent. Avoid broad search-and-replace of version-looking text. Record any compatibility or migration implications.
4. Run required tests, build, packaging, and smoke checks. Use fresh versioned staging when the project requires it, and check generated artifact identities and hashes. Do not use stale binaries from a prior build. Record failures and stop before tagging if a required gate fails.

## Publish

Follow the project's release order. Some workflows build from a commit before tagging; others build in CI from the pushed tag. In either case, verify the intended commit and artifact provenance before publishing a release.

- Commit only intended version/release files, inspect the commit, and push to the approved branch when authorized.
- Create the exact project-formatted tag on that commit and push it once. Recheck the remote after any ambiguous push result. Never move, delete, or reuse a published tag to repair a release; stop and report the discrepancy.
- Watch required CI for the tagged commit. If CI creates artifacts, download or identify the exact successful run. Create a draft release if the project uses one, attach only verified artifacts, add concise release notes and checksums when required, then publish according to the requested scope.
- Verify the remote tag, release URL/state, commit SHA, artifact names and hashes, and any channel or deployment result. Use `release-evidence` for the full post-release chain when installed and applicable. Distinguish a released package from a deployed or accepted runtime.

Report the version, commit, tag, release URL and state, checks run, artifact identities, and any **passed**, **failed**, **blocked**, or **untested** gate. If stopped, state exactly what is prepared and the next safe step. Do not claim publication from a local tag or a successful command with an unverified remote result.
