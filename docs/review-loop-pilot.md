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

The implementation was committed and pushed on `pilot/review-loop-live-verification` before the fixture was created. At this preparation stage, no live reviewer/fixer loop, PR-mode run, publish action, or CI run had completed. The GitHub connector returned 403 for branch and PR creation, so Git push and the signed-in GitHub browser were used. The local `gh` CLI reported an invalid token at this stage; it was reauthenticated before the live PR run below.

## Live PR verification after GitHub CLI reauthentication

`gh` authenticated as `dejobo` and `review-loop run --pr ... --dry-run` read the expected head and base without cloning or agent calls. A first live run exposed that `gh pr checks --required --json ...` exits with code 1 and no JSON when a PR has no checks; the controller now recognizes only that specific response as an empty list. An unrelated CLI error still blocks the run.

Codex was attempted against the isolated PR, but its child command runtime was unavailable and the review was **blocked**. Claude Code reported `loggedIn: false`; OpenCode and Ollama were not live tested. GitHub Copilot CLI 1.0.124 completed a live reviewer/fixer run against the disposable PR. The reviewer identified the deliberate arithmetic defect as **High**, the fixer restored `return left + right`, a fresh reviewer found no remaining findings, and the configured Python unit test passed. That unit test is **synthetic**; no browser, desktop, deployment, provider, or CI check was verified. The run left the original checkout and GitHub PR unchanged.

The pilot surfaced two more integration details. Copilot sometimes prepends a sentence to its JSON review, which the controller now parses while still rejecting trailing text. GitHub CLI's `headRepository` object omitted `url` but supplied `nameWithOwner`, so the controller now derives the head repository URL from that verified name and the PR host. The fixture PR head also gained `pilot_fixture/.gitignore` to keep generated Python bytecode out of a pushed fix.

After inspecting the isolated checkout and its one-line diff, `publish --push-fixes --post-report --yes` pushed the fix at `fb52f514b59d01d096478db56fc2f40abb1115a5`. GitHub briefly returned the previous head SHA, so that first invocation stopped before commenting. A subsequent `--post-report --yes` posted exactly one [final comment](https://github.com/micsoftware/agent-extensions/pull/1#issuecomment-7600749108). The controller now waits briefly for the expected head after a push; this retry is covered by a synthetic test and has not yet been retested in a combined live publish. A duplicate comment attempt and an older stale result were rejected. PR #1 remains draft and unmerged, with no required GitHub checks configured. The full local suite passed 32 tests after these changes.

## Additional runner pilot

OpenCode CLI v2.5.1 was installed from its official npm package. Its hosted `opencode/big-pickle` model answered a short smoke request, but the full review received a `provider.free-limit` response; that hosted path is **blocked** by quota. Ollama listed `gemma4:latest` locally, and OpenCode answered a short local-model smoke request. An OpenCode/Ollama review of the fixed draft PR completed with no findings and the synthetic unit test passed; no PR write occurred.

A separate disposable local clone tested the fixer path. OpenCode/Ollama identified the arithmetic defect, but its own fixer hit an `output-limit` error, so the controller marked that run **blocked** even though the file was edited. A mixed run used OpenCode/Ollama as reviewer and Copilot as fixer. Its first rereview repeated the prior defect from history even though the source was fixed, and the controller stopped at **needs_decision**. The reviewer prompt now includes the current contents of previously flagged files and says history alone is insufficient evidence. A focused retry then completed in two rounds: OpenCode found the defect, Copilot fixed it, OpenCode cleared it from the current file, and the synthetic unit test passed. This validates different runners and models for the two roles in a local branch; it does not validate OpenCode/Ollama as a reliable fixer.

## Installer smoke checks

From pushed implementation commit `9979995029337750b0b35b2c86d33cde7e4ba5cc`, the Python and Node installers each cloned the branch and installed all seven skills for Codex, Claude Code, OpenCode, and GitHub Copilot into separate disposable project directories. A comparison against committed Git blobs checked 136 installed file copies with no content mismatches after normalizing Windows line endings. The actual `npx --package=github:micsoftware/agent-extensions#pilot/review-loop-live-verification` command installed `agent-qa` for Codex in another disposable project. `uvx --from git+https://github.com/micsoftware/agent-extensions.git@pilot/review-loop-live-verification` installed `review-loop` for Claude Code, and the packaged `review-loop --help` entry point worked. These are live installation smoke checks from a Git branch; npm and PyPI registry publication remain untested.

## Agent QA local UI pilot

The `agent-qa` skill was applied to a disposable local project. Its `docs/qa.md` was read before testing and specified the URL, anonymous browser role, permitted fixture interactions, preservation rules, and desktop scope. The first chosen port was occupied by an unrelated site; that tab was closed without interaction, and the guide was updated to port 18765 and read again before proceeding. The guide initially named Notepad, but an existing Notepad window contained unrelated user content, so the guide was changed to authorize a new blank Paint session instead.

| Check | Result | Evidence and scope |
| --- | --- | --- |
| Local browser interaction | **Passed** | In Chrome, the synthetic counter fixture exposed a heading, labelled amount input, and Add button. Keyboard Tab then Return changed the total from 0 to 1. This was a live UI interaction with synthetic local data, not live service verification. |
| Narrow layout | **Passed** | At a 390 × 844 viewport the controls were visible, and the document reported `scrollWidth` = `clientWidth` = 390. The viewport override was reset afterward. |
| Browser console | **Passed** | The browser's captured error log for the fixture was empty during this walkthrough. |
| Native window and accessibility | **Passed** | A new `Untitled - Paint` window opened; its accessibility tree exposed toolbar controls and a canvas group with keyboard instructions. The blank canvas was visually present. No file was saved or user document opened. |
| Canvas keyboard focus | **Untested** | A Tab key from the initial state appeared to focus Save in the screenshot; it did not establish canvas focus. No claim of canvas keyboard operability is made. |
| Authenticated roles, external services, production data | **Untested** | The project guide defines no authenticated role or external service, and authorized only the disposable fixture. |

The local HTTP server and fixture were removed after the walkthrough. The full local automated suite previously passed 34 tests; those tests remain **synthetic** relative to live service behavior.

## Local review-loop hardening pilot — 2026-12-10

A disposable Git repository with no remote tested the controller against an unstaged subtraction defect in `calculator.py` and an untracked unit test. The QA guide allowed only local synthetic tests. OpenCode v2.5.1 used the installed `gemma4:latest` model through local Ollama for both roles. The first reviewer identified the arithmetic regression as Medium, the fixer restored addition, a fresh reviewer reported no findings, and `python -m unittest -q` passed. The controller returned `ready_for_merge_review` in two rounds. This verifies a local branch review/fix cycle with untracked test context; it does not establish live service, desktop, deployment, or hosted-provider acceptance.

The hardening change includes bounded eligible untracked source excerpts in reviewer prompts and current finding-file excerpts in fixer prompts. It also documents project-relative check commands and explicit PowerShell 7 invocation on Windows. The local pilot artifacts remain in an ignored `dist/` directory; no fixture branch was pushed or merged. Local model quality can vary by task, so no-edit or blocked outcomes remain unresolved rather than being presented as passing reviews.
