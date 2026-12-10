---
name: docs-handoff-sync
description: Reconcile project documentation and handoff notes with completed code, tests, runtime state, and decisions. Use after a change or review when Help, design docs, roadmap, trackers, or agent notes need updating; not for drafting a new feature plan from scratch.
license: MIT
---

# Documentation and handoff sync

Read the project's documentation conventions and the current source diff, test results, runtime evidence, and outstanding decisions. Identify which existing documents are affected before editing. Use observed evidence as the source of truth; ask for a missing product decision instead of writing one into the record.

Update only documents whose claims changed. Keep user-facing Help aligned with the actual UI and behavior, design or API references aligned with implemented contracts, and roadmap or tracker entries aligned with status and next actions. Preserve prior dated evidence and mark superseded conclusions clearly; do not silently rewrite history. Keep project-specific sensitive evidence and credentials out of public documentation.

In the handoff, state what changed, what was tested and where, whether the running application was refreshed, what data or configuration changed, and what remains blocked or untested. Distinguish source-only verification, synthetic UI checks, live read-only checks, and live acceptance. Link to existing evidence artifacts rather than copying large logs into prose. If a required document cannot be updated safely because evidence is missing, name the gap and leave that claim unresolved.

Check links, paths, dates, version numbers, and any project-required documentation tests. Avoid broad wording cleanup unrelated to the task.
