---
name: agent-qa
description: Run and report project quality checks across automated tests, web apps, and native desktop apps, including permissions, accessibility, layouts, and data preservation. Use for QA, exploratory testing, bug verification, or acceptance checks; create a project QA guide when absent.
license: MIT
---

# Project QA

If the target project lacks `docs/qa.md`, create it from this collection's `templates/docs/qa.md` when available. Otherwise create the same sections: test commands, environments and URLs, roles and permissions, fixtures and cleanup, data preservation, browser coverage, desktop coverage, and reporting. Fill only facts verified from project files or the user; mark the rest `TBD`. Then read the project's `docs/qa.md` **before running tests or opening its web or desktop app for QA**. Treat that guide and the user's instructions as the source for project commands, environments, roles, fixtures, and preservation rules. If it lacks a necessary permission or data rule, inspect the repository for facts and establish the missing rule before the affected check. Do not turn an unknown into implicit authorization.

## Select checks

- Identify the changed behavior or user journey, then choose checks that can expose a meaningful regression: focused automated tests, relevant integration checks, and web or desktop UI journeys where applicable. Run broader suites when the change or project guide calls for them.
- For each UI journey, cover the roles and permission boundaries relevant to that journey. Include denied access and recovery behavior when those are part of the feature. Do not bypass a role or approval gate to make a test pass.
- Check keyboard operation, focus order, labels and error feedback, and observable contrast or screen reader semantics where relevant. Check representative window or viewport sizes and any project-defined theme, display scaling, or device states. Record the exact setup and role used.
- Use disposable fixtures or synthetic data when possible. Follow the project guide for test setup and cleanup. Before any live data write, external send, permission grant, migration, system-wide installation or setting change, or destructive operation, verify that the user authorized that action and that the guide permits it. A QA request alone does not authorize changes to real data or shared system state.

## UI tools

Choose an available, authorized tool that can observe and control the target UI and capture evidence. Follow that tool's own instructions. No particular browser or computer-use tool is required by this skill.

- **Web:** Use any suitable browser tool. If using `agent-browser`, load its installed `core` instructions first and `dogfood` for exploratory testing. Record the route and interactions, and inspect relevant console or network failures. A synthetic harness can verify UI behavior but cannot establish live service, credential, or provider acceptance.
- **Desktop:** Use an authorized computer-use or UI automation tool for the target operating system. A browser tool is suitable for an Electron app only when it can actually control the relevant app UI; it does not establish coverage of native dialogs or other desktop windows. Identify the application build, OS, window, role, and fixture before interaction. Check relevant launch, navigation, dialogs, keyboard/focus, resize or scaling, error, and recovery behavior. Capture screenshots or accessibility/UI state plus steps sufficient to reproduce findings.

If no authorized tool can reach a selected UI check, report that check as **blocked** and continue independent automated or non-UI checks. Do not claim desktop coverage from web-only tests.

## Evidence and result

Report each selected check with one of these statuses:

| Status | Meaning |
| --- | --- |
| **passed** | The stated assertion was observed in the specified environment. |
| **failed** | The assertion was run and the observed result contradicted it. |
| **blocked** | A prerequisite prevented the check from running or reaching its assertion. Name the blocker and needed next step. |
| **untested** | The check was in scope but was not run. State why and what remains unknown. |

For each result, include the environment, app/build or URL, role, data type (**synthetic** or **live**), tool, exact command or UI steps, observed outcome, and an evidence location or concise output. Keep a failure distinct from a blocked check; do not call a blocked or untested check passed. Label live verification narrowly: read-only viewing of a live UI does not verify a write, external provider call, or permission grant that was not exercised. Summarize coverage gaps and any protected-data or system effects separately.

If the user's requested QA conflicts with a project preservation rule, stop the affected operation, report it as blocked, and explain the exact authorization or safe fixture needed. Continue independent safe checks.
