# Review loop configuration

The controller reads `.review-loop.yaml` from the target project when present. Command-line overrides take precedence over YAML; YAML takes precedence over defaults. A missing file uses Codex for both roles and the current Codex model. Model IDs must be available to the selected runner.

```yaml
version: 1
base_branch: main
reviewer:
  runner: opencode         # codex, claude-code, opencode, or github-copilot
  provider: ollama         # default or ollama
  model: your-installed-model  # replace with an Ollama model shown by `ollama list`
fixer:
  runner: codex
  provider: default
  model: null             # null uses that CLI's configured model
policy:
  blocking_severities: [high, medium]
  allow_with_recorded_reason: [low, very-low]
  max_rounds: 4
  max_review_passes: 8  # cap model review calls per round; plan with --dry-run first
  stop_if_no_progress: true
checks:
  qa_guide: docs/qa.md
  commands:
    - command: dotnet test
      verification: synthetic
  timeout_seconds: 900
```

`review-loop init` writes this file after a short interactive setup. `review-loop init --yes` writes defaults without prompts. The default invocation needs no file: `review-loop run`. Use `review-loop run --reviewer-model MODEL --fixer-model MODEL` for one-off model selection. `review-loop run --reviewer-runner opencode --fixer-runner codex` selects different CLIs. For a one-off local OpenCode reviewer, use `review-loop run --reviewer-runner opencode --reviewer-provider ollama --reviewer-model YOUR_INSTALLED_MODEL`.

For Copilot, select `runner: github-copilot` for either role, or run `review-loop run --reviewer-runner github-copilot --fixer-runner github-copilot`. The controller uses `copilot` with a piped prompt and separate tool allowlists: read-only reviewer, file-edit fixer, and no shell or URL tools. It runs configured checks after review. Copilot CLI must already be installed and authenticated. Model IDs passed in `model` or `--reviewer-model`/`--fixer-model` must be available in Copilot CLI. [Copilot programmatic CLI](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-programmatic-reference), [tool controls](https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli/allowing-tools)

With `runner: codex`, Ollama uses Codex's `--oss --local-provider ollama` path. With `runner: claude-code`, the controller sets Claude Code's Anthropic-compatible API variables for the **child process only**. With `runner: opencode`, the model becomes `ollama/<installed-model>` through OpenCode's Ollama discovery. With `runner: github-copilot`, first add the installed Ollama model in Copilot's `/model` picker, then set `provider: ollama` and `model: local/<installed-model>`; the controller passes that configured Copilot ID unchanged. Start Ollama and install a tool-capable model with sufficient context before running the loop. The controller requires an explicit model name for each Ollama role and checks `ollama list` first, so a misspelled model does not trigger a surprise download. The reviewer and fixer can independently choose runners and providers. A missing or unreachable Ollama service returns an error before a model call. [Codex integration](https://docs.ollama.com/integrations/codex), [Claude Code integration](https://docs.ollama.com/integrations/claude-code), [OpenCode models](https://opencode.ai/docs/models/), [Copilot local models](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-llm-models)

OpenCode roles require the OpenCode CLI. On first use, the controller creates visible `.opencode/agents/mic-review-loop-reviewer.md` and/or `mic-review-loop-fixer.md` in the project. The reviewer may read, glob, and grep; the fixer may also edit. Both deny shell access, leaving configured checks to the controller. Existing conflicting agent files are preserved and block the run. OpenCode's scripted `run --standalone` command starts a fresh run and emits the final response for the report. [OpenCode CLI](https://opencode.ai/docs/cli/commands/), [agent permissions](https://opencode.ai/docs/agents/)

Run the CLI from a normal terminal when either role uses `runner: claude-code`. An active Claude Code session can reject a nested Claude CLI process. From inside Claude Code, use Codex roles or start the independent terminal command yourself; the controller reports the nesting restriction instead of silently failing.

The controller runs configured check commands in the project directory after a review with no blocking findings. It does not infer shell commands from prose in `docs/qa.md`; read that guide and add appropriate safe commands to YAML. A short command string is also accepted, but its synthetic/live status is reported as **unknown**. Failed checks prevent a ready recommendation. Browser, native desktop, and live checks need their own authorized tools and evidence; this CLI does not perform them automatically.

Use commands that work from the project root on the target OS. The controller invokes each string through that OS's default shell. On Windows, name `pwsh -NoProfile -File ...` explicitly when a project script requires PowerShell 7; test that exact command before putting it in YAML. Keep machine-specific paths out of a shared `.review-loop.yaml`: use a project-relative path or a small project QA script that reads a documented environment variable, validates it, and then runs the safe check. Do not hardcode a developer's home directory or silently substitute a live environment when a fixture path is missing.

The reviewer receives the branch diff, QA guide, and bounded excerpts of eligible untracked source files and previously flagged files. Obvious environment, credential, and key files are not inlined, but this is not a secret scanner. Check untracked project files before selecting a hosted runner; local uncommitted source excerpts may be sent to that provider. Large, binary, or ineligible files are listed for tool inspection rather than fully inlined. The fixer receives the current excerpts of files named by findings. A runner that returns without a verified edit or a check that still fails leaves the loop unresolved; do not treat its prose as a fix.

Round artifacts are written under the OS temporary directory by default, and the path is printed at completion. They may contain code or review details; keep them local. The CLI does not modify Git history, stage files, or delete worktree content. Run it on the branch you want reviewed, with a local `main`, `master`, or configured base branch available.
