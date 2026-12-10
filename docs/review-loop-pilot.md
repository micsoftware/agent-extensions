# Review-loop live pilot — 2026-12-10

The pilot used a disposable local Git repository with a deliberately failing `add(2, 3)` unit test. No GitHub PR was changed.

| Runner | Observed result | Verification |
| --- | --- | --- |
| Codex | The child CLI could not inspect the project through its local command runtime. A first run exposed that a valid empty finding list could mask an incomplete review. The controller now requires `review_status: complete` or `blocked`, supplies the diff and QA guide in the prompt, and records this case as **blocked**. | Live runner attempt; no completed review or fix. |
| Claude Code | The reviewer stopped with `Failed to authenticate: OAuth session expired and could not be refreshed`. | Live runner attempt; authentication blocked review. |
| OpenCode | CLI unavailable in this environment. | Untested live. |
| GitHub Copilot CLI | CLI unavailable in this environment. | Untested live. |
| GitHub PR | `gh` could not reach `api.github.com` from the restricted session. | Untested live; PR behavior covered by local fixtures and mocks. |

The local automated suite exercises isolated checkout preparation, pinned commits, stale PR rejection, required check handling, guarded push and single-comment publication. Those tests are **synthetic**; they do not establish live GitHub publication. Before organization rollout, repeat the pilot with authenticated CLIs and network access on a trusted test PR, then inspect the PR comment, pushed commit, and CI status.
