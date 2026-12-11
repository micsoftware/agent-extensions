# Review to resolution

Use `review-to-resolution` when you already have review findings, an issue list, or a product finding to resolve. Give the agent the findings, the branch, and any reproduction steps. For a fresh review that should repeatedly alternate reviewer and fixer, use [review-loop](review-loop.md).

## Ask your agent

| Agent | Example request |
| --- | --- |
| Codex | `Use $review-to-resolution on findings R1-R4 in docs/review.md. Check each against this branch, fix confirmed defects, run relevant tests, and return a finding ledger.` |
| Claude Code plugin | `/mic-quality:review-to-resolution Resolve the review comments on this branch. Preserve unrelated work and report findings needing a product decision.` |
| OpenCode standalone skill | `@review-to-resolution Resolve findings R1-R4 in docs/review.md. Verify each finding and report fixes, checks, and open decisions.` |
| GitHub Copilot CLI standalone skill | `Use the review-to-resolution skill on findings R1-R4 in docs/review.md. Verify each finding before editing and return a ledger with test evidence.` |

For a standalone Claude Code skill, start with `/review-to-resolution`.

## Read the result

The agent checks current source before accepting a reviewer's proposed cause, reproduces where practical, makes bounded fixes, and runs relevant checks. Its ledger marks each finding **fixed**, **already resolved**, **not reproduced**, **blocked**, or **requires decision**. Check results are **passed**, **failed**, **blocked**, or **untested**, with evidence and a synthetic or live label. Source fixes, built artifacts, running apps, and live acceptance are separate claims.

The skill does not replay provider calls, imports, grants, sends, or deployments merely to reproduce a finding. See the [skill instructions](../../skills/review-to-resolution/SKILL.md).
