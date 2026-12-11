# GitHub PR workflow

`review-loop run --pr NUMBER` reads PR metadata with `gh`, clones the base repository into an isolated checkout under the OS temporary directory, checks out the PR head, and pins a local base branch to the PR's base commit. The command accepts a full PR URL when run outside that repository. It runs the usual reviewer/fixer loop only in the isolated checkout, then verifies that GitHub's head and base are still the commits reviewed. Required GitHub checks that fail, are cancelled, or remain pending prevent a ready result. The output prints `result.json`, `report.md`, and the checkout path. `--output-dir PATH` puts evidence in a new directory outside the reviewed repository; `--dry-run` only reads PR metadata.

If the repository has no required GitHub checks, the controller records an empty list and continues. This does not count as a passing local check: configure safe commands in `.review-loop.yaml` or expect `needs_verification`. The isolated checkout follows the PR commit, so a `docs/qa.md` that exists only in your source checkout is not available there. When the guide is absent, the controller creates one with unknown facts marked; fill and commit the project's real guide before relying on it for live checks. Very large PR diffs are reviewed in multiple bounded passes, which can require many model calls.

```sh
review-loop run --pr 123 --reviewer-runner github-copilot --fixer-runner codex
review-loop run --pr https://github.com/OWNER/REPO/pull/123 --output-dir /tmp/pr-123-review
```

Inspect the report and the isolated checkout diff. `run` leaves the source checkout and GitHub PR untouched. To publish a reviewed result, run a separate command with the path printed by `run`:

```sh
review-loop publish --result /path/to/result.json --push-fixes --post-report --yes
```

`--push-fixes` requires `ready_for_merge_review`, unchanged reviewed files, and an unchanged PR head and base. It commits the isolated checkout's changes and pushes to the PR head branch without force. If the PR head changed, publication stops. `--post-report` posts one concise PR comment with the final findings and check statuses; it can be used without `--push-fixes`. A report of local-only fixes states the original reviewed head and does not imply the fixes are on GitHub. A recorded report is not posted twice. The command does not approve or merge.

Publishing is an external write. Review the diff, generated `docs/qa.md`, and any other new files in the isolated checkout before using `--push-fixes`. A failed commit or push may leave a local commit in that checkout; inspect it before retrying. If the PR moves or required checks change, rerun the review. GitHub CLI authentication and write access to the PR head repository are needed for publication. [GitHub CLI PR checkout](https://cli.github.com/manual/gh_pr_checkout), [PR comments](https://cli.github.com/manual/gh_pr_comment)

For a manual CI pilot, copy [the workflow template](https://github.com/micsoftware/agent-extensions/blob/main/templates/github/review-loop-pr.yml) into the target repository's `.github/workflows/`. It uses Copilot CLI with organization `GITHUB_TOKEN` access and saves evidence as a short-lived artifact. It never invokes `publish`. Run it only for PRs whose code and configured check commands you trust. The organization's Copilot policy must allow CLI use from Actions. [Copilot CLI in Actions](https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli-in-actions)
