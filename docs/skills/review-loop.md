# Local review loop

`review-loop` runs a reviewer, then a fixer, then a fresh reviewer on the current Git branch. It repeats until the [severity policy](../../skills/review-loop/references/configuration.md) is met or a stop condition occurs. The controller observes edits and test exit codes; it does not accept a model's claim that a fix worked. It does not commit, push, or merge during `run`.

## Run it from an agent chat

Open your feature branch in the target project. Install the skill and Python controller if needed (`python -m pip install mic-agent-extensions==0.10.0`). If you already have an older version, [update the Python command and the installed skill separately](../install.md#update-an-existing-installation). Then paste this into Codex:

```text
Use $review-loop to review and fix my current branch against main. Read the project agent instructions and docs/qa.md first. Use the reviewer, fixer, severity policy, and safe checks in .review-loop.yaml if it exists. Show the resolved settings with a dry run, then run the loop. Report each round's findings by severity, the changes made, check results with synthetic or live labels, the report path, and any remaining merge gate. Do not push or merge.
```

In other agents, replace the first phrase and keep the rest of the request:

| Agent | Start with |
| --- | --- |
| Codex | `Use $review-loop` |
| Claude Code plugin | `/mic-quality:review-loop` |
| Claude Code standalone skill | `/review-loop` |
| OpenCode standalone skill | `@review-loop` |
| GitHub Copilot CLI standalone skill | `Use the review-loop skill` |

The agent invokes the controller; you do not need to prompt the reviewer and fixer separately. When a selected role uses Claude Code, start `review-loop run` from a normal terminal instead of an active Claude Code session, which may reject a nested Claude CLI. A Claude Code session can still guide a loop that uses other runners.

## Configure the roles and checks

`review-loop init` creates an optional `.review-loop.yaml` with explanatory comments. Set `reviewer.runner` and `fixer.runner` independently to `codex`, `claude-code`, `opencode`, or `github-copilot`; choose their models and providers independently. `provider: ollama` requires an installed local model. For Copilot, select the model in its picker and use the `local/MODEL` ID. Use a model shown by `ollama list`; the controller checks availability and will not download one automatically. Read the [full configuration guide](../../skills/review-loop/references/configuration.md).

Read the project's `docs/qa.md` before configuring `checks.commands`. The controller can create the guide when missing but marks unknown facts. Commands run from the project root in the OS's default shell. Use a portable project command or explicitly call `pwsh -NoProfile -File ...` for a PowerShell 7 script. Do not invent a live command or hardcode a developer-specific fixture path. Add verified test commands under `checks.commands` in `.review-loop.yaml`; the QA guide alone does not execute tests. With an empty command list, no tests run and the result is **needs verification**, not a merge recommendation.

The default policy blocks High and Medium findings and permits a remaining Low or Very Low finding only with a specific recorded reason. It stops after four rounds or when the fixer makes no observable progress. Changing this policy in YAML does not waive project permission rules.

For a large branch, run `review-loop run --dry-run` first. When the QA guide exists, it shows estimated reviewer passes and prompt characters per round without model calls. The default limit is eight passes per round; a larger plan stops before calling a model. After reviewing the estimate, set `policy.max_review_passes` in YAML or pass `--max-review-passes N` to opt into more calls. A narrower branch or base may be cheaper and easier to review. The controller retains each pass's output, and every pass must complete before it combines findings or recommends merge review. In PR mode, no required GitHub checks means an empty required-check list, not a passing local test. The PR's isolated checkout needs its own committed `docs/qa.md` and check configuration; files present only in your source checkout are not copied in.

Later rounds bound repeated excerpts of untracked and previously flagged files. The full QA guide, findings, and branch diff remain in the review, and listed file paths let the reviewer inspect complete files with its read tools. If shared context itself is too large, the error reports its component sizes. Keep permission and data-preservation rules intact when addressing that limit.

If a local run stops partway through its first or second reviewer round, preview reuse with `review-loop run --resume-from PATH --dry-run`, then use `review-loop run --resume-from PATH` with the artifact directory printed by that run. The preview shows the round, reusable passes, and remaining passes without model calls. The run reuses only a contiguous prefix of complete reviewer outputs and writes a new artifact directory, leaving the old one intact. For a second-round resume, it also carries forward the completed first-round review and fixer evidence, even if no second-round pass completed. Resume is refused when the branch, base, configuration, HEAD, worktree fingerprint, or recorded reviewer prompts differ. It is not available in PR mode or after a later round. An incomplete reviewer pass is retried; reused passes alone do not establish a complete review. Invalid JSON remains blocked rather than being interpreted as code or silently repaired.

If the reviewer CLI exits because it hit a usage limit, inspect the saved stdout for its reset time. Resume only after the limit resets and a dry run confirms the same reviewed state. Changing `.review-loop.yaml`, switching branches, or adding files can invalidate the saved passes; keep those changes if they matter and start a new review instead.

If the worktree changes during a read-only reviewer pass, the controller stops with the pass number and changed project-relative paths. It cannot tell which process made the edits. Inspect those paths and let other agents, formatters, or file generators finish before starting a fresh run. The partial reviewer output is not accepted, and the changed worktree cannot be resumed from that run.

## Run it directly from a terminal

```sh
review-loop init          # optional interactive YAML setup
review-loop run --dry-run # show effective settings without model calls
review-loop run           # review and fix the current branch
```

The installed skill can also run its bundled `scripts/review_loop.py` when the package command is unavailable. To use a local OpenCode/Ollama reviewer for one run, for example:

```sh
review-loop run --reviewer-runner opencode --reviewer-provider ollama --reviewer-model YOUR_INSTALLED_MODEL
```

For a GitHub PR, run `review-loop run --pr NUMBER` from a local checkout. It clones an isolated checkout, pins head and base commits, and records required GitHub checks. It does not push or post a comment. After inspecting the diff and report, `review-loop publish --result PATH --push-fixes --post-report --yes` performs the selected remote writes and rechecks the reviewed state; either publish option may be omitted. It never approves or merges. See the [PR workflow](../../skills/review-loop/references/pr-workflow.md).

## Read the result

The report names each round, finding, change, check result, and evidence path. Checks are **passed**, **failed**, **blocked**, or **untested**, with synthetic and live verification distinguished. A ready-for-merge-review result still leaves repository merge rules and human approval separate. Inspect untracked files before using a hosted reviewer: bounded excerpts may be included in its prompt. See the [skill instructions](../../skills/review-loop/SKILL.md) and [pilot evidence](../review-loop-pilot.md).
