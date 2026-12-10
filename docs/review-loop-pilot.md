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

## Live pilot fixture prepared on 2026-12-10

A disposable draft [PR #1](https://github.com/micsoftware/agent-extensions/pull/1) now compares the fixture base branch at `a3f0f57fb0f5a9a95674bca354cc02689e0816e0` with the defect branch at `281775d75bf3c018e45ce913bf776278da2e33eb`. The base branch's `python -m unittest discover -s pilot_fixture -p test_*.py` passed; the head branch failed as designed because `add(2, 3)` returned `-1` instead of `5`. Both branches contain `docs/qa.md` and `.review-loop.yaml` with synthetic test commands and data-preservation rules. The PR is draft and must remain unmerged.

The implementation was committed and pushed on `pilot/review-loop-live-verification` before the fixture was created. This preparation does not establish a completed live reviewer/fixer loop, PR-mode run, publish action, or CI run. The GitHub connector returned 403 for branch and PR creation, so Git push and the signed-in GitHub browser were used. The local `gh` CLI still reports an invalid token and must be reauthenticated before PR-mode verification.
