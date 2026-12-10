# Release guide

Replace every bracketed prompt with verified project facts. Keep this file in the target project's `docs/release.md`.

## Scope and version policy

- Release channels: [preview, stable, installer, container, store, etc.]
- Source branch and remote: [branch, remote]
- Version policy and authoritative version file(s): [SemVer or project policy; paths]
- Tag format: [for example `v1.2.3` or `production-v1.2.3`]
- Changelog or release notes source: [path and format]
- Existing tag/release policy: [how to handle conflicts; never silently move published tags]

## Build and gates

- Required test/build commands: [exact commands]
- Package commands and clean/versioned staging: [exact commands, output paths]
- Required CI workflows and expected trigger: [push, tag, manual]
- Artifact names, checksums/signing, and retention: [exact rules]
- Manual QA, platform, accessibility, installer, or store checks: [scope and evidence]

## Publish and verify

- Commit/tag/push order: [exact project sequence]
- Release host and draft/publish policy: [GitHub, registry, store, etc.]
- Deployment or migration: [separate authorization and commands, if applicable]
- Verification: [remote tag, commit SHA, CI run, release URL, artifacts, runtime]
- Rollback or recovery: [what can be reverted; how to handle an immutable published tag]
- Required approvals or protected branches: [roles and gates]
