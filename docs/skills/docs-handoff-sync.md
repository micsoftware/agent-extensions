# Documentation and handoff sync

Use `docs-handoff-sync` after implementation, review, or release when Help, architecture or API docs, roadmaps, trackers, or handoff notes no longer reflect verified work. Supply the changed branch or diff, tests, runtime evidence, and decisions already made.

## Ask your agent

| Agent | Example request |
| --- | --- |
| Codex | `Use $docs-handoff-sync after this settings change. Compare the branch diff and test results with Help, docs/architecture.md, and the roadmap. Update stale claims and record what remains untested.` |
| Claude Code plugin | `/mic-delivery:docs-handoff-sync Reconcile the release handoff with the final artifact, CI run, and live verification. Preserve previous entries and mark superseded claims.` |
| OpenCode standalone skill | `@docs-handoff-sync Compare this branch and its test evidence with Help, docs/architecture.md, and the roadmap. Update claims that changed and leave unknowns explicit.` |
| GitHub Copilot CLI standalone skill | `Use the docs-handoff-sync skill to reconcile the release handoff with the final artifact, CI run, and live verification. Preserve dated history.` |

For a standalone Claude Code skill, start with `/docs-handoff-sync`.

## Read the result

The handoff should name documents changed, source and test evidence, whether the running app was refreshed, data or configuration effects, and unresolved gaps. The skill edits only documents whose claims changed, preserves dated history, and marks superseded conclusions. If evidence for a claim is missing, it leaves that claim unresolved. It checks links, paths, dates, and versions, and keeps sensitive details out of public docs. See the [skill instructions](../../skills/docs-handoff-sync/SKILL.md).
