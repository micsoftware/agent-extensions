#!/usr/bin/env python3
"""Run a bounded local reviewer/fixer loop on the current Git branch."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


SEVERITIES = {"high", "medium", "low", "very-low"}
RUNNERS = {"codex", "claude-code", "opencode", "github-copilot"}
DEFAULTS: dict[str, Any] = {
    "version": 1,
    "base_branch": None,
    "reviewer": {"runner": "codex", "provider": "default", "model": None},
    "fixer": {"runner": "codex", "provider": "default", "model": None},
    "policy": {
        "blocking_severities": ["high", "medium"],
        "allow_with_recorded_reason": ["low", "very-low"],
        "max_rounds": 4,
        "max_review_passes": 8,
        "stop_if_no_progress": True,
    },
    "checks": {"qa_guide": "docs/qa.md", "commands": [], "timeout_seconds": 900},
}
REVIEW_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["review_status", "summary", "findings"],
    "properties": {
        "review_status": {"type": "string", "enum": ["complete", "blocked"]},
        "summary": {"type": "string"},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "severity", "path", "line", "summary", "evidence", "accepted_reason"],
                "properties": {
                    "id": {"type": "string"},
                    "severity": {"type": "string", "enum": sorted(SEVERITIES)},
                    "path": {"type": "string"},
                    "line": {"type": ["integer", "null"]},
                    "summary": {"type": "string"},
                    "evidence": {"type": "string"},
                    "accepted_reason": {"type": "string"},
                },
            },
        },
    },
}


class LoopError(Exception):
    pass


def git(repo: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and result.returncode:
        raise LoopError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def gh(repo: Path, *args: str, accepted_codes: tuple[int, ...] = (0,), no_checks_ok: bool = False) -> str:
    executable = shutil.which("gh")
    if not executable:
        raise LoopError("GitHub CLI (gh) is required for PR mode")
    result = subprocess.run([executable, *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if no_checks_ok and result.returncode == 1 and result.stderr.strip().startswith(("no checks reported on the ", "no required checks reported on the ")):
        return "[]"
    if result.returncode not in accepted_codes:
        raise LoopError(f"gh {' '.join(args[:2])} failed: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout.strip()


def pr_repo_url(url: str) -> str:
    parsed = urlparse(url)
    parts = parsed.path.strip("/").split("/")
    if parsed.scheme != "https" or not parsed.netloc or len(parts) != 4 or parts[2] != "pull" or not parts[3].isdigit():
        raise LoopError(f"Invalid pull request URL returned by GitHub: {url}")
    return f"{parsed.scheme}://{parsed.netloc}/{parts[0]}/{parts[1]}"


def view_pr(repo: Path, identifier: str) -> dict[str, Any]:
    fields = "number,url,baseRefName,baseRefOid,headRefName,headRefOid,headRepository,state"
    try:
        data = json.loads(gh(repo, "pr", "view", identifier, "--json", fields))
    except ValueError as exc:
        raise LoopError("GitHub CLI returned invalid PR JSON") from exc
    for key in ("number", "url", "baseRefName", "baseRefOid", "headRefName", "headRefOid"):
        if not data.get(key):
            raise LoopError(f"GitHub PR is missing {key}")
    data["baseRepoUrl"] = pr_repo_url(data["url"])
    head_repo = data.get("headRepository")
    head_url = head_repo.get("url") if isinstance(head_repo, dict) else None
    if not head_url and isinstance(head_repo, dict):
        full_name = head_repo.get("nameWithOwner")
        if isinstance(full_name, str) and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", full_name):
            parsed = urlparse(data["baseRepoUrl"])
            head_url = f"{parsed.scheme}://{parsed.netloc}/{full_name}"
    data["headRepoUrl"] = head_url
    return data


def required_pr_checks(repo: Path, url: str) -> list[dict[str, Any]]:
    raw = gh(repo, "pr", "checks", url, "--required", "--json", "name,state,bucket,link", accepted_codes=(0, 8), no_checks_ok=True)
    if not raw:
        raise LoopError("GitHub CLI returned no PR checks JSON")
    try:
        checks = json.loads(raw)
    except ValueError as exc:
        raise LoopError("GitHub CLI returned invalid PR checks JSON") from exc
    if not isinstance(checks, list) or any(not isinstance(check, dict) for check in checks):
        raise LoopError("GitHub CLI returned invalid PR checks JSON")
    return checks


def blocking_pr_check_buckets(checks: list[dict[str, Any]]) -> set[str]:
    return {check.get("bucket") for check in checks} & {"fail", "cancel", "pending"}


def prepare_pr_checkout(repo: Path, identifier: str) -> tuple[Path, dict[str, Any]]:
    pr = view_pr(repo, identifier)
    if pr.get("state") != "OPEN":
        raise LoopError("PR must be open for a review loop")
    checkout = Path(tempfile.gettempdir()) / "review-loop" / "pr-checkouts" / f"pr-{pr['number']}-{uuid.uuid4().hex[:8]}"
    checkout.parent.mkdir(parents=True, exist_ok=True)
    gh(repo, "repo", "clone", pr["baseRepoUrl"], str(checkout))
    branch = f"review-loop-pr-{pr['number']}"
    gh(checkout, "pr", "checkout", pr["url"], "--branch", branch)
    if git(checkout, "rev-parse", "HEAD") != pr["headRefOid"]:
        raise LoopError("Checked-out PR head differs from GitHub metadata; retry the PR run")
    if git(checkout, "cat-file", "-t", pr["baseRefOid"], check=False) != "commit":
        raise LoopError("PR base commit is unavailable in the checkout; retry after fetching the base repository")
    base_branch = f"review-loop-base-{pr['number']}"
    git(checkout, "branch", base_branch, pr["baseRefOid"])
    pr["checkout"] = str(checkout)
    pr["baseBranch"] = base_branch
    return checkout, pr


def project_root(path: Path) -> Path:
    root = git(path, "rev-parse", "--show-toplevel")
    return Path(root).resolve()


def resolve_base(repo: Path, configured: str | None) -> str:
    candidates = [configured] if configured else ["main", "master"]
    for candidate in candidates:
        if candidate and git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{candidate}", check=False):
            return candidate
    raise LoopError(f"No local base branch found ({', '.join(str(c) for c in candidates)}). Set base_branch in .review-loop.yaml.")


def worktree_fingerprint(repo: Path, base: str) -> str:
    digest = hashlib.sha256()
    for args in [("diff", "--binary", f"{base}...HEAD"), ("diff", "--binary", "HEAD")]:
        digest.update(git(repo, *args).encode())
    untracked = git(repo, "ls-files", "--others", "--exclude-standard", "-z")
    for name in sorted(filter(None, untracked.split("\0"))):
        path = repo / name
        if path.is_file():
            digest.update(name.encode())
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def worktree_file_state(repo: Path) -> dict[str, tuple[str, str]]:
    """Record changed paths and their contents for a useful concurrent-edit diagnostic."""
    result = subprocess.run(["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"],
                            cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise LoopError(f"git status failed: {result.stderr.strip()}")
    entries = result.stdout.split("\0")
    state: dict[str, tuple[str, str]] = {}
    index = 0
    while index < len(entries) and entries[index]:
        entry = entries[index]
        status, name = entry[:2], entry[3:]
        index += 1
        if "R" in status or "C" in status:
            index += 1  # The following NUL entry is the original rename/copy path.
        path = repo / name
        if path.is_symlink():
            content = hashlib.sha256(str(path.readlink()).encode()).hexdigest()
        elif path.is_file():
            content = hashlib.sha256(path.read_bytes()).hexdigest()
        else:
            content = "missing-or-directory"
        state[name.replace("\\", "/")] = (status, content)
    return state


def reviewer_worktree_change(repo: Path, before: dict[str, tuple[str, str]],
                             after: dict[str, tuple[str, str]], round_number: int,
                             pass_number: int, pass_total: int, head_changed: bool) -> tuple[str, dict[str, Any]]:
    changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    details = {"round": round_number, "pass": pass_number, "pass_total": pass_total,
               "changed_count": len(changed), "changed_paths": changed[:20],
               "head_changed": head_changed}
    if changed:
        examples = ", ".join(changed[:4])
        paths = f"{len(changed)} path(s) changed, including {examples}"
    else:
        paths = "Git content or index changed, but the file snapshot could not isolate a path"
    reason = (f"Repository changed during read-only reviewer pass {pass_number}/{pass_total} in round {round_number}: {paths}. "
              "The controller cannot identify which process made the edits. Inspect the changes, pause other writers, then start a new review; this pass was not accepted")
    return reason, details


def read_config(repo: Path) -> dict[str, Any]:
    config = json.loads(json.dumps(DEFAULTS))
    path = repo / ".review-loop.yaml"
    if path.exists():
        try:
            import yaml  # type: ignore[import-untyped]
        except ImportError as exc:
            raise LoopError("PyYAML is needed to read .review-loop.yaml. Install with: python -m pip install PyYAML") from exc
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise LoopError(".review-loop.yaml must contain a YAML mapping")
        for key, value in raw.items():
            if key not in config:
                raise LoopError(f"Unknown configuration key: {key}")
            if isinstance(config[key], dict):
                if not isinstance(value, dict):
                    raise LoopError(f"{key} must be a mapping")
                unknown = set(value) - set(config[key])
                if unknown:
                    raise LoopError(f"Unknown {key} key(s): {', '.join(sorted(unknown))}")
                config[key].update(value)
            else:
                config[key] = value
    if config["version"] != 1:
        raise LoopError("Only configuration version 1 is supported")
    for role in ("reviewer", "fixer"):
        if config[role]["runner"] not in RUNNERS:
            raise LoopError(f"{role}.runner must be codex, claude-code, opencode, or github-copilot")
        if config[role]["provider"] not in {"default", "ollama"}:
            raise LoopError(f"{role}.provider must be default or ollama")
        model = config[role]["model"]
        if model is not None and (not isinstance(model, str) or not model.strip()):
            raise LoopError(f"{role}.model must be a nonempty string or null")
        if config[role]["provider"] == "ollama" and model is None:
            raise LoopError(f"{role}.model is required for Ollama; choose an installed local model")
        if config[role]["runner"] == "github-copilot" and config[role]["provider"] == "ollama" and not model.startswith("local/"):
            raise LoopError(f"{role}.model must use Copilot's local/MODEL ID for Ollama")
    policy = config["policy"]
    if not isinstance(policy["max_rounds"], int) or not 1 <= policy["max_rounds"] <= 20:
        raise LoopError("policy.max_rounds must be between 1 and 20")
    if not isinstance(policy["max_review_passes"], int) or not 1 <= policy["max_review_passes"] <= 100:
        raise LoopError("policy.max_review_passes must be between 1 and 100")
    if not isinstance(policy["stop_if_no_progress"], bool):
        raise LoopError("policy.stop_if_no_progress must be true or false")
    for name in ("blocking_severities", "allow_with_recorded_reason"):
        values = policy[name]
        if not isinstance(values, list) or not values or any(v not in SEVERITIES for v in values):
            raise LoopError(f"policy.{name} must be a nonempty list of severities")
    if set(policy["blocking_severities"]) & set(policy["allow_with_recorded_reason"]):
        raise LoopError("Blocking and allowable severities cannot overlap")
    if set(policy["blocking_severities"]) | set(policy["allow_with_recorded_reason"]) != SEVERITIES:
        raise LoopError("Policy must classify all four severities")
    checks = config["checks"]
    if not isinstance(checks["commands"], list):
        raise LoopError("checks.commands must be a list")
    for check in checks["commands"]:
        if isinstance(check, str):
            valid = bool(check.strip())
        elif isinstance(check, dict):
            valid = (set(check) == {"command", "verification"} and isinstance(check["command"], str)
                     and bool(check["command"].strip()) and check["verification"] in {"synthetic", "live"})
        else:
            valid = False
        if not valid:
            raise LoopError("Each check must be a command string or {command, verification: synthetic|live}")
    if not isinstance(checks["qa_guide"], str) or not checks["qa_guide"].strip():
        raise LoopError("checks.qa_guide must be a project-relative path")
    if not isinstance(checks["timeout_seconds"], int) or checks["timeout_seconds"] < 1:
        raise LoopError("checks.timeout_seconds must be a positive integer")
    return config


def qa_template() -> str:
    skill = Path(__file__).resolve().parents[1]
    candidates = [
        skill.parents[1] / "templates" / "docs" / "qa.md",
    ]
    for path in candidates:
        if path.is_file():
            return path.read_text(encoding="utf-8")
    return (
        "# Project QA guide\n\n"
        "> Generated by review-loop. Replace unknown values with verified project facts before live testing.\n\n"
        "## Test commands\n\n- Unknown. Add safe commands to `.review-loop.yaml` under `checks.commands`.\n\n"
        "## URLs and environments\n\n- Unknown.\n\n"
        "## Roles and permissions\n\n- Unknown. Do not assume access to accounts or live data.\n\n"
        "## Fixtures\n\n- Unknown.\n\n"
        "## Data preservation\n\n- Do not alter live or production data without explicit authorization.\n"
        "\n## Browser coverage\n\n- Unknown.\n"
        "\n## Desktop coverage\n\n- Unknown.\n"
        "\n## Reporting\n\n- Use passed, failed, blocked, or untested; label synthetic and live evidence.\n"
    )


def ensure_qa_guide(repo: Path, relative: str) -> tuple[Path, bool]:
    path = (repo / relative).resolve()
    if not path.is_relative_to(repo):
        raise LoopError("checks.qa_guide must remain inside the project")
    if path.exists():
        return path, False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(qa_template(), encoding="utf-8")
    return path, True


OPENCODE_AGENT_FILES = {
    "reviewer": """---
description: Review local branch changes without modifying files or running commands
mode: primary
permissions:
  - action: \"*\"
    resource: \"*\"
    effect: deny
  - action: read
    resource: \"*\"
    effect: allow
  - action: glob
    resource: \"*\"
    effect: allow
  - action: grep
    resource: \"*\"
    effect: allow
---
Review the supplied branch diff and project files. Return only the requested findings JSON. Do not edit files or run commands.
""",
    "fixer": """---
description: Fix supplied review findings with bounded local file edits
mode: primary
permissions:
  - action: \"*\"
    resource: \"*\"
    effect: deny
  - action: read
    resource: \"*\"
    effect: allow
  - action: glob
    resource: \"*\"
    effect: allow
  - action: grep
    resource: \"*\"
    effect: allow
  - action: edit
    resource: \"*\"
    effect: allow
---
Resolve the supplied findings with bounded file edits. The controller runs configured checks. Do not use shell commands, commit, push, or merge.
""",
}


def ensure_opencode_agents(repo: Path, config: dict[str, Any]) -> list[Path]:
    created = []
    repo_root = repo.resolve()
    for role in ("reviewer", "fixer"):
        if config[role]["runner"] != "opencode":
            continue
        path = (repo_root / ".opencode" / "agents" / f"mic-review-loop-{role}.md").resolve()
        if not path.is_relative_to(repo_root):
            raise LoopError("OpenCode agent profile path must remain inside the project")
        expected = OPENCODE_AGENT_FILES[role]
        if path.exists():
            if path.read_text(encoding="utf-8") != expected:
                raise LoopError(f"OpenCode agent profile already exists with different content: {path}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(expected, encoding="utf-8")
        created.append(path)
    return created


def opencode_final_text(stdout: str) -> str:
    parts = []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except ValueError as exc:
            raise LoopError("OpenCode did not return valid JSONL output") from exc
        if event.get("type") == "text" and isinstance(event.get("part"), dict):
            value = event["part"].get("text")
            if isinstance(value, str) and not event["part"].get("synthetic"):
                parts.append(value)
    if not parts:
        raise LoopError("OpenCode returned no final text")
    return "".join(parts)


def run_agent(role: str, settings: dict[str, Any], prompt: str, repo: Path, output: Path, schema: Path | None = None) -> str:
    runner = settings["runner"]
    name = {"codex": "codex", "claude-code": "claude", "opencode": "opencode", "github-copilot": "copilot"}[runner]
    executable = shutil.which(name)
    if not executable:
        raise LoopError(f"{name} CLI is not installed or is not on PATH")
    if runner == "codex":
        command = [executable, "exec", "--sandbox", "read-only" if role == "reviewer" else "workspace-write", "--config", 'approval_policy="never"', "--output-last-message", str(output)]
        if settings["provider"] == "ollama":
            command += ["--oss", "--local-provider", "ollama"]
        if settings["model"]:
            command += ["--model", settings["model"]]
        if schema:
            command += ["--output-schema", str(schema)]
        command.append("-")
    elif runner == "claude-code":
        command = [executable, "-p", "--output-format", "text", "--permission-prompts", "none"]
        if settings["model"]:
            command += ["--model", settings["model"]]
        if role == "reviewer":
            command += ["--restricted", "--safe-mode", "--tools", "Read,Glob,Grep", "--disallowedTools", "mcp__*", "--permission-mode", "dontAsk"]
        else:
            command += ["--tools", "Read,Glob,Grep,Edit,Write,Bash", "--disallowedTools", "mcp__*", "--permission-mode", "auto"]
        command.append("Follow the task instructions supplied on standard input.")
    elif runner == "github-copilot":
        tools = "view,glob,grep" if role == "reviewer" else "view,glob,grep,apply_patch,create,edit"
        permissions = "read" if role == "reviewer" else "read,write"
        command = [executable, "-s", "--no-ask-user", "--no-auto-update", f"--available-tools={tools}", f"--allow-tool={permissions}", "--deny-tool=shell,url"]
        if settings["model"]:
            command += ["--model", settings["model"]]
        if role == "fixer":
            prompt = "Make only bounded file edits. The controller runs configured checks; do not use shell or external tools. " + prompt
    else:
        prompt_file = output.parent / f"{output.stem}.prompt.txt"
        prompt_file.write_text(prompt, encoding="utf-8")
        command = [executable, "run", "--standalone", "--archived", "--format", "json", "--agent", f"mic-review-loop-{role}", "--file", str(prompt_file)]
        if settings["model"]:
            model = settings["model"]
            if settings["provider"] == "ollama" and not model.startswith("ollama/"):
                model = f"ollama/{model}"
            command += ["--model", model]
        command.append("Complete the attached task and return only the requested final response.")
    environment = os.environ.copy()
    if runner == "claude-code" and settings["provider"] == "ollama":
        environment["ANTHROPIC_BASE_URL"] = "http://localhost:11434"
        environment["ANTHROPIC_AUTH_TOKEN"] = "ollama"
        environment["ANTHROPIC_API_KEY"] = ""
    try:
        result = subprocess.run(command, input=prompt if runner != "opencode" else "", cwd=repo, env=environment, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600)
    except subprocess.TimeoutExpired as exc:
        raise LoopError(f"{runner} {role} timed out after 3600 seconds") from exc
    (output.parent / f"{output.stem}.stdout.txt").write_text(result.stdout, encoding="utf-8")
    (output.parent / f"{output.stem}.stderr.txt").write_text(result.stderr, encoding="utf-8")
    if result.returncode:
        if runner == "claude-code" and re.search(r"you.ve hit your .+ limit", result.stdout, flags=re.IGNORECASE):
            raise LoopError(f"Claude Code {role} hit its usage limit; see {output.parent / f'{output.stem}.stdout.txt'} for the reset time. Resume this run after the limit resets if the reviewed state is unchanged")
        raise LoopError(f"{runner} {role} exited {result.returncode}; see {output.parent}")
    if runner in {"claude-code", "github-copilot"}:
        output.write_text(result.stdout, encoding="utf-8")
    elif runner == "opencode":
        output.write_text(opencode_final_text(result.stdout), encoding="utf-8")
    if not output.exists():
        raise LoopError(f"{runner} {role} produced no output file")
    return output.read_text(encoding="utf-8")


def parse_review(raw: str) -> dict[str, Any]:
    candidate = raw.strip()
    first_brace = candidate.find("{")
    fence = re.search(r"```(?:json)?\s*\n", candidate[:first_brace], flags=re.IGNORECASE) if first_brace >= 0 else None
    start = candidate.find("{", fence.end() if fence else 0)
    if start < 0:
        raise LoopError("Reviewer did not return valid JSON")
    try:
        review, end = json.JSONDecoder().raw_decode(candidate[start:])
    except ValueError as exc:
        raise LoopError("Reviewer did not return valid JSON") from exc
    suffix = candidate[start + end:].strip()
    if suffix and (suffix != "```" or not fence):
        raise LoopError("Reviewer included text after the JSON result")
    if not isinstance(review, dict) or review.get("review_status") not in {"complete", "blocked"} or not isinstance(review.get("summary"), str) or not isinstance(review.get("findings"), list):
        raise LoopError("Reviewer output must have review_status, summary, and findings")
    ids: set[str] = set()
    for finding in review["findings"]:
        if not isinstance(finding, dict) or any(key not in finding for key in ("id", "severity", "path", "line", "summary", "evidence", "accepted_reason")):
            raise LoopError("Reviewer finding is missing required fields")
        if finding["severity"] not in SEVERITIES or not all(isinstance(finding[k], str) for k in ("id", "path", "summary", "evidence", "accepted_reason")):
            raise LoopError("Reviewer finding has invalid severity or text fields")
        if not finding["id"].strip() or not finding["summary"].strip() or not finding["evidence"].strip():
            raise LoopError("Reviewer finding lacks ID, summary, or evidence")
        if finding["id"] in ids:
            raise LoopError(f"Duplicate reviewer finding ID: {finding['id']}")
        ids.add(finding["id"])
    return review


def resumable_review_outputs(source: Path, repo: Path, branch: str, base: str,
                             config: dict[str, Any], prompts: list[str], round_number: int = 1) -> list[Path]:
    """Reuse only a complete reviewer prefix from an unchanged, blocked local run."""
    repo = repo.resolve()
    try:
        previous = json.loads((source / "result.json").read_text(encoding="utf-8"))
        previous_config = json.loads((source / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LoopError("Resume source needs readable result.json and config.json") from exc
    expected_parent = hashlib.sha256(str(repo).encode()).hexdigest()[:12]
    saved_repo = previous.get("repo")
    same_repo = Path(saved_repo).resolve() == repo if isinstance(saved_repo, str) else source.parent.name == expected_parent
    if not same_repo or previous.get("branch") != branch or previous.get("base") != base:
        raise LoopError("Resume source belongs to a different repository, branch, or base")
    if previous_config != config:
        raise LoopError("Review configuration changed since the saved run; start a new review")
    completed = previous.get("rounds")
    if (previous.get("status") != "blocked" or not isinstance(completed, list)
            or len(completed) != round_number - 1 or round_number not in (1, 2)
            or round_number > config["policy"]["max_rounds"]):
        raise LoopError("Only a blocked first or second review round can be resumed")
    if round_number == 2:
        try:
            prior_review = parse_review((source / "round-01" / "review.json").read_text(encoding="utf-8"))
        except (LoopError, OSError) as exc:
            raise LoopError("Saved first-round review is missing or invalid") from exc
        fixer_evidence = source / "round-01" / "fixer.txt"
        recorded_fixer = completed[0].get("fixer_evidence")
        same_fixer = (isinstance(recorded_fixer, str)
                      and Path(recorded_fixer).resolve() == fixer_evidence.resolve())
        if (prior_review["review_status"] != "complete" or prior_review["findings"] != completed[0].get("findings")
                or not fixer_evidence.is_file() or not same_fixer):
            raise LoopError("Saved first-round review or fixer evidence does not match the result")
    if previous.get("final_head") != git(repo, "rev-parse", "HEAD") or previous.get("final_worktree_fingerprint") != worktree_fingerprint(repo, base):
        raise LoopError("The reviewed HEAD or worktree changed; start a new review")
    if not prompts:
        raise LoopError("No reviewer passes are available to resume")
    prior_round = source / f"round-{round_number:02d}"
    prompt_hashes = prior_round / "prompt-sha256.json"
    if prompt_hashes.is_file():
        try:
            recorded_hashes = json.loads(prompt_hashes.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise LoopError("Saved reviewer prompt hashes are unreadable") from exc
        current_hashes = [hashlib.sha256(prompt.encode("utf-8")).hexdigest() for prompt in prompts]
        if recorded_hashes != current_hashes:
            raise LoopError("Reviewer prompts changed since the saved run; start a new review")
    else:
        context_failed_before_review = (
            previous.get("reason") in {
                "Review context is too large; split the branch or reduce the QA guide before reviewing",
                "QA guide, untracked excerpts, or prior findings leave too little room for a bounded review pass",
            } or str(previous.get("reason", "")).startswith("Shared reviewer context is ")
        )
        no_second_round_review_started = (
            round_number == 2 and not list(prior_round.glob("review-???.json"))
            and context_failed_before_review
        )
        if not no_second_round_review_started and not (
            round_number == 1 and previous.get("reason") == "Reviewer included text after the JSON result"
        ):
            raise LoopError("Saved reviewer prompt hashes are missing; start a new review")
    if len(list(prior_round.glob("review-???.json"))) > len(prompts):
        raise LoopError("Saved reviewer output count exceeds the current review plan")
    saved: list[Path] = []
    for index in range(1, len(prompts) + 1):
        output = prior_round / (f"review-{index:03d}.json" if len(prompts) > 1 else "review.json")
        if not output.is_file():
            break
        try:
            part = parse_review(output.read_text(encoding="utf-8"))
        except (LoopError, OSError):
            break
        if part["review_status"] != "complete":
            break
        saved.append(output)
    if not saved and round_number == 1:
        raise LoopError("Resume source has no complete reviewer pass to reuse")
    return saved


def ensure_ollama_models(config: dict[str, Any]) -> None:
    selected = {
        config[role]["model"].removeprefix("local/" if config[role]["runner"] == "github-copilot" else "ollama/")
        for role in ("reviewer", "fixer") if config[role]["provider"] == "ollama"
    }
    if not selected:
        return
    executable = shutil.which("ollama")
    if not executable:
        raise LoopError("Ollama CLI is not installed or is not on PATH")
    try:
        result = subprocess.run([executable, "list"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15)
    except subprocess.TimeoutExpired as exc:
        raise LoopError("Ollama did not respond to `ollama list` within 15 seconds") from exc
    if result.returncode:
        raise LoopError(f"Ollama is unavailable: {result.stderr.strip() or result.stdout.strip()}")
    installed = {line.split()[0] for line in result.stdout.splitlines()[1:] if line.split()}
    missing = selected - installed
    if missing:
        raise LoopError(f"Ollama model(s) not installed: {', '.join(sorted(missing))}. Run `ollama pull MODEL` first")


def outstanding(review: dict[str, Any], policy: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in review["findings"] if f["severity"] in policy["blocking_severities"] or not f["accepted_reason"].strip()]


def run_checks(repo: Path, config: dict[str, Any], round_dir: Path) -> list[dict[str, Any]]:
    results = []
    for index, check in enumerate(config["checks"]["commands"], start=1):
        command = check if isinstance(check, str) else check["command"]
        verification = "unknown" if isinstance(check, str) else check["verification"]
        try:
            result = subprocess.run(command, cwd=repo, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=config["checks"]["timeout_seconds"])
            status = "passed" if result.returncode == 0 else "failed"
            output = result.stdout + "\n" + result.stderr
        except subprocess.TimeoutExpired as exc:
            status = "blocked"
            output = f"Timed out after {config['checks']['timeout_seconds']} seconds: {exc}"
        path = round_dir / f"check-{index}.txt"
        path.write_text(output, encoding="utf-8")
        results.append({"command": command, "status": status, "evidence": str(path), "kind": "local automated", "verification": verification, "exit_code": result.returncode if status != "blocked" else None})
    if not results:
        results.append({"command": None, "status": "untested", "evidence": "No commands in checks.commands; no automated tests ran", "kind": "local automated", "verification": "unknown", "exit_code": None})
    return results


def file_excerpt(repo: Path, relative: str, limit: int = 12_000) -> str:
    root = repo.resolve()
    candidate = root / relative
    path = candidate.resolve()
    if not path.is_relative_to(root) or not path.is_file() or candidate.is_symlink():
        return f"{relative}: unavailable or outside the project"
    with path.open("rb") as source:
        raw = source.read(limit + 1)
    if b"\0" in raw:
        return f"{relative}: binary file; inspect with an appropriate tool"
    truncated = len(raw) > limit
    lines = raw[:limit].decode("utf-8", errors="replace").splitlines()
    numbered = "\n".join(f"{number}: {line}" for number, line in enumerate(lines, 1))
    suffix = "\n[Excerpt truncated; inspect the file before concluding.]" if truncated else ""
    return f"{relative} (current contents):\n{numbered}{suffix}"


def include_untracked_excerpt(relative: str) -> bool:
    path = Path(relative)
    name = path.name.lower()
    if any(part.lower() in {".aws", ".azure", ".ssh"} for part in path.parts):
        return False
    if name in {".env", "id_rsa", "id_ed25519"} or name.startswith((".env.", "secrets.", "credentials.", "token.")):
        return False
    if path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}:
        return False
    return name == ".review-loop.yaml" or path.suffix.lower() in {
        ".c", ".cpp", ".cs", ".css", ".go", ".h", ".html", ".java", ".js", ".json",
        ".jsx", ".kt", ".md", ".php", ".ps1", ".py", ".rb", ".rs", ".sh",
        ".sql", ".swift", ".toml", ".ts", ".tsx", ".xml", ".yaml", ".yml",
    }


def review_prompt(repo: Path, base: str, guide: Path, prior: dict[str, Any] | None, runner: str,
                  committed_override: str | None = None, local_override: str | None = None,
                  scope_note: str = "") -> str:
    previous = json.dumps(prior, indent=2) if prior else "None"
    committed = committed_override if committed_override is not None else git(repo, "diff", "--binary", f"{base}...HEAD")
    local = local_override if local_override is not None else git(repo, "diff", "--binary", "HEAD")
    untracked = git(repo, "ls-files", "--others", "--exclude-standard", "-z")
    guide_content = guide.read_text(encoding="utf-8")
    untracked_files = []
    untracked_limit = 2_000 if prior else 12_000
    untracked_total_limit = 20_000 if prior else 60_000
    for relative in filter(None, untracked.split("\0")):
        if runner == "opencode" and relative.startswith(".opencode/agents/mic-review-loop-"):
            continue
        if not include_untracked_excerpt(relative):
            continue
        untracked_files.append(file_excerpt(repo, relative, untracked_limit))
        if len(untracked_files) >= 20 or sum(map(len, untracked_files)) >= untracked_total_limit:
            untracked_files.append("[Additional untracked files are listed above; inspect relevant ones with file tools.]")
            break
    current_files = []
    seen_paths: set[str] = set()
    for finding in prior.get("findings", []) if prior else []:
        relative = finding.get("path")
        if not isinstance(relative, str) or relative in seen_paths:
            continue
        seen_paths.add(relative)
        current_files.append(file_excerpt(repo, relative, 2_000 if prior else 12_000))
        if len(current_files) >= 10:
            break
    current_context = "\n\n".join(current_files) if current_files else "None"
    untracked_context = "\n\n".join(untracked_files) if untracked_files else "None"
    untracked_paths = "\n".join(filter(None, untracked.split("\0")))
    supplied_diff = (f"Review diff portion:\n{committed}" if scope_note else
                     f"Committed branch diff:\n{committed}\nLocal staged/unstaged diff:\n{local}")
    diff_context = f"\nQA guide contents:\n{guide_content}\n{supplied_diff}\nUntracked paths:\n{untracked_paths}\nUntracked file excerpts:\n{untracked_context}\nCurrent contents of previously flagged files:\n{current_context}\n"
    if len(diff_context) > 150_000:
        raise LoopError(
            f"Shared reviewer context is {len(diff_context):,} characters before the branch diff (limit 150,000): "
            f"QA guide {len(guide_content):,}, prior findings {len(previous):,}, "
            f"untracked excerpts {len(untracked_context):,}, prior file excerpts {len(current_context):,}. "
            "The reviewer was not started. Reduce the largest shared source or split the review into a smaller branch."
        )
    return (
        f"Review the current local Git branch at {repo} against local base branch {base}. Include committed, staged, and unstaged changes, plus relevant untracked source files. "
        "Read any existing project AGENTS.md or CLAUDE.md and the QA guide before testing. Missing agent instruction files are allowed; their absence alone does not block review. "
        f"QA guide: {guide}. Prior round findings: {previous}. "
        "Independently verify whether previous issues remain and look for regressions. Current file contents are authoritative; never repeat a prior finding solely from its history. Do not change files, commit, push, or merge. "
        "Set review_status to blocked if you cannot inspect the relevant source, guide, or changes; explain why in summary and do not claim a clean review. "
        "Report actionable defects only, with High (security/data loss or core failure), Medium (material behavior failure), Low (limited defect), or Very Low (minor defect) severity. "
        "Each finding needs a stable ID, project-relative path, line number or null, concrete summary, evidence, and accepted_reason. "
        "Leave accepted_reason empty for an issue that should be fixed. For Low or Very Low, give a specific reason only if accepting the risk is reasonable. "
        "Never accept High or Medium. Return only JSON: {\"review_status\":\"complete|blocked\",\"summary\":\"...\",\"findings\":[{\"id\":\"...\",\"severity\":\"high|medium|low|very-low\",\"path\":\"...\",\"line\":null,\"summary\":\"...\",\"evidence\":\"...\",\"accepted_reason\":\"\"}]}"
        + scope_note
        + (" The .opencode/agents/mic-review-loop-*.md files are controller-created role profiles for this run; include them in the review only if their contents introduce a real defect." if runner == "opencode" else "")
        + diff_context
    )


def diff_sections(diff: str, source: str, limit: int) -> list[str]:
    """Keep every diff byte in a bounded pass, splitting oversized files at line boundaries."""
    if not diff:
        return []
    sections = re.split(r"(?=^diff --git )", diff, flags=re.MULTILINE)
    pieces: list[str] = []
    for section in filter(None, sections):
        header = section.split("\n", 1)[0]
        remainder = section
        first = True
        while remainder:
            prefix = f"\n{source} diff ({header}){' continuation' if not first else ''}:\n"
            capacity = limit - len(prefix)
            if capacity < 1:
                raise LoopError("Diff section label exceeds the review-pass budget")
            if len(remainder) <= capacity:
                cut = len(remainder)
            else:
                cut = remainder.rfind("\n", 0, capacity) + 1
                if cut < capacity // 2:
                    cut = capacity
            pieces.append(prefix + remainder[:cut])
            remainder = remainder[cut:]
            first = False
    return pieces


def review_prompts(repo: Path, base: str, guide: Path, prior: dict[str, Any] | None, runner: str) -> list[str]:
    committed = git(repo, "diff", "--binary", f"{base}...HEAD")
    local = git(repo, "diff", "--binary", "HEAD")
    shared = review_prompt(repo, base, guide, prior, runner, "", "")
    if len(shared) + len(committed) + len(local) <= 150_000:
        return [review_prompt(repo, base, guide, prior, runner, committed, local)]
    budget = 145_000 - len(shared) - 350
    if budget < 10_000:
        raise LoopError("QA guide, untracked excerpts, or prior findings leave too little room for a bounded review pass")
    pieces = diff_sections(committed, "Committed branch", budget) + diff_sections(local, "Local staged/unstaged", budget)
    batches: list[str] = []
    batch = ""
    for piece in pieces:
        if batch and len(batch) + len(piece) > budget:
            batches.append(batch)
            batch = ""
        batch += piece
    if batch:
        batches.append(batch)
    prompts = []
    for index, chunk in enumerate(batches, 1):
        scope = (f" This is review pass {index} of {len(batches)}. Review the supplied diff portion and relevant project files. "
                 "Return complete only if you inspected this portion; do not treat other portions as clean. "
                 "The controller combines findings only after every pass completes.")
        prompt = review_prompt(repo, base, guide, prior, runner, chunk, "", scope)
        if len(prompt) > 150_000:
            raise LoopError("A review pass exceeded the prompt budget")
        prompts.append(prompt)
    return prompts


def fixer_prompt(repo: Path, guide: Path, findings: list[dict[str, Any]], checks: list[dict[str, Any]]) -> str:
    affected = []
    for relative in dict.fromkeys(f["path"] for f in findings if isinstance(f.get("path"), str)):
        affected.append(file_excerpt(repo, relative))
        if len(affected) >= 10:
            break
    affected_context = "\n\n".join(affected) if affected else "No finding paths supplied."
    return (
        f"Fix the supplied review findings in the current local branch at {repo}. Read any existing project AGENTS.md or CLAUDE.md and QA guide {guide} first. Missing agent instruction files are allowed. "
        "Use the review-to-resolution method: verify each claim, make bounded file edits, preserve unrelated work, and state fixed/not reproduced/blocked/requires decision with evidence. The controller runs configured checks. "
        "Do not commit, push, merge, deploy, or perform real provider/data actions. Do not change the QA guide merely to make checks pass. "
        f"Findings: {json.dumps(findings, indent=2)}. Check failures: {json.dumps([c for c in checks if c['status'] != 'passed'], indent=2)}. "
        f"Current affected file excerpts:\n{affected_context}\n"
        "Apply the warranted edits now. Do not stop after summarizing project instructions or ask for another prompt. If no edit is warranted or possible, give a concrete reason tied to the finding. "
        "Give a concise findings ledger and check results, distinguishing synthetic tests from live verification."
    )


def write_report(final: dict[str, Any], path: Path) -> None:
    def clean(value: Any) -> str:
        return str(value).replace("|", "\\|").replace("\n", " ")

    lines = ["# Local review loop", "", f"- Branch: `{final['branch']}`", f"- Base: `{final['base']}`", f"- Final HEAD: `{final['final_head']}`", f"- Final worktree fingerprint: `{final['final_worktree_fingerprint']}`", f"- Result: **{final['status']}**"]
    if final.get("resumed_from"):
        lines.append(f"- Resumed from: `{final['resumed_from']}`; reused {final['reused_review_passes']} completed reviewer passes in round {final.get('resumed_round', 1)}")
    if final.get("pr"):
        pr = final["pr"]
        lines += [f"- Pull request: {pr['url']}", f"- Reviewed PR head: `{pr['headRefOid']}`", f"- Reviewed PR base: `{pr['baseRefOid']}`", f"- Isolated checkout: `{pr['checkout']}`"]
        if final.get("remote_checks") is not None:
            lines.append(f"- Required PR checks observed: {len(final['remote_checks'])}")
    if final.get("reason"):
        lines.append(f"- Reason: {final['reason']}")
    if final.get("worktree_change"):
        change = final["worktree_change"]
        lines += ["", "## Repository changed during review", "",
                  f"Round {change['round']}, reviewer pass {change['pass']}/{change['pass_total']}. "
                  "The controller cannot identify which process wrote the files; the pass was not accepted.",
                  f"Changed paths observed: {change['changed_count']}" +
                  (" (first 20 shown)" if change['changed_count'] > 20 else "") + "."]
        lines += [f"- `{path}`" for path in change["changed_paths"]]
        if change["head_changed"]:
            lines.append("- Git HEAD changed during the pass.")
        lines += ["", "Inspect these changes and wait for other writers to finish before starting a new review."]
    if final.get("qa_guide_created"):
        lines.append("- QA guide: generated with unknown project facts to fill in")
    for round_result in final["rounds"]:
        lines += ["", f"## Round {round_result['round']}", "", f"Reviewed HEAD `{round_result['head']}`; worktree `{round_result['fingerprint']}`."]
        if round_result.get("review_passes", 1) > 1:
            lines.append(f"Reviewer passes: {round_result['review_passes']}; all completed before findings were combined.")
        lines += ["", "| ID | Severity | Location | Finding and evidence | Acceptance |", "| --- | --- | --- | --- | --- |"]
        for finding in round_result["findings"]:
            location = finding["path"] + (f":{finding['line']}" if finding["line"] else "")
            lines.append(f"| {clean(finding['id'])} | {clean(finding['severity'])} | {clean(location)} | {clean(finding['summary'])}: {clean(finding['evidence'])} | {clean(finding['accepted_reason'])} |")
        if not round_result["findings"]:
            lines.append("| — | — | — | No findings reported | — |")
        if round_result["checks"]:
            lines += ["", "| Check | Result | Verification | Evidence |", "| --- | --- | --- | --- |"]
            for check in round_result["checks"]:
                lines.append(f"| {clean(check['command'] or 'Not configured')} | {clean(check['status'])} | {clean(check['verification'])} | {clean(check['evidence'])} |")
        if round_result.get("fixer_evidence"):
            lines += ["", f"Fixer evidence: `{round_result['fixer_evidence']}`"]
    lines += ["", "This report covers local code and configured commands. Browser, desktop, and live provider checks require separate evidence.", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def run_loop(args: argparse.Namespace, pr_context: dict[str, Any] | None = None) -> int:
    repo = project_root(Path(args.repo).resolve())
    config = read_config(repo)
    if args.base:
        config["base_branch"] = args.base
    for role in ("reviewer", "fixer"):
        runner = getattr(args, f"{role}_runner")
        provider = getattr(args, f"{role}_provider")
        model = getattr(args, f"{role}_model")
        if runner:
            config[role]["runner"] = runner
        if provider:
            config[role]["provider"] = provider
        if model:
            config[role]["model"] = model
        if config[role]["provider"] == "ollama" and not config[role]["model"]:
            raise LoopError(f"{role} Ollama setup requires an explicit model")
        if config[role]["runner"] == "github-copilot" and config[role]["provider"] == "ollama" and not config[role]["model"].startswith("local/"):
            raise LoopError(f"{role} Copilot Ollama model must use a local/MODEL ID")
    if args.max_rounds:
        if not 1 <= args.max_rounds <= 20:
            raise LoopError("--max-rounds must be between 1 and 20")
        config["policy"]["max_rounds"] = args.max_rounds
    max_review_passes = getattr(args, "max_review_passes", None)
    if max_review_passes is not None:
        if not 1 <= max_review_passes <= 100:
            raise LoopError("--max-review-passes must be between 1 and 100")
        config["policy"]["max_review_passes"] = max_review_passes
    branch = git(repo, "branch", "--show-current")
    if not branch:
        raise LoopError("A named local branch is required")
    base = resolve_base(repo, config["base_branch"])
    if git(repo, "diff", "--name-only", "--diff-filter=U"):
        raise LoopError("Resolve merge conflicts before running the review loop")
    guide_path = (repo / config["checks"]["qa_guide"]).resolve()
    resume_source = Path(args.resume_from).resolve() if getattr(args, "resume_from", None) else None
    if resume_source and pr_context:
        raise LoopError("--resume-from is currently supported for local branch runs only")
    if resume_source and not guide_path.is_file():
        raise LoopError("The QA guide from the saved run is missing; start a new review")
    resume_result: dict[str, Any] | None = None
    resume_round = 1
    resume_prior: dict[str, Any] | None = None
    if resume_source:
        try:
            resume_result = json.loads((resume_source / "result.json").read_text(encoding="utf-8"))
            resume_round = len(resume_result["rounds"]) + 1
            if resume_round == 2:
                resume_prior = parse_review((resume_source / "round-01" / "review.json").read_text(encoding="utf-8"))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise LoopError("Resume source needs a readable result and prior review") from exc
    if args.dry_run:
        plan: dict[str, Any] = {"repo": str(repo), "branch": branch, "base": base, "config": config,
                                "qa_guide_exists": guide_path.exists()}
        if guide_path.is_file():
            prompts = review_prompts(repo, base, guide_path, resume_prior, config["reviewer"]["runner"])
            plan["review_passes_per_round"] = len(prompts)
            plan["review_prompt_chars_per_round"] = sum(map(len, prompts))
            if resume_source:
                saved = resumable_review_outputs(resume_source, repo, branch, base, config, prompts, resume_round)
                plan["resume_round"] = resume_round
                plan["reusable_review_passes"] = len(saved)
                plan["remaining_reviewer_passes"] = len(prompts) - len(saved)
        else:
            plan["review_passes_per_round"] = None
            plan["review_plan_note"] = "Create and fill the QA guide before planning reviewer passes"
        print(json.dumps(plan, indent=2))
        return 0
    if os.environ.get("CLAUDECODE") and any(config[role]["runner"] == "claude-code" for role in ("reviewer", "fixer")):
        raise LoopError("Claude Code does not allow a nested Claude CLI session. Run `review-loop run` from a separate terminal for Claude Code roles, or select Codex roles here")
    guide, created = ensure_qa_guide(repo, config["checks"]["qa_guide"])
    if created:
        print(f"Created project QA guide: {guide}. Fill in unknown project facts before live testing.")
    for role in ("reviewer", "fixer"):
        executable = {"codex": "codex", "claude-code": "claude", "opencode": "opencode", "github-copilot": "copilot"}[config[role]["runner"]]
        if not shutil.which(executable):
            raise LoopError(f"{executable} CLI is not installed or is not on PATH")
    ensure_ollama_models(config)
    saved_outputs: list[Path] = []
    saved_fingerprint: str | None = None
    if resume_source:
        prompts = review_prompts(repo, base, guide, resume_prior, config["reviewer"]["runner"])
        saved_outputs = resumable_review_outputs(resume_source, repo, branch, base, config, prompts, resume_round)
        saved_fingerprint = resume_result["final_worktree_fingerprint"]
    created_agents = ensure_opencode_agents(repo, config)
    for agent_path in created_agents:
        print(f"Created OpenCode agent profile: {agent_path}")
    run_dir = Path(args.output_dir).resolve() if args.output_dir else Path(tempfile.gettempdir()) / "review-loop" / hashlib.sha256(str(repo).encode()).hexdigest()[:12] / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8])
    if run_dir.is_relative_to(repo):
        raise LoopError("--output-dir must be outside the reviewed repository")
    run_dir.mkdir(parents=True, exist_ok=False)
    (run_dir / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    (run_dir / "review-schema.json").write_text(json.dumps(REVIEW_SCHEMA, indent=2), encoding="utf-8")
    print(f"Reviewing {branch} against {base}; artifacts: {run_dir}")
    final: dict[str, Any] = {"repo": str(repo), "branch": branch, "base": base, "status": "blocked",
                             "rounds": resume_result["rounds"] if resume_round == 2 else [], "qa_guide_created": created}
    if resume_source:
        final["resumed_from"] = str(resume_source)
        final["resumed_round"] = resume_round
        final["reused_review_passes"] = len(saved_outputs)
        print(f"Reusing {len(saved_outputs)} complete reviewer passes from {resume_source}")
    if pr_context:
        final["pr"] = pr_context
    prior: dict[str, Any] | None = resume_prior
    try:
        for number in range(resume_round, config["policy"]["max_rounds"] + 1):
            round_dir = run_dir / f"round-{number:02d}"
            round_dir.mkdir()
            if number == resume_round:
                for saved in saved_outputs:
                    for suffix in ("", ".stdout.txt", ".stderr.txt"):
                        prior_file = saved if not suffix else saved.with_name(saved.stem + suffix)
                        if prior_file.is_file():
                            shutil.copy2(prior_file, round_dir / prior_file.name)
            before_review = worktree_fingerprint(repo, base)
            before_review_files = worktree_file_state(repo)
            before_review_head = git(repo, "rev-parse", "HEAD")
            if number == resume_round and saved_fingerprint and before_review != saved_fingerprint:
                raise LoopError("The reviewed worktree changed while preparing the resumed run")
            prompts = review_prompts(repo, base, guide, prior, config["reviewer"]["runner"])
            (round_dir / "prompt-sha256.json").write_text(json.dumps([hashlib.sha256(prompt.encode("utf-8")).hexdigest() for prompt in prompts], indent=2), encoding="utf-8")
            if len(prompts) > config["policy"]["max_review_passes"]:
                raise LoopError(f"Review needs {len(prompts)} passes per round, above the configured limit of {config['policy']['max_review_passes']}. Inspect `review-loop run --dry-run`, then raise policy.max_review_passes or pass --max-review-passes if you accept the model cost")
            if len(prompts) > 1:
                print(f"Round {number}: reviewer requires {len(prompts)} bounded passes")
            findings: list[dict[str, Any]] = []
            summaries: list[str] = []
            for index, prompt in enumerate(prompts, 1):
                reused = number == resume_round and index <= len(saved_outputs)
                print(f"Round {number}: reviewer" + (f" pass {index}/{len(prompts)}" if len(prompts) > 1 else "") + (" (reused)" if reused else ""))
                output = round_dir / (f"review-{index:03d}.json" if len(prompts) > 1 else "review.json")
                raw = output.read_text(encoding="utf-8") if reused else run_agent("reviewer", config["reviewer"], prompt, repo, output, run_dir / "review-schema.json")
                after_review_head = git(repo, "rev-parse", "HEAD")
                if worktree_fingerprint(repo, base) != before_review or after_review_head != before_review_head:
                    reason, details = reviewer_worktree_change(
                        repo, before_review_files, worktree_file_state(repo), number,
                        index, len(prompts), after_review_head != before_review_head)
                    final["worktree_change"] = details
                    raise LoopError(reason)
                part = parse_review(raw)
                if part["review_status"] == "blocked":
                    raise LoopError(f"Reviewer pass {index}/{len(prompts)} could not complete: {part['summary']}")
                summaries.append(part["summary"][:500])
                for finding in part["findings"]:
                    findings.append({**finding, "id": f"P{index}-{finding['id']}"} if len(prompts) > 1 else finding)
            review = {"review_status": "complete", "summary": " | ".join(summaries), "findings": findings}
            (round_dir / "review.json").write_text(json.dumps(review, indent=2), encoding="utf-8")
            pending = outstanding(review, config["policy"])
            checks = run_checks(repo, config, round_dir) if not pending else []
            record: dict[str, Any] = {"round": number, "head": git(repo, "rev-parse", "HEAD"), "fingerprint": before_review, "review_passes": len(prompts), "findings": review["findings"], "outstanding_ids": [f["id"] for f in pending], "checks": checks}
            final["rounds"].append(record)
            if checks and worktree_fingerprint(repo, base) != before_review:
                record["check_modified_worktree"] = True
                if number == config["policy"]["max_rounds"]:
                    final["status"] = "needs_work"
                    final["reason"] = "Configured checks changed the worktree; the new state was not reviewed"
                    break
                prior = review
                continue
            if not pending and checks and all(c["status"] == "passed" for c in checks):
                final["status"] = "ready_for_merge_review"
                break
            if not pending and all(c["status"] == "untested" for c in checks):
                final["status"] = "needs_verification"
                final["reason"] = (
                    "Review found no blocking findings, but no automated tests ran because checks.commands is empty. "
                    f"Add safe project test commands under checks.commands in .review-loop.yaml, using {config['checks']['qa_guide']} as guidance, then rerun. "
                    "Tests remain untested, so this result is not a merge recommendation"
                )
                break
            if number == config["policy"]["max_rounds"]:
                limit = config["policy"]["max_rounds"]
                if pending:
                    severities = ", ".join(
                        f"{sum(f['severity'] == severity for f in pending)} {severity}"
                        for severity in ("high", "medium", "low", "very-low")
                        if any(f["severity"] == severity for f in pending)
                    )
                    final["status"] = "needs_work"
                    final["reason"] = (
                        f"Reached policy.max_rounds={limit} with {len(pending)} unresolved findings ({severities}). "
                        "Automated checks did not run because findings remain. "
                        "See the report, fix the findings or record acceptance reasons where policy allows, then rerun. "
                        "This is not ready for merge review"
                    )
                elif any(c["status"] == "failed" for c in checks):
                    failed_count = sum(c["status"] == "failed" for c in checks)
                    final["status"] = "needs_work"
                    final["reason"] = (
                        f"Reached policy.max_rounds={limit} with {failed_count} failed {'check' if failed_count == 1 else 'checks'}. "
                        "See the check evidence, fix the failures, then rerun. This is not ready for merge review"
                    )
                else:
                    final["status"] = "blocked"
                    final["reason"] = (
                        f"Reached policy.max_rounds={limit} with checks that could not complete. "
                        "See the check evidence, resolve the blocker, then rerun"
                    )
                break
            print(f"Round {number}: fixer")
            before_fix = worktree_fingerprint(repo, base)
            run_agent("fixer", config["fixer"], fixer_prompt(repo, guide, pending, checks), repo, round_dir / "fixer.txt")
            record["fixer_evidence"] = str(round_dir / "fixer.txt")
            if config["policy"]["stop_if_no_progress"] and worktree_fingerprint(repo, base) == before_fix:
                final["status"] = "needs_decision"
                final["reason"] = "Fixer made no observable branch changes"
                break
            prior = review
    except LoopError as exc:
        final["status"] = "blocked"
        final["reason"] = str(exc)
    if pr_context:
        try:
            current = view_pr(repo, pr_context["url"])
            if current["headRefOid"] != pr_context["headRefOid"] or current["baseRefOid"] != pr_context["baseRefOid"]:
                final["status"] = "blocked"
                final["reason"] = "PR head or base changed during review; rerun against the new commits"
            remote_checks = required_pr_checks(repo, pr_context["url"])
            final["remote_checks"] = remote_checks
            if final["status"] == "ready_for_merge_review":
                buckets = blocking_pr_check_buckets(remote_checks)
                if buckets & {"fail", "cancel"}:
                    final["status"] = "needs_work"
                    final["reason"] = "Required GitHub PR checks failed or were cancelled"
                elif "pending" in buckets:
                    final["status"] = "needs_verification"
                    final["reason"] = "Required GitHub PR checks are pending"
        except (LoopError, ValueError) as exc:
            final["status"] = "blocked"
            final["reason"] = f"Could not verify current PR state: {exc}"
    final["final_head"] = git(repo, "rev-parse", "HEAD")
    final["final_worktree_fingerprint"] = worktree_fingerprint(repo, base)
    if pr_context:
        pr_context["unpublishedChanges"] = bool(git(repo, "status", "--porcelain"))
    (run_dir / "result.json").write_text(json.dumps(final, indent=2), encoding="utf-8")
    write_report(final, run_dir / "report.md")
    latest = final["rounds"][-1] if final["rounds"] else None
    print(json.dumps({"status": final["status"], "reason": final.get("reason"), "rounds": len(final["rounds"]), "review_passes": latest["review_passes"] if latest else 0, "outstanding": latest["outstanding_ids"] if latest else [], "checks": latest["checks"] if latest else [], "report": str(run_dir / "report.md"), "result": str(run_dir / "result.json"), "pr_checkout": pr_context["checkout"] if pr_context else None}, indent=2))
    return 0 if final["status"] == "ready_for_merge_review" else 2


def run_pr(args: argparse.Namespace) -> int:
    if args.base:
        raise LoopError("--base cannot be combined with --pr; the PR base commit is pinned automatically")
    source = Path(args.repo).resolve()
    if args.pr.isdigit():
        source = project_root(source)
    pr = view_pr(source, args.pr)
    if args.dry_run:
        print(json.dumps({"pr": pr["url"], "head": pr["headRefOid"], "base": pr["baseRefOid"], "isolated_checkout": "planned", "agent_runs": "not started"}, indent=2))
        return 0
    checkout, pr = prepare_pr_checkout(source, args.pr)
    args.repo = str(checkout)
    args.base = pr["baseBranch"]
    return run_loop(args, pr)


def pr_comment_body(final: dict[str, Any]) -> str:
    pr = final["pr"]
    latest = final["rounds"][-1] if final["rounds"] else None
    lines = ["## Local review-loop result", "", f"Status: **{final['status']}**", f"Reviewed head: `{pr['headRefOid']}`", f"Reviewed base: `{pr['baseRefOid']}`"]
    if pr.get("publishedHeadOid"):
        lines.append(f"Fixes pushed at: `{pr['publishedHeadOid']}`")
    elif pr.get("unpublishedChanges"):
        lines.append("Local fixes remain unpublished in the isolated checkout; the GitHub PR does not include them.")
    if final.get("reason"):
        lines.append(f"Reason: {final['reason']}")
    lines += ["", "### Latest findings", ""]
    if latest and latest["findings"]:
        for finding in latest["findings"]:
            lines.append(f"- **{finding['severity']}** `{finding['path']}`: {finding['summary']} — {finding['evidence'][:500]}")
    else:
        lines.append("- No findings reported.")
    lines += ["", "### Checks", ""]
    if latest:
        for check in latest["checks"]:
            lines.append(f"- **{check['status']}** ({check['verification']}): `{check['command'] or 'No configured command'}`")
    for check in final.get("remote_checks", []):
        if isinstance(check, dict):
            lines.append(f"- GitHub required check **{check.get('bucket', 'unknown')}**: {check.get('name', 'unnamed')}")
    lines += ["", "Local automated checks are synthetic unless marked live with separate evidence. Browser, desktop, and live provider checks are not implied by this result. This comment is a report, not a GitHub approval or merge action.", ""]
    return "\n".join(lines)


def publish_pr(args: argparse.Namespace) -> int:
    if not args.yes or not (args.push_fixes or args.post_report):
        raise LoopError("Publish requires --yes and at least one of --push-fixes or --post-report")
    result_path = Path(args.result).resolve()
    final = json.loads(result_path.read_text(encoding="utf-8"))
    pr = final.get("pr")
    if not isinstance(pr, dict) or not pr.get("checkout"):
        raise LoopError("Result is not from a PR run")
    checkout = project_root(Path(pr["checkout"]))
    expected = pr.get("publishedHeadOid") or pr["headRefOid"]
    current = view_pr(checkout, pr["url"])
    if current.get("state") not in (None, "OPEN"):
        raise LoopError("PR is no longer open")
    if current["headRefOid"] != expected or current["baseRefOid"] != pr["baseRefOid"]:
        raise LoopError("PR head or base changed since the review; rerun before publishing")
    if final["status"] == "ready_for_merge_review" and blocking_pr_check_buckets(required_pr_checks(checkout, pr["url"])):
        raise LoopError("Required GitHub PR checks changed since the review; rerun before publishing")
    if args.push_fixes:
        if final["status"] != "ready_for_merge_review":
            raise LoopError("Fixes can be pushed only from a ready_for_merge_review result")
        if pr.get("publishedHeadOid"):
            raise LoopError("This result already records a pushed commit")
        if git(checkout, "rev-parse", "HEAD") != pr["headRefOid"]:
            raise LoopError("Isolated checkout HEAD changed since the review")
        if worktree_fingerprint(checkout, pr["baseBranch"]) != final["final_worktree_fingerprint"]:
            raise LoopError("Isolated checkout changed since the review; rerun before pushing")
        if not git(checkout, "status", "--porcelain"):
            raise LoopError("No local fixes to push")
        if not current.get("headRepoUrl") or current["headRepoUrl"] != pr.get("headRepoUrl"):
            raise LoopError("PR head repository changed or is unavailable for push")
        git(checkout, "add", "--all")
        git(checkout, "commit", "-m", f"Apply review-loop fixes for PR #{pr['number']}")
        new_head = git(checkout, "rev-parse", "HEAD")
        git(checkout, "push", current["headRepoUrl"], f"HEAD:refs/heads/{pr['headRefName']}")
        pr["publishedHeadOid"] = new_head
        pr["unpublishedChanges"] = False
        result_path.write_text(json.dumps(final, indent=2), encoding="utf-8")
        expected = new_head
        print(f"Pushed reviewed fixes at {new_head}")
    if args.post_report:
        if pr.get("reportPosted"):
            raise LoopError("This result already records a posted PR report")
        for attempt in range(5):
            current = view_pr(checkout, pr["url"])
            if current["headRefOid"] == expected and current["baseRefOid"] == pr["baseRefOid"]:
                break
            if not (pr.get("publishedHeadOid") and current["headRefOid"] == pr["headRefOid"] and current["baseRefOid"] == pr["baseRefOid"] and attempt < 4):
                raise LoopError("PR changed before report publication; review the new state first")
            time.sleep(1)
        else:
            raise LoopError("GitHub did not confirm the pushed PR head before report publication")
        body_path = result_path.parent / "pr-comment.md"
        body_path.write_text(pr_comment_body(final), encoding="utf-8")
        gh(checkout, "pr", "comment", pr["url"], "--body-file", str(body_path))
        pr["reportPosted"] = True
        result_path.write_text(json.dumps(final, indent=2), encoding="utf-8")
        print(f"Posted one final report to {pr['url']}")
    return 0


def init_config(args: argparse.Namespace) -> int:
    repo = project_root(Path(args.repo).resolve())
    path = repo / ".review-loop.yaml"
    if path.exists():
        raise LoopError(f"Configuration already exists: {path}")
    config = json.loads(json.dumps(DEFAULTS))
    config["base_branch"] = resolve_base(repo, None)
    if not args.yes and sys.stdin.isatty():
        for role in ("reviewer", "fixer"):
            runner = input(f"{role.title()} runner [codex/claude-code/opencode/github-copilot] (codex): ").strip() or "codex"
            if runner not in RUNNERS:
                raise LoopError(f"Unknown runner: {runner}")
            config[role]["runner"] = runner
            provider = input(f"{role.title()} provider [default/ollama] (default): ").strip() or "default"
            if provider not in {"default", "ollama"}:
                raise LoopError(f"Unknown provider: {provider}")
            config[role]["provider"] = provider
            config[role]["model"] = input(f"{role.title()} model (blank uses CLI default): ").strip() or None
            if config[role]["provider"] == "ollama" and not config[role]["model"]:
                raise LoopError(f"{role} needs an installed Ollama model name")
        rounds = input("Maximum rounds (4): ").strip()
        if rounds:
            config["policy"]["max_rounds"] = int(rounds)
        if not 1 <= config["policy"]["max_rounds"] <= 20:
            raise LoopError("Maximum rounds must be between 1 and 20")
    lines = [
        "# Optional project settings for `review-loop run`; omit this file to use defaults.",
        "# Run commands from the project root. Edit the QA guide before live testing.",
        "# Configuration format version. Keep at 1 for this controller.",
        "version: 1",
        "# Local branch to compare with the current branch (usually main or master).",
        f"base_branch: {config['base_branch']}",
    ]
    for role in ("reviewer", "fixer"):
        model = json.dumps(config[role]["model"])
        lines += [
            f"# {role.title()}: {'reads and reports findings' if role == 'reviewer' else 'edits files to address findings'}.",
            f"{role}:",
            "  # Installed CLI: codex, claude-code, opencode, or github-copilot.",
            f"  runner: {config[role]['runner']}",
            "  # default uses the CLI's provider; ollama uses a local Ollama model.",
            f"  provider: {config[role]['provider']}",
            "  # null uses the CLI's configured model. Ollama requires an installed model",
            "  # from `ollama list` (for Copilot, use its local/MODEL ID).",
            f"  model: {model}",
        ]
    lines += [
        "# Decide which findings prevent a ready-for-merge-review recommendation.",
        "policy:",
        "  # These findings must be fixed; never accept them with a reason alone.",
        "  blocking_severities: [high, medium]",
        "  # These may remain only with a specific recorded acceptance reason.",
        "  # Together, the two lists must cover high, medium, low, and very-low.",
        "  allow_with_recorded_reason: [low, very-low]",
        "  # Maximum reviewer/fixer cycles, from 1 to 20.",
        f"  max_rounds: {config['policy']['max_rounds']}",
        "  # Maximum model review calls per round; increase only after a dry run.",
        "  max_review_passes: 8",
        "  # Stop when the fixer makes no observable file changes.",
        "  stop_if_no_progress: true",
        "# Run safe, project-specific checks after a review has no blocking findings.",
        "checks:",
        "  # Project QA instructions; created with unknown facts if absent.",
        "  qa_guide: docs/qa.md",
        "  # Commands run from the project root in the OS's default shell.",
        "  # An empty list leaves checks untested and prevents a ready recommendation.",
        "  commands: []",
        "  # To add a check, replace [] with the indented entries below:",
        "  #   - command: dotnet test",
        "  #     verification: synthetic  # Fixture or local test; use live only for an authorized live check.",
        "  # Maximum seconds for each command before it fails.",
        "  timeout_seconds: 900",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    guide, created = ensure_qa_guide(repo, "docs/qa.md")
    print(f"Created {path}")
    if created:
        print(f"Created {guide}; replace unknown project facts before live testing")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="Create optional project configuration and a QA guide")
    init.add_argument("--repo", default=".")
    init.add_argument("--yes", action="store_true", help="Use default choices without prompts")
    run = sub.add_parser("run", help="Run local review and fix rounds")
    run.add_argument("--repo", default=".")
    run.add_argument("--pr", help="GitHub PR number or URL; review in an isolated checkout")
    run.add_argument("--base")
    run.add_argument("--reviewer-runner", choices=sorted(RUNNERS))
    run.add_argument("--reviewer-provider", choices=["default", "ollama"])
    run.add_argument("--reviewer-model")
    run.add_argument("--fixer-runner", choices=sorted(RUNNERS))
    run.add_argument("--fixer-provider", choices=["default", "ollama"])
    run.add_argument("--fixer-model")
    run.add_argument("--max-rounds", type=int)
    run.add_argument("--max-review-passes", type=int, help="Maximum reviewer passes per round (default: 8)")
    run.add_argument("--resume-from", help="Reuse completed first- or second-round reviewer passes from a blocked local run directory if the reviewed state is unchanged")
    run.add_argument("--output-dir", help="New directory outside the reviewed repo for evidence")
    run.add_argument("--dry-run", action="store_true", help="Show resolved configuration without starting agents or writing files")
    publish = sub.add_parser("publish", help="Explicitly push reviewed PR fixes or post one final report")
    publish.add_argument("--result", required=True, help="result.json from a PR run")
    publish.add_argument("--push-fixes", action="store_true")
    publish.add_argument("--post-report", action="store_true")
    publish.add_argument("--yes", action="store_true", help="Confirm remote changes")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            return init_config(args)
        if args.command == "publish":
            return publish_pr(args)
        if args.resume_from and (args.pr or args.output_dir):
            raise LoopError("--resume-from cannot be combined with --pr or --output-dir")
        return run_pr(args) if args.pr else run_loop(args)
    except (LoopError, ValueError, OSError, KeyError) as exc:
        print(f"review-loop: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
