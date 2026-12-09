# Project QA guide

Fill this guide with verified project facts before running QA. Keep credentials and real personal data out of this file.

## Test commands

| Check | Command | Working directory | Prerequisites |
| --- | --- | --- | --- |
| Unit tests | TBD | TBD | TBD |
| Integration tests | TBD | TBD | TBD |
| Build or static checks | TBD | TBD | TBD |

## Environments and URLs

| Environment | Base URL or launch command | Synthetic or live | Allowed QA actions |
| --- | --- | --- | --- |
| Local | TBD | TBD | TBD |
| Shared test | TBD | TBD | TBD |

State how a tester identifies the build under test and where logs or browser evidence should be stored.

## Roles and permissions

| Role | How to obtain safe test access | Journeys to verify | Actions requiring separate approval |
| --- | --- | --- | --- |
| Standard user | TBD | TBD | TBD |
| Administrator | TBD | TBD | TBD |

List any external service, email, payment, permission grant, or production action that QA must not trigger without explicit authorization.

## Fixtures and cleanup

Describe synthetic accounts, seeded records, disposable databases, fixture reset commands, and cleanup ownership. Identify data that must never be altered by tests.

## Data preservation

List protected data and configuration, the baseline or backup needed before a permitted live operation, and the verification method afterward. State whether read-only live checks are allowed. If a rule is unknown, mark the affected check blocked until it is established.

## Browser coverage

List key journeys, required roles, supported viewports or devices, themes, accessibility expectations, and any known environment limitations. Distinguish synthetic UI coverage from live service or provider acceptance.

## Reporting

Use **passed**, **failed**, **blocked**, or **untested** for each check. Include environment, role, synthetic or live data, command or browser steps, observed outcome, and evidence location. Summarize coverage gaps and any protected-data effects.
