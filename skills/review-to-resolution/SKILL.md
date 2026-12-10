---
name: review-to-resolution
description: Resolve a supplied code or product review by checking each finding against current source, reproducing confirmed defects, making bounded fixes, and recording verification. Use for review rounds or issue lists that need implementation, not for an open-ended review with no findings yet.
license: MIT
---

# Review to resolution

Read the current branch state, applicable project instructions, the supplied findings, and the relevant code and tests. Preserve unrelated work. Treat a reviewer's proposed cause or fix as a hypothesis until the current implementation and evidence support it.

For each finding:

1. Identify the exact claimed behavior, affected path, and expected outcome. Mark duplicates and findings already superseded by later work.
2. Reproduce or inspect the current behavior with the narrowest meaningful check. Distinguish a confirmed defect from an unproven claim, a question needing a product decision, and a finding that no longer applies. Do not invent a failure to justify a change.
3. Fix confirmed defects at the relevant boundary. Add a regression check when it verifies behavior that failed, especially for permissions, state transitions, data preservation, and recovery. Keep tests and code consistent with existing contracts.
4. Run focused checks and any broader required project gate. If the change affects a running application, identify separately whether source, build, and runtime were each verified; do not imply deployment from a passing source test.

Report a compact finding ledger: finding ID, disposition, code change or reason for no change, verification result and evidence, and remaining risk or decision. Use **fixed**, **already resolved**, **not reproduced**, **blocked**, or **requires decision** as dispositions; use **passed**, **failed**, **blocked**, or **untested** for checks. Keep synthetic evidence distinct from live acceptance. Update the project's existing review log or tracker when its instructions require it, without erasing earlier evidence or unrelated entries.

Do not replay real provider actions, data imports, grants, sends, or deployments merely to reproduce a finding. Use fixtures or read-only evidence unless the user and project rules authorize the live action.
