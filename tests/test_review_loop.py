"""Behavior checks for the local controller without paid model calls."""

from contextlib import redirect_stdout
import importlib.util
import io
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "review-loop" / "scripts" / "review_loop.py"
SPEC = importlib.util.spec_from_file_location("review_loop", SCRIPT)
assert SPEC and SPEC.loader
review_loop = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review_loop)


def git(repo: Path, *args: str) -> None:
    result = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr}")


class ReviewLoopTests(unittest.TestCase):
    def test_pr_head_url_uses_repository_name_when_gh_omits_url(self) -> None:
        payload = {"number": 1, "url": "https://github.com/test/project/pull/1", "baseRefName": "main", "baseRefOid": "base", "headRefName": "feature", "headRefOid": "head", "headRepository": {"nameWithOwner": "other/project"}, "state": "OPEN"}
        with patch.object(review_loop, "gh", return_value=json.dumps(payload)):
            pr = review_loop.view_pr(Path.cwd(), payload["url"])
        self.assertEqual(pr["headRepoUrl"], "https://github.com/other/project")

    def test_reviewer_json_with_short_preamble_is_accepted(self) -> None:
        raw = 'The working tree has the fix.\n\n{"review_status":"complete","summary":"Verified corrected code","findings":[]}'
        self.assertEqual(review_loop.parse_review(raw)["review_status"], "complete")

    def test_reviewer_json_with_preamble_and_code_fence_is_accepted(self) -> None:
        raw = 'Review complete.\n\n```json\n{"review_status":"complete","summary":"Inspected this pass","findings":[]}\n```'
        self.assertEqual(review_loop.parse_review(raw)["summary"], "Inspected this pass")

    def test_reviewer_text_after_json_is_rejected(self) -> None:
        raw = '{"review_status":"complete","summary":"Verified corrected code","findings":[]}\nExtra claim'
        with self.assertRaisesRegex(review_loop.LoopError, "text after"):
            review_loop.parse_review(raw)

    def test_reviewer_text_after_code_fence_is_rejected(self) -> None:
        raw = '```json\n{"review_status":"complete","summary":"Inspected this pass","findings":[]}\n```\nExtra claim'
        with self.assertRaisesRegex(review_loop.LoopError, "text after"):
            review_loop.parse_review(raw)

    def test_claude_usage_limit_is_reported_from_saved_stdout(self) -> None:
        result = subprocess.CompletedProcess(["claude"], 1, "You've hit your 5-hour limit · resets 1pm\n", "")
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "review-009.json"
            with patch.object(review_loop.shutil, "which", return_value="claude"), patch.object(review_loop.subprocess, "run", return_value=result):
                with self.assertRaisesRegex(review_loop.LoopError, "usage limit"):
                    review_loop.run_agent("reviewer", {"runner": "claude-code", "provider": "default", "model": None}, "Review", self.repo, output)
            self.assertIn("5-hour limit", (output.parent / "review-009.stdout.txt").read_text(encoding="utf-8"))

    def test_no_github_checks_is_an_empty_list(self) -> None:
        completed = subprocess.CompletedProcess(["gh", "pr", "checks"], 1, "", "no checks reported on the 'pilot' branch\n")
        with patch.object(review_loop.shutil, "which", return_value="gh"), patch.object(review_loop.subprocess, "run", return_value=completed):
            self.assertEqual(review_loop.required_pr_checks(Path.cwd(), "https://github.com/test/project/pull/1"), [])

    def test_no_required_github_checks_is_an_empty_list(self) -> None:
        completed = subprocess.CompletedProcess(["gh", "pr", "checks"], 1, "", "no required checks reported on the 'feature' branch\n")
        with patch.object(review_loop.shutil, "which", return_value="gh"), patch.object(review_loop.subprocess, "run", return_value=completed):
            self.assertEqual(review_loop.required_pr_checks(Path.cwd(), "https://github.com/test/project/pull/1"), [])

    def test_other_github_checks_error_is_not_treated_as_empty(self) -> None:
        completed = subprocess.CompletedProcess(["gh", "pr", "checks"], 1, "", "HTTP 403: forbidden\n")
        with patch.object(review_loop.shutil, "which", return_value="gh"), patch.object(review_loop.subprocess, "run", return_value=completed):
            with self.assertRaisesRegex(review_loop.LoopError, "HTTP 403"):
                review_loop.required_pr_checks(Path.cwd(), "https://github.com/test/project/pull/1")

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp.name)
        git(self.repo, "init", "-b", "main")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.com")
        (self.repo / "app.txt").write_text("old\n", encoding="utf-8")
        git(self.repo, "add", "app.txt")
        git(self.repo, "commit", "-m", "baseline")
        git(self.repo, "switch", "-c", "feature")
        (self.repo / "app.txt").write_text("bug\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def args(self) -> list[str]:
        return ["run", "--repo", str(self.repo)]

    def test_missing_qa_guide_is_created_and_untested_checks_block_ready(self) -> None:
        def fake_agent(role, settings, prompt, repo, output, schema=None):
            output.write_text('{"review_status":"complete","summary":"No findings","findings":[]}', encoding="utf-8")
            return output.read_text(encoding="utf-8")

        with patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"):
            code = review_loop.main(self.args())
        self.assertEqual(code, 2)
        self.assertTrue((self.repo / "docs" / "qa.md").is_file())

    def test_round_limit_explains_outstanding_findings_and_skipped_checks(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["policy"]["max_rounds"] = 1

        def fake_agent(role, settings, prompt, repo, output, schema=None):
            raw = json.dumps({"review_status": "complete", "summary": "Two findings", "findings": [
                {"id": "R1", "severity": "low", "path": "app.txt", "line": 1, "summary": "First issue", "evidence": "Observed in source", "accepted_reason": ""},
                {"id": "R2", "severity": "very-low", "path": "app.txt", "line": 1, "summary": "Second issue", "evidence": "Observed in source", "accepted_reason": ""},
            ]})
            output.write_text(raw, encoding="utf-8")
            return raw

        with tempfile.TemporaryDirectory() as artifacts:
            output_dir = Path(artifacts) / "result"
            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"):
                code = review_loop.main(self.args() + ["--output-dir", str(output_dir)])
            self.assertEqual(code, 2)
            result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "needs_work")
            self.assertIn("policy.max_rounds=1", result["reason"])
            self.assertIn("2 unresolved findings (1 low, 1 very-low)", result["reason"])
            self.assertIn("Automated checks did not run", result["reason"])
            self.assertIn("not ready for merge review", result["reason"])
            self.assertEqual(result["rounds"][-1]["checks"], [])
            self.assertIn(result["reason"], (output_dir / "report.md").read_text(encoding="utf-8"))

    def test_round_limit_explains_failed_checks(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["policy"]["max_rounds"] = 1
        config["checks"]["commands"] = [{"command": "git diff --no-such-option", "verification": "synthetic"}]

        def fake_agent(role, settings, prompt, repo, output, schema=None):
            raw = '{"review_status":"complete","summary":"No findings","findings":[]}'
            output.write_text(raw, encoding="utf-8")
            return raw

        with tempfile.TemporaryDirectory() as artifacts:
            output_dir = Path(artifacts) / "result"
            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"):
                code = review_loop.main(self.args() + ["--output-dir", str(output_dir)])
            self.assertEqual(code, 2)
            result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "needs_work")
            self.assertIn("policy.max_rounds=1 with 1 failed check", result["reason"])
            self.assertIn("check evidence", result["reason"])
            self.assertEqual(result["rounds"][-1]["checks"][0]["status"], "failed")

    def test_incomplete_reviewer_cannot_be_treated_as_clean(self) -> None:
        def fake_agent(role, settings, prompt, repo, output, schema=None):
            raw = '{"review_status":"blocked","summary":"Could not read source","findings":[]}'
            output.write_text(raw, encoding="utf-8")
            return raw

        with patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"), patch.object(review_loop, "run_checks") as checks:
            code = review_loop.main(self.args())
        self.assertEqual(code, 2)
        checks.assert_not_called()

    def test_init_creates_optional_yaml_and_qa_guide(self) -> None:
        code = review_loop.main(["init", "--repo", str(self.repo), "--yes"])
        self.assertEqual(code, 0)
        generated = (self.repo / ".review-loop.yaml").read_text(encoding="utf-8")
        self.assertIn("# Installed CLI: codex, claude-code, opencode, or github-copilot.", generated)
        self.assertIn("# An empty list leaves checks untested", generated)
        self.assertIn("# Maximum seconds for each command", generated)
        self.assertIn("max_review_passes: 8", generated)
        self.assertTrue((self.repo / "docs" / "qa.md").is_file())
        config = review_loop.read_config(self.repo)
        self.assertEqual(config["reviewer"]["runner"], "codex")
        self.assertEqual(config["checks"]["commands"], [])

    def test_large_diff_uses_bounded_review_passes_and_combines_findings(self) -> None:
        (self.repo / "app.txt").write_text("first-marker\n" + "changed line\n" * 18_000 + "last-marker\n", encoding="utf-8")
        guide = self.repo / "docs" / "qa.md"
        guide.parent.mkdir()
        guide.write_text("# QA\nSafe local checks only.\n", encoding="utf-8")
        prompts = review_loop.review_prompts(self.repo, "main", guide, None, "codex")
        self.assertGreater(len(prompts), 1)
        self.assertTrue(all(len(prompt) <= 150_000 for prompt in prompts))
        self.assertIn("first-marker", "".join(prompts))
        self.assertIn("last-marker", "".join(prompts))
        self.assertEqual("".join(prompts).count("+changed line"), 18_000)

        dry_args = review_loop.argparse.Namespace(repo=str(self.repo), base=None, reviewer_runner=None,
                                                  reviewer_provider=None, reviewer_model=None, fixer_runner=None,
                                                  fixer_provider=None, fixer_model=None, max_rounds=None,
                                                  dry_run=True, output_dir=None)
        captured = io.StringIO()
        with patch.object(review_loop, "read_config", return_value=review_loop.DEFAULTS), patch.object(review_loop, "run_agent") as agent, redirect_stdout(captured):
            self.assertEqual(review_loop.run_loop(dry_args), 0)
            agent.assert_not_called()
        self.assertEqual(json.loads(captured.getvalue())["review_passes_per_round"], len(prompts))

        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["checks"]["commands"] = [{"command": "git diff --check", "verification": "synthetic"}]
        calls = []

        def fake_agent(role, settings, prompt, repo, output, schema=None):
            calls.append(output.name)
            findings = ([{"id": "R1", "severity": "low", "path": "app.txt", "line": 1,
                          "summary": "Known fixture detail", "evidence": "first-marker is present",
                          "accepted_reason": "Expected for this synthetic fixture"}] if len(calls) == 1 else [])
            raw = json.dumps({"review_status": "complete", "summary": "Pass inspected", "findings": findings})
            output.write_text(raw, encoding="utf-8")
            return raw

        with tempfile.TemporaryDirectory() as temporary:
            output_dir = Path(temporary) / "result"
            args = review_loop.argparse.Namespace(repo=str(self.repo), base=None, reviewer_runner=None,
                                                   reviewer_provider=None, reviewer_model=None, fixer_runner=None,
                                                   fixer_provider=None, fixer_model=None, max_rounds=None,
                                                   dry_run=False, output_dir=str(output_dir))
            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"):
                code = review_loop.run_loop(args)
            self.assertEqual(code, 0)
            self.assertEqual(len(calls), len(prompts))
            result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["rounds"][0]["review_passes"], len(prompts))
            self.assertEqual(result["rounds"][0]["findings"][0]["id"], "P1-R1")

    def test_second_round_bounds_repeated_context_without_dropping_diff(self) -> None:
        (self.repo / "app.txt").write_text("changed line\n" * 20_000, encoding="utf-8")
        guide = self.repo / "docs" / "qa.md"
        guide.parent.mkdir()
        guide.write_text("QA rule and safe checks.\n" * 850, encoding="utf-8")
        findings = []
        for index in range(10):
            name = f"untracked-{index:02d}.md"
            (self.repo / name).write_text("project note\n" * 1_000, encoding="utf-8")
            findings.append({"path": name, "id": f"R{index}", "severity": "low",
                             "line": 1, "summary": "Inspect this file", "evidence": "Relevant source",
                             "accepted_reason": ""})
        prior = {"review_status": "complete", "summary": "Previous findings", "findings": findings}
        prompts = review_loop.review_prompts(self.repo, "main", guide, prior, "claude-code")
        self.assertGreater(len(prompts), 1)
        self.assertTrue(all(len(prompt) <= 150_000 for prompt in prompts))
        self.assertEqual("".join(prompts).count("+changed line"), 20_000)
        self.assertIn("[Excerpt truncated; inspect the file before concluding.]", prompts[0])

    def test_blocked_review_pass_cannot_clear_partial_large_review(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["checks"]["commands"] = [{"command": "git diff --check", "verification": "synthetic"}]
        calls = []

        def fake_agent(role, settings, prompt, repo, output, schema=None):
            calls.append(output.name)
            status = "complete" if len(calls) == 1 else "blocked"
            raw = json.dumps({"review_status": status, "summary": "Cannot inspect second part" if status == "blocked" else "First part inspected", "findings": []})
            output.write_text(raw, encoding="utf-8")
            return raw

        with tempfile.TemporaryDirectory() as temporary:
            output_dir = Path(temporary) / "result"
            args = review_loop.argparse.Namespace(repo=str(self.repo), base=None, reviewer_runner=None,
                                                   reviewer_provider=None, reviewer_model=None, fixer_runner=None,
                                                   fixer_provider=None, fixer_model=None, max_rounds=None,
                                                   dry_run=False, output_dir=str(output_dir))
            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "review_prompts", return_value=["first", "second"]), patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop, "run_checks") as checks, patch.object(review_loop.shutil, "which", return_value="fake"):
                code = review_loop.run_loop(args)
            self.assertEqual(code, 2)
            checks.assert_not_called()
            result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "blocked")
            self.assertIn("pass 2/2", result["reason"])
            self.assertEqual(result["rounds"], [])

    def test_review_worktree_change_names_files_without_attributing_writer(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        review = '{"review_status":"complete","summary":"Inspected pass","findings":[]}'

        def changed_during_review(role, settings, prompt, repo, output, schema=None):
            (repo / "app.txt").write_text("edited while review was running\n", encoding="utf-8")
            (repo / "new-note.md").write_text("new file\n", encoding="utf-8")
            output.write_text(review, encoding="utf-8")
            return review

        with tempfile.TemporaryDirectory() as temporary:
            output_dir = Path(temporary) / "result"
            args = review_loop.argparse.Namespace(repo=str(self.repo), base=None, reviewer_runner=None,
                reviewer_provider=None, reviewer_model=None, fixer_runner=None, fixer_provider=None,
                fixer_model=None, max_rounds=None, max_review_passes=None, dry_run=False,
                output_dir=str(output_dir), resume_from=None)
            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "run_agent", side_effect=changed_during_review), patch.object(review_loop.shutil, "which", return_value="fake"), redirect_stdout(io.StringIO()):
                self.assertEqual(review_loop.run_loop(args), 2)
            result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "blocked")
            self.assertIn("read-only reviewer pass 1/1", result["reason"])
            self.assertIn("cannot identify which process", result["reason"])
            self.assertIn("app.txt", result["reason"])
            self.assertEqual(result["worktree_change"]["changed_count"], 2)
            self.assertEqual(result["worktree_change"]["changed_paths"], ["app.txt", "new-note.md"])
            report = (output_dir / "report.md").read_text(encoding="utf-8")
            self.assertIn("## Repository changed during review", report)
            self.assertIn("`new-note.md`", report)

    def test_review_pass_limit_stops_before_model_call(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output_dir = Path(temporary) / "result"
            args = review_loop.argparse.Namespace(repo=str(self.repo), base=None, reviewer_runner=None,
                                                   reviewer_provider=None, reviewer_model=None, fixer_runner=None,
                                                   fixer_provider=None, fixer_model=None, max_rounds=None,
                                                   max_review_passes=None, dry_run=False, output_dir=str(output_dir))
            with patch.object(review_loop, "review_prompts", return_value=["pass"] * 9), patch.object(review_loop, "run_agent") as agent, patch.object(review_loop.shutil, "which", return_value="fake"):
                code = review_loop.run_loop(args)
            self.assertEqual(code, 2)
            agent.assert_not_called()
            result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
            self.assertIn("needs 9 passes", result["reason"])
            self.assertIn("--max-review-passes", result["reason"])

    def test_resume_reuses_only_complete_passes_from_unchanged_worktree(self) -> None:
        guide = self.repo / "docs" / "qa.md"
        guide.parent.mkdir()
        guide.write_text("# QA\nSynthetic checks only.\n", encoding="utf-8")
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["policy"]["max_review_passes"] = 3
        review = '{"review_status":"complete","summary":"Inspected pass","findings":[]}'
        with tempfile.TemporaryDirectory() as temporary:
            previous = Path(temporary) / "previous"
            prior_round = previous / "round-01"
            prior_round.mkdir(parents=True)
            (previous / "config.json").write_text(json.dumps(config), encoding="utf-8")
            (previous / "result.json").write_text(json.dumps({
                "repo": str(self.repo), "branch": "feature", "base": "main", "status": "blocked", "reason": "Reviewer included text after the JSON result", "rounds": [],
                "final_head": review_loop.git(self.repo, "rev-parse", "HEAD"),
                "final_worktree_fingerprint": review_loop.worktree_fingerprint(self.repo, "main"),
            }), encoding="utf-8")
            (prior_round / "review-001.json").write_text(review, encoding="utf-8")
            (prior_round / "review-002.json").write_text("Checked source.\n```json\n" + review + "\n```", encoding="utf-8")
            calls = []

            def fake_agent(role, settings, prompt, repo, output, schema=None):
                calls.append(output.name)
                output.write_text(review, encoding="utf-8")
                return review

            args = review_loop.argparse.Namespace(repo=str(self.repo), base=None, reviewer_runner=None,
                reviewer_provider=None, reviewer_model=None, fixer_runner=None, fixer_provider=None,
                fixer_model=None, max_rounds=None, max_review_passes=None, dry_run=False, output_dir=None,
                resume_from=str(previous))
            args.dry_run = True
            preview = io.StringIO()
            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "review_prompts", return_value=["first", "second", "third"]), patch.object(review_loop, "run_agent") as agent, redirect_stdout(preview):
                self.assertEqual(review_loop.run_loop(args), 0)
                agent.assert_not_called()
            self.assertEqual(json.loads(preview.getvalue())["remaining_reviewer_passes"], 1)
            args.dry_run = False
            captured = io.StringIO()
            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "review_prompts", return_value=["first", "second", "third"]), patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"), patch.object(review_loop.tempfile, "gettempdir", return_value=temporary), redirect_stdout(captured):
                self.assertEqual(review_loop.run_loop(args), 2)
            self.assertEqual(calls, ["review-003.json"])
            self.assertIn("Reusing 2 complete reviewer passes", captured.getvalue())
            result_files = list((Path(temporary) / "review-loop").rglob("result.json"))
            self.assertEqual(len(result_files), 1)
            result = json.loads(result_files[0].read_text(encoding="utf-8"))
            self.assertEqual(result["reused_review_passes"], 2)
            self.assertEqual(result["status"], "needs_verification")
            self.assertIn("no automated tests ran", result["reason"])
            self.assertIn("checks.commands in .review-loop.yaml", result["reason"])
            self.assertIn("not a merge recommendation", result["reason"])
            self.assertEqual(result["rounds"][-1]["checks"][0]["status"], "untested")
            self.assertIn("no automated tests ran", result["rounds"][-1]["checks"][0]["evidence"])

            (prior_round / "prompt-sha256.json").write_text(json.dumps(["wrong"] * 3), encoding="utf-8")
            with self.assertRaisesRegex(review_loop.LoopError, "prompts changed"):
                review_loop.resumable_review_outputs(previous, self.repo, "feature", "main", config, ["first", "second", "third"])
            (prior_round / "prompt-sha256.json").unlink()

            (self.repo / "app.txt").write_text("changed after saved review\n", encoding="utf-8")
            with self.assertRaisesRegex(review_loop.LoopError, "worktree changed"):
                review_loop.resumable_review_outputs(previous, self.repo, "feature", "main", config, ["first", "second", "third"])

    def test_resume_second_round_reuses_valid_passes_after_invalid_json(self) -> None:
        guide = self.repo / "docs" / "qa.md"
        guide.parent.mkdir()
        guide.write_text("# QA\nSynthetic checks only.\n", encoding="utf-8")
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["policy"]["max_rounds"] = 2
        finding = {"id": "R1", "severity": "medium", "path": "app.txt", "line": 1,
                   "summary": "Defect", "evidence": "Current source contains the defect", "accepted_reason": ""}
        first_review = {"review_status": "complete", "summary": "First round", "findings": [finding]}
        clean_review = '{"review_status":"complete","summary":"Inspected pass","findings":[]}'
        with tempfile.TemporaryDirectory() as temporary:
            previous = Path(temporary) / "previous"
            first_dir = previous / "round-01"
            second_dir = previous / "round-02"
            first_dir.mkdir(parents=True)
            second_dir.mkdir()
            fixer = first_dir / "fixer.txt"
            fixer.write_text("Applied a fix", encoding="utf-8")
            (first_dir / "review.json").write_text(json.dumps(first_review), encoding="utf-8")
            (second_dir / "prompt-sha256.json").write_text(json.dumps([
                hashlib.sha256(prompt.encode("utf-8")).hexdigest()
                for prompt in ("first", "second", "third")
            ]), encoding="utf-8")
            (second_dir / "review-001.json").write_text(clean_review, encoding="utf-8")
            (second_dir / "review-002.json").write_text(clean_review, encoding="utf-8")
            (second_dir / "review-003.json").write_text(clean_review + "\n" + clean_review, encoding="utf-8")
            (previous / "config.json").write_text(json.dumps(config), encoding="utf-8")
            (previous / "result.json").write_text(json.dumps({
                "repo": str(self.repo), "branch": "feature", "base": "main", "status": "blocked",
                "reason": "Reviewer did not return valid JSON", "rounds": [{"round": 1,
                    "head": review_loop.git(self.repo, "rev-parse", "HEAD"),
                    "fingerprint": review_loop.worktree_fingerprint(self.repo, "main"),
                    "review_passes": 1, "findings": [finding], "outstanding_ids": ["R1"],
                    "checks": [], "fixer_evidence": str(fixer)}],
                "final_head": review_loop.git(self.repo, "rev-parse", "HEAD"),
                "final_worktree_fingerprint": review_loop.worktree_fingerprint(self.repo, "main"),
            }), encoding="utf-8")
            args = review_loop.argparse.Namespace(repo=str(self.repo), base=None, reviewer_runner=None,
                reviewer_provider=None, reviewer_model=None, fixer_runner=None, fixer_provider=None,
                fixer_model=None, max_rounds=None, max_review_passes=None, dry_run=True, output_dir=None,
                resume_from=str(previous))
            calls = []

            def fake_agent(role, settings, prompt, repo, output, schema=None):
                calls.append(output.name)
                output.write_text(clean_review, encoding="utf-8")
                return clean_review

            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "review_prompts", return_value=["first", "second", "third"]), patch.object(review_loop, "run_agent") as agent, redirect_stdout(io.StringIO()) as preview:
                self.assertEqual(review_loop.run_loop(args), 0)
                agent.assert_not_called()
            self.assertEqual(json.loads(preview.getvalue())["resume_round"], 2)
            self.assertEqual(json.loads(preview.getvalue())["reusable_review_passes"], 2)
            args.dry_run = False
            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "review_prompts", return_value=["first", "second", "third"]), patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"), patch.object(review_loop.tempfile, "gettempdir", return_value=temporary), redirect_stdout(io.StringIO()):
                self.assertEqual(review_loop.run_loop(args), 2)
            self.assertEqual(calls, ["review-003.json"])
            result = json.loads(next((Path(temporary) / "review-loop").rglob("result.json")).read_text(encoding="utf-8"))
            self.assertEqual(result["resumed_round"], 2)
            self.assertEqual(result["reused_review_passes"], 2)
            self.assertEqual(len(result["rounds"]), 2)
            self.assertEqual(result["status"], "needs_verification")
            for index in range(1, 4):
                (second_dir / f"review-{index:03d}.json").unlink()
            self.assertEqual(review_loop.resumable_review_outputs(
                previous, self.repo, "feature", "main", config,
                ["first", "second", "third"], round_number=2), [])
            (second_dir / "prompt-sha256.json").unlink()
            saved_result = json.loads((previous / "result.json").read_text(encoding="utf-8"))
            saved_result["reason"] = "Review context is too large; split the branch or reduce the QA guide before reviewing"
            (previous / "result.json").write_text(json.dumps(saved_result), encoding="utf-8")
            self.assertEqual(review_loop.resumable_review_outputs(
                previous, self.repo, "feature", "main", config,
                ["first", "second", "third"], round_number=2), [])
            saved_result["reason"] = "Shared reviewer context is 180,000 characters before the branch diff (limit 150,000)"
            (previous / "result.json").write_text(json.dumps(saved_result), encoding="utf-8")
            self.assertEqual(review_loop.resumable_review_outputs(
                previous, self.repo, "feature", "main", config,
                ["first", "second", "third"], round_number=2), [])

    def test_finding_is_fixed_and_re_reviewed_before_ready(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["checks"]["commands"] = [{"command": "git diff --check", "verification": "synthetic"}]
        calls = []

        def fake_agent(role, settings, prompt, repo, output, schema=None):
            calls.append(role)
            if role == "fixer":
                (repo / "app.txt").write_text("fixed\n", encoding="utf-8")
                raw = "Fixed the defect"
            elif calls.count("reviewer") == 1:
                raw = json.dumps({"review_status": "complete", "summary": "Defect", "findings": [{"id": "R1", "severity": "medium", "path": "app.txt", "line": 1, "summary": "Bug", "evidence": "app.txt has bug", "accepted_reason": ""}]})
            else:
                raw = '{"review_status":"complete","summary":"Clean","findings":[]}'
            output.write_text(raw, encoding="utf-8")
            return raw

        with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"):
            code = review_loop.main(self.args())
        self.assertEqual(code, 0)
        self.assertEqual(calls, ["reviewer", "fixer", "reviewer"])
        self.assertEqual((self.repo / "app.txt").read_text(encoding="utf-8"), "fixed\n")

    def test_blocking_finding_cannot_be_accepted(self) -> None:
        review = {"findings": [{"severity": "high", "accepted_reason": "ignore"}]}
        self.assertEqual(len(review_loop.outstanding(review, review_loop.DEFAULTS["policy"])), 1)

    def test_no_progress_stops_instead_of_looping(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["checks"]["commands"] = ["git diff --check"]
        calls = []

        def fake_agent(role, settings, prompt, repo, output, schema=None):
            calls.append(role)
            raw = json.dumps({"review_status": "complete", "summary": "Defect", "findings": [{"id": "R1", "severity": "medium", "path": "app.txt", "line": 1, "summary": "Bug", "evidence": "app.txt has bug", "accepted_reason": ""}]}) if role == "reviewer" else "No fix"
            output.write_text(raw, encoding="utf-8")
            return raw

        with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"):
            code = review_loop.main(self.args())
        self.assertEqual(code, 2)
        self.assertEqual(calls, ["reviewer", "fixer"])

    def test_distinct_models_and_access_are_passed_to_runners(self) -> None:
        output = self.repo / "agent-output.txt"
        commands = []
        environments = []

        def fake_process(command, **kwargs):
            commands.append(command)
            environments.append(kwargs["env"])
            if "codex" in command[0]:
                output.write_text('{"review_status":"complete","summary":"Clean","findings":[]}', encoding="utf-8")
            return SimpleNamespace(returncode=0, stdout="Fixed", stderr="")

        with patch.object(review_loop.shutil, "which", side_effect=lambda name: f"/{name}"), patch.object(review_loop.subprocess, "run", side_effect=fake_process):
            review_loop.run_agent("reviewer", {"runner": "codex", "provider": "ollama", "model": "review-model"}, "review", self.repo, output, self.repo / "schema.json")
            review_loop.run_agent("fixer", {"runner": "claude-code", "provider": "ollama", "model": "fix-model"}, "fix", self.repo, output)
        self.assertIn("review-model", commands[0])
        self.assertIn("read-only", commands[0])
        self.assertIn("--oss", commands[0])
        self.assertIn("ollama", commands[0])
        self.assertIn("fix-model", commands[1])
        self.assertIn("auto", commands[1])
        self.assertEqual(environments[1]["ANTHROPIC_BASE_URL"], "http://localhost:11434")
        self.assertEqual(environments[1]["ANTHROPIC_AUTH_TOKEN"], "ollama")
        self.assertEqual(environments[1]["ANTHROPIC_API_KEY"], "")

    def test_ollama_requires_explicit_model(self) -> None:
        (self.repo / ".review-loop.yaml").write_text("version: 1\nreviewer:\n  provider: ollama\n", encoding="utf-8")
        with self.assertRaisesRegex(review_loop.LoopError, "model is required for Ollama"):
            review_loop.read_config(self.repo)

    def test_claude_code_can_select_ollama(self) -> None:
        (self.repo / ".review-loop.yaml").write_text("version: 1\nreviewer:\n  runner: claude-code\n  provider: ollama\n  model: local-model:latest\n", encoding="utf-8")
        config = review_loop.read_config(self.repo)
        self.assertEqual(config["reviewer"]["provider"], "ollama")

    def test_nested_claude_code_is_rejected_before_project_mutation(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["reviewer"]["runner"] = "claude-code"
        with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop.os, "environ", {**os.environ, "CLAUDECODE": "1"}):
            code = review_loop.main(self.args())
        self.assertEqual(code, 2)
        self.assertFalse((self.repo / "docs" / "qa.md").exists())

    def test_ollama_preflight_rejects_missing_model(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["reviewer"].update({"provider": "ollama", "model": "missing:latest"})
        listed = SimpleNamespace(returncode=0, stdout="NAME ID SIZE\ninstalled:latest abc 1GB\n", stderr="")
        with patch.object(review_loop.shutil, "which", return_value="ollama"), patch.object(review_loop.subprocess, "run", return_value=listed):
            with self.assertRaisesRegex(review_loop.LoopError, "not installed"):
                review_loop.ensure_ollama_models(config)

    def test_opencode_creates_restricted_agent_profiles_without_overwriting(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["reviewer"]["runner"] = "opencode"
        config["fixer"]["runner"] = "opencode"
        created = review_loop.ensure_opencode_agents(self.repo, config)
        self.assertEqual(len(created), 2)
        reviewer = self.repo / ".opencode" / "agents" / "mic-review-loop-reviewer.md"
        fixer = self.repo / ".opencode" / "agents" / "mic-review-loop-fixer.md"
        self.assertIn("action: edit", fixer.read_text(encoding="utf-8"))
        self.assertNotIn("action: edit", reviewer.read_text(encoding="utf-8"))
        self.assertEqual(review_loop.ensure_opencode_agents(self.repo, config), [])
        reviewer.write_text("project-owned profile", encoding="utf-8")
        with self.assertRaisesRegex(review_loop.LoopError, "different content"):
            review_loop.ensure_opencode_agents(self.repo, config)
        self.assertEqual(reviewer.read_text(encoding="utf-8"), "project-owned profile")

    def test_opencode_runner_uses_model_and_structured_final_text(self) -> None:
        output = self.repo / "round" / "review.json"
        output.parent.mkdir()
        commands = []

        def fake_process(command, **kwargs):
            commands.append(command)
            self.assertEqual(kwargs["input"], "")
            self.assertTrue(Path(command[command.index("--file") + 1]).is_file())
            return SimpleNamespace(returncode=0, stdout='{"type":"text","part":{"type":"text","text":"{\\"summary\\":\\"Clean\\",\\"findings\\":[]}"}}\n', stderr="")

        with patch.object(review_loop.shutil, "which", return_value="opencode"), patch.object(review_loop.subprocess, "run", side_effect=fake_process):
            raw = review_loop.run_agent("reviewer", {"runner": "opencode", "provider": "ollama", "model": "local:latest"}, "Review", self.repo, output)
        self.assertEqual(json.loads(raw)["findings"], [])
        self.assertIn("ollama/local:latest", commands[0])
        self.assertIn("mic-review-loop-reviewer", commands[0])
        self.assertIn("--standalone", commands[0])

    def test_opencode_reviewer_gets_diff_without_shell_access(self) -> None:
        (self.repo / "docs").mkdir()
        (self.repo / "docs" / "qa.md").write_text("# QA\nNo live data.\n", encoding="utf-8")
        prompt = review_loop.review_prompt(self.repo, "main", self.repo / "docs" / "qa.md", None, "opencode")
        self.assertIn("-old", prompt)
        self.assertIn("+bug", prompt)
        self.assertIn("action: \"*\"", review_loop.OPENCODE_AGENT_FILES["reviewer"])

    def test_reviewer_receives_untracked_source_without_staging(self) -> None:
        (self.repo / "docs").mkdir()
        guide = self.repo / "docs" / "qa.md"
        guide.write_text("# QA\nSynthetic only.\n", encoding="utf-8")
        (self.repo / "new_feature.py").write_text("def add(left, right):\n    return left - right\n", encoding="utf-8")
        (self.repo / ".env").write_text("API_KEY=do-not-inline\n", encoding="utf-8")
        prompt = review_loop.review_prompt(self.repo, "main", guide, None, "opencode")
        self.assertIn("new_feature.py (current contents):", prompt)
        self.assertIn("2:     return left - right", prompt)
        self.assertNotIn("API_KEY=do-not-inline", prompt)

    def test_fixer_receives_current_finding_file_and_confines_paths(self) -> None:
        guide = self.repo / "qa.md"
        guide.write_text("Synthetic only.\n", encoding="utf-8")
        finding = {"path": "app.txt", "summary": "Wrong value"}
        prompt = review_loop.fixer_prompt(self.repo, guide, [finding], [])
        self.assertIn("app.txt (current contents):\n1: bug", prompt)
        self.assertIn("Apply the warranted edits now", prompt)
        self.assertIn("outside the project", review_loop.file_excerpt(self.repo, "../outside.txt"))

    def test_copilot_roles_use_separate_models_and_restricted_tools(self) -> None:
        output = self.repo / "copilot.txt"
        calls = []

        def fake_process(command, **kwargs):
            calls.append((command, kwargs["input"]))
            response = '{"review_status":"complete","summary":"Clean","findings":[]}' if len(calls) == 1 else "Fixed the defect"
            return SimpleNamespace(returncode=0, stdout=response, stderr="")

        with patch.object(review_loop.shutil, "which", return_value="copilot"), patch.object(review_loop.subprocess, "run", side_effect=fake_process):
            review = review_loop.run_agent("reviewer", {"runner": "github-copilot", "provider": "default", "model": "review-model"}, "Review this branch", self.repo, output)
            fixed = review_loop.run_agent("fixer", {"runner": "github-copilot", "provider": "default", "model": "fix-model"}, "Fix the finding", self.repo, output)
        self.assertEqual(json.loads(review)["findings"], [])
        self.assertEqual(fixed, "Fixed the defect")
        reviewer, fixer = calls
        self.assertIn("--model", reviewer[0])
        self.assertIn("review-model", reviewer[0])
        self.assertIn("fix-model", fixer[0])
        self.assertIn("--available-tools=view,glob,grep", reviewer[0])
        self.assertIn("--allow-tool=read", reviewer[0])
        self.assertIn("--available-tools=view,glob,grep,apply_patch,create,edit", fixer[0])
        self.assertIn("--allow-tool=read,write", fixer[0])
        self.assertIn("--deny-tool=shell,url", reviewer[0])
        self.assertIn("--deny-tool=shell,url", fixer[0])
        self.assertNotIn("-p", reviewer[0])
        self.assertEqual(reviewer[1], "Review this branch")
        self.assertIn("Fix the finding", fixer[1])

    def test_copilot_reviewer_receives_local_diff(self) -> None:
        (self.repo / "docs").mkdir()
        (self.repo / "docs" / "qa.md").write_text("# QA\nNo live data.\n", encoding="utf-8")
        prompt = review_loop.review_prompt(self.repo, "main", self.repo / "docs" / "qa.md", None, "github-copilot")
        self.assertIn("-old", prompt)
        self.assertIn("+bug", prompt)
        self.assertIn("No live data", prompt)
        self.assertIn("Missing agent instruction files are allowed", prompt)

    def test_opencode_prompt_identifies_generated_role_profiles(self) -> None:
        (self.repo / "docs").mkdir()
        (self.repo / "docs" / "qa.md").write_text("# QA\nSynthetic only.\n", encoding="utf-8")
        prompt = review_loop.review_prompt(self.repo, "main", self.repo / "docs" / "qa.md", None, "opencode")
        self.assertIn("controller-created role profiles", prompt)

    def test_rereview_prompt_includes_current_previously_flagged_file(self) -> None:
        (self.repo / "docs").mkdir()
        (self.repo / "docs" / "qa.md").write_text("# QA\nSynthetic only.\n", encoding="utf-8")
        (self.repo / "app.txt").write_text("fixed\n", encoding="utf-8")
        prior = {"findings": [{"path": "app.txt", "summary": "Earlier defect"}]}
        prompt = review_loop.review_prompt(self.repo, "main", self.repo / "docs" / "qa.md", prior, "opencode")
        self.assertIn("app.txt (current contents):\n1: fixed", prompt)
        self.assertIn("never repeat a prior finding solely from its history", prompt)

    def test_copilot_ollama_model_uses_configured_local_id(self) -> None:
        (self.repo / ".review-loop.yaml").write_text("version: 1\nreviewer:\n  runner: github-copilot\n  provider: ollama\n  model: local/qwen3:8b\n", encoding="utf-8")
        config = review_loop.read_config(self.repo)
        listed = SimpleNamespace(returncode=0, stdout="NAME ID SIZE\nqwen3:8b abc 1GB\n", stderr="")
        with patch.object(review_loop.shutil, "which", return_value="ollama"), patch.object(review_loop.subprocess, "run", return_value=listed):
            review_loop.ensure_ollama_models(config)
        self.assertEqual(config["reviewer"]["model"], "local/qwen3:8b")

    def test_pr_checkout_is_isolated_and_pinned(self) -> None:
        git(self.repo, "add", "app.txt")
        git(self.repo, "commit", "-m", "PR head")
        head = review_loop.git(self.repo, "rev-parse", "HEAD")
        base = review_loop.git(self.repo, "rev-parse", "main")
        with tempfile.TemporaryDirectory() as temporary:
            checkout_root = Path(temporary) / "checkouts"
            pr = {"number": 7, "url": "https://github.com/test/project/pull/7", "baseRefName": "main", "baseRefOid": base, "headRefName": "feature", "headRefOid": head, "baseRepoUrl": "https://github.com/test/project", "headRepoUrl": "https://github.com/test/project", "state": "OPEN"}

            def fake_gh(cwd, *args, **kwargs):
                if args[:2] == ("repo", "clone"):
                    shutil.copytree(self.repo, args[3])
                elif args[:2] == ("pr", "checkout"):
                    git(cwd, "checkout", "-b", args[4])
                else:
                    self.fail(f"Unexpected gh call: {args}")
                return ""

            with patch.object(review_loop, "view_pr", return_value=pr), patch.object(review_loop, "gh", side_effect=fake_gh), patch.object(review_loop.tempfile, "gettempdir", return_value=str(checkout_root)):
                checkout, result = review_loop.prepare_pr_checkout(self.repo, "7")
            self.assertNotEqual(checkout, self.repo)
            self.assertEqual(review_loop.git(checkout, "rev-parse", "HEAD"), head)
            self.assertEqual(review_loop.git(checkout, "rev-parse", result["baseBranch"]), base)
            self.assertEqual(review_loop.git(self.repo, "branch", "--show-current"), "feature")

    def test_publish_pushes_only_matching_reviewed_pr_and_posts_once(self) -> None:
        git(self.repo, "add", "app.txt")
        git(self.repo, "commit", "-m", "PR head")
        head = review_loop.git(self.repo, "rev-parse", "HEAD")
        base = review_loop.git(self.repo, "rev-parse", "main")
        with tempfile.TemporaryDirectory() as temporary:
            checkout = Path(temporary) / "checkout"
            result_path = Path(temporary) / "result.json"
            shutil.copytree(self.repo, checkout)
            git(checkout, "config", "user.name", "Test")
            git(checkout, "config", "user.email", "test@example.com")
            (checkout / "app.txt").write_text("fixed\n", encoding="utf-8")
            pr = {"number": 7, "url": "https://github.com/test/project/pull/7", "headRefOid": head, "baseRefOid": base, "headRefName": "feature", "headRepoUrl": "https://github.com/test/project", "baseBranch": "main", "checkout": str(checkout)}
            final = {"status": "ready_for_merge_review", "reason": None, "pr": pr, "rounds": [{"findings": [], "checks": [{"status": "passed", "verification": "synthetic", "command": "git diff --check"}]}], "final_worktree_fingerprint": review_loop.worktree_fingerprint(checkout, "main")}
            result_path.write_text(json.dumps(final), encoding="utf-8")
            comments = []
            pushes = []
            post_push_views = []
            real_git = review_loop.git

            def current_pr(*_):
                if pushes:
                    post_push_views.append(True)
                remote_head = pushes[0] if len(post_push_views) > 1 else head
                return {"headRefOid": remote_head, "baseRefOid": base, "headRepoUrl": pr["headRepoUrl"], "state": "OPEN"}

            def fake_git(repo, *args, **kwargs):
                if args[0] == "push":
                    pushes.append(real_git(repo, "rev-parse", "HEAD"))
                    self.assertEqual(args[2], "HEAD:refs/heads/feature")
                    return ""
                return real_git(repo, *args, **kwargs)

            with patch.object(review_loop, "view_pr", side_effect=current_pr), patch.object(review_loop, "gh", side_effect=lambda *args, **kwargs: comments.append(args) or ("[]" if args[1:3] == ("pr", "checks") else "")), patch.object(review_loop, "git", side_effect=fake_git), patch.object(review_loop.time, "sleep") as sleeper:
                code = review_loop.publish_pr(SimpleNamespace(result=str(result_path), push_fixes=True, post_report=True, yes=True))
            sleeper.assert_called_once_with(1)
            self.assertEqual(code, 0)
            saved = json.loads(result_path.read_text(encoding="utf-8"))
            self.assertTrue(saved["pr"]["reportPosted"])
            self.assertNotEqual(saved["pr"]["publishedHeadOid"], head)
            self.assertEqual(pushes, [saved["pr"]["publishedHeadOid"]])
            posted = [call for call in comments if call[1:3] == ("pr", "comment")]
            self.assertEqual(len(posted), 1)
            self.assertIn("ready_for_merge_review", (Path(temporary) / "pr-comment.md").read_text(encoding="utf-8"))

    def test_publish_rejects_stale_pr_before_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            result_path = Path(temporary) / "result.json"
            result_path.write_text(json.dumps({"status": "ready_for_merge_review", "pr": {"checkout": str(self.repo), "url": "https://github.com/test/project/pull/7", "headRefOid": "old", "baseRefOid": "base"}}), encoding="utf-8")
            with patch.object(review_loop, "view_pr", return_value={"headRefOid": "new", "baseRefOid": "base"}):
                with self.assertRaisesRegex(review_loop.LoopError, "changed since the review"):
                    review_loop.publish_pr(SimpleNamespace(result=str(result_path), push_fixes=True, post_report=True, yes=True))

    def test_pr_dry_run_reads_metadata_without_checkout(self) -> None:
        pr = {"url": "https://github.com/test/project/pull/7", "headRefOid": "head", "baseRefOid": "base"}
        with patch.object(review_loop, "view_pr", return_value=pr), patch.object(review_loop, "prepare_pr_checkout") as checkout:
            code = review_loop.run_pr(SimpleNamespace(pr="7", repo=str(self.repo), base=None, dry_run=True))
        self.assertEqual(code, 0)
        checkout.assert_not_called()

    def test_pr_result_blocks_when_head_changes_during_review(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["checks"]["commands"] = [{"command": "git diff --check", "verification": "synthetic"}]
        pr = {"url": "https://github.com/test/project/pull/7", "headRefOid": "old-head", "baseRefOid": "old-base", "checkout": str(self.repo)}

        def fake_agent(role, settings, prompt, repo, output, schema=None):
            output.write_text('{"review_status":"complete","summary":"Clean","findings":[]}', encoding="utf-8")
            return output.read_text(encoding="utf-8")

        with tempfile.TemporaryDirectory() as temporary:
            output_dir = Path(temporary) / "result"
            args = review_loop.argparse.Namespace(repo=str(self.repo), base=None, reviewer_runner=None, reviewer_provider=None, reviewer_model=None, fixer_runner=None, fixer_provider=None, fixer_model=None, max_rounds=None, dry_run=False, output_dir=str(output_dir))
            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"), patch.object(review_loop, "view_pr", return_value={"headRefOid": "new-head", "baseRefOid": "old-base"}), patch.object(review_loop, "gh", return_value="[]"):
                code = review_loop.run_loop(args, pr)
            self.assertEqual(code, 2)
            result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "blocked")
            self.assertIn("changed during review", result["reason"])

    def test_pending_required_pr_check_prevents_ready_result(self) -> None:
        config = json.loads(json.dumps(review_loop.DEFAULTS))
        config["checks"]["commands"] = [{"command": "git diff --check", "verification": "synthetic"}]
        pr = {"url": "https://github.com/test/project/pull/7", "headRefOid": "head", "baseRefOid": "base", "checkout": str(self.repo)}

        def fake_agent(role, settings, prompt, repo, output, schema=None):
            raw = '{"review_status":"complete","summary":"Clean","findings":[]}'
            output.write_text(raw, encoding="utf-8")
            return raw

        with tempfile.TemporaryDirectory() as temporary:
            output_dir = Path(temporary) / "result"
            args = review_loop.argparse.Namespace(repo=str(self.repo), base=None, reviewer_runner=None, reviewer_provider=None, reviewer_model=None, fixer_runner=None, fixer_provider=None, fixer_model=None, max_rounds=None, dry_run=False, output_dir=str(output_dir))
            with patch.object(review_loop, "read_config", return_value=config), patch.object(review_loop, "run_agent", side_effect=fake_agent), patch.object(review_loop.shutil, "which", return_value="fake"), patch.object(review_loop, "view_pr", return_value={"headRefOid": "head", "baseRefOid": "base"}), patch.object(review_loop, "gh", return_value='[{"name":"CI","bucket":"pending"}]'):
                code = review_loop.run_loop(args, pr)
            self.assertEqual(code, 2)
            result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "needs_verification")
            self.assertEqual(result["remote_checks"][0]["bucket"], "pending")


if __name__ == "__main__":
    unittest.main()
