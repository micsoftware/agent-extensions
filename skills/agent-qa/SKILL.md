---
name: agent-qa
description: Run and report project quality checks across tests and browser workflows, including permissions, accessibility, responsive layouts, and data preservation. Use for QA, exploratory testing, bug verification, or acceptance checks in a project with a docs/qa.md guide.
license: MIT
---

# Project QA

Read the target project's `docs/qa.md` **before running tests or opening its app for QA**. Treat that guide and the user's instructions as the source for project commands, environments, roles, fixtures, and preservation rules. If the guide is absent or lacks a necessary permission or data rule, inspect the repository for facts and establish the missing rule before the affected check. Do not turn an unknown into implicit authorization.

## Select checks

- Identify the changed behavior or user journey, then choose checks that can expose a meaningful regression: focused automated tests, relevant integration checks, and browser journeys where applicable. Run broader suites when the change or project guide calls for them.
- For each browser journey, cover the roles and permission boundaries relevant to that journey. Include denied access and recovery behavior when those are part of the feature. Do not bypass a role or approval gate to make a test pass.
- Check keyboard operation, focus order, labels and error feedback, and observable contrast or screen reader semantics where relevant. Check representative desktop and narrow viewports and any project-defined theme or device states. Record the exact viewport and role used.
- Use disposable fixtures or synthetic data when possible. Follow the project guide for test setup and cleanup. Before any live data write, send, grant, migration, or destructive operation, verify that the user authorized that action and that the guide permits it. A QA request alone does not authorize these effects.

## Browser workflow

When `agent-browser` is available for browser QA, load its installed `core` instructions before using it; load `dogfood` for exploratory testing. Use observed page state and stable element references, capture console/network failures when relevant, and keep a reproducible record of the tested route and interaction. If it is unavailable, use another authorized browser tool and state which tool was used. A synthetic harness can verify UI behavior but cannot establish live service, credential, or provider acceptance.

## Evidence and result

Report each selected check with one of these statuses:

| Status | Meaning |
| --- | --- |
| **passed** | The stated assertion was observed in the specified environment. |
| **failed** | The assertion was run and the observed result contradicted it. |
| **blocked** | A prerequisite prevented the check from running or reaching its assertion. Name the blocker and needed next step. |
| **untested** | The check was in scope but was not run. State why and what remains unknown. |

For each result, include the environment, role, data type (**synthetic** or **live**), exact command or browser steps, observed outcome, and an evidence location or concise output. Keep a failure distinct from a blocked check; do not call a blocked or untested check passed. Label live verification narrowly: read-only viewing of a live UI does not verify a write, external provider call, or permission grant that was not exercised. Summarize coverage gaps and any protected-data effects separately.

If the user's requested QA conflicts with a project preservation rule, stop the affected operation, report it as blocked, and explain the exact authorization or safe fixture needed. Continue independent safe checks.
