"""Exercise both installers against disposable project directories."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PYTHON_CLI = ROOT / "installer" / "python" / "mic_agent_extensions.py"
NODE_CLI = ROOT / "installer" / "node" / "cli.js"


class InstallerTests(unittest.TestCase):
    def test_manifest_matches_source_skills(self):
        manifest = json.loads((ROOT / "install-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(set(manifest["skills"]), {path.name for path in (ROOT / "skills").iterdir() if (path / "SKILL.md").is_file()})

    def test_python_and_node_install_same_skills_without_overwriting(self):
        commands = [[sys.executable, str(PYTHON_CLI)]]
        if shutil.which("node"):
            commands.append(["node", str(NODE_CLI)])
        for command in commands:
            with self.subTest(command=command[0]), tempfile.TemporaryDirectory() as temporary:
                project = Path(temporary)
                args = command + ["install", "--source", str(ROOT), "--scope", "project", "--project-dir", str(project), "--agent", "codex", "--agent", "claude-code", "--agent", "github-copilot", "--skill", "agent-qa", "--skill", "pr-description", "--skill", "pr-create", "--yes"]
                first = subprocess.run(args, capture_output=True, text=True)
                self.assertEqual(first.returncode, 0, first.stderr)
                source = (ROOT / "skills" / "agent-qa" / "SKILL.md").read_bytes()
                for agent_dir in (".codex", ".claude", ".github"):
                    installed = project / agent_dir / "skills" / "agent-qa" / "SKILL.md"
                    self.assertEqual(installed.read_bytes(), source)
                    checker = project / agent_dir / "skills" / "pr-description" / "scripts" / "check_length.py"
                    self.assertEqual(checker.read_bytes(), (ROOT / "skills" / "pr-description" / "scripts" / "check_length.py").read_bytes())
                    created = project / agent_dir / "skills" / "pr-create" / "SKILL.md"
                    self.assertEqual(created.read_bytes(), (ROOT / "skills" / "pr-create" / "SKILL.md").read_bytes())
                destination = project / ".codex" / "skills" / "agent-qa" / "SKILL.md"
                destination.write_text("local edits", encoding="utf-8")
                conflict = subprocess.run(args, capture_output=True, text=True)
                self.assertNotEqual(conflict.returncode, 0)
                self.assertEqual(destination.read_text(encoding="utf-8"), "local edits")
                forced = subprocess.run(args + ["--force"], capture_output=True, text=True)
                self.assertEqual(forced.returncode, 0, forced.stderr)
                self.assertEqual(destination.read_bytes(), source)

    def test_copilot_user_install_targets_personal_directory(self):
        commands = [[sys.executable, str(PYTHON_CLI)]]
        if shutil.which("node"):
            commands.append(["node", str(NODE_CLI)])
        for command in commands:
            with self.subTest(command=command[0]):
                result = subprocess.run(command + ["install", "--source", str(ROOT), "--scope", "user", "--agent", "github-copilot", "--skill", "agent-qa", "--dry-run", "--yes"], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(str(Path.home() / ".copilot" / "skills" / "agent-qa"), result.stdout)

    def test_noninteractive_run_needs_agent(self):
        for command in ([sys.executable, str(PYTHON_CLI)], ["node", str(NODE_CLI)]):
            if command[0] == "node" and not shutil.which("node"):
                continue
            with self.subTest(command=command[0]):
                result = subprocess.run(command + ["install", "--source", str(ROOT), "--yes", "--dry-run"], capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("--agent", result.stderr)

    def test_annotated_tag_installs_without_checkout_warning(self):
        temp_root = ROOT / "dist"
        temp_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=temp_root) as temporary:
            source = Path(temporary) / "source"
            source.mkdir()
            (source / "skills" / "agent-qa").mkdir(parents=True)
            (source / "skills" / "agent-qa" / "SKILL.md").write_text("---\nname: agent-qa\n---\n", encoding="utf-8")
            (source / "install-manifest.json").write_text(json.dumps({
                "schemaVersion": 1,
                "agents": ["codex", "claude-code", "opencode", "github-copilot"],
                "skills": ["agent-qa"],
            }), encoding="utf-8")
            subprocess.run(["git", "init", "-q", "-b", "main", str(source)], check=True)
            subprocess.run(["git", "-C", str(source), "add", "."], check=True)
            git_identity = ["-c", "user.name=Installer Test", "-c", "user.email=installer@example.invalid"]
            subprocess.run(["git", "-C", str(source), *git_identity, "commit", "-q", "-m", "fixture"], check=True)
            subprocess.run(["git", "-C", str(source), *git_identity, "tag", "-a", "v1.2.3", "-m", "fixture tag"], check=True)
            commit = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
            commands = [[sys.executable, str(PYTHON_CLI)]]
            if shutil.which("node"):
                commands.append(["node", str(NODE_CLI)])
            for index, command in enumerate(commands):
                for ref_index, ref in enumerate(("v1.2.3", "main", commit)):
                    with self.subTest(command=command[0], ref=ref):
                        project = Path(temporary) / f"project-{index}-{ref_index}"
                        result = subprocess.run(command + ["install", "--source", source.as_uri(), "--ref", ref, "--scope", "project", "--project-dir", str(project), "--agent", "codex", "--skill", "agent-qa", "--yes"], capture_output=True, text=True)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertNotIn("not a commit", result.stderr)
                        self.assertNotIn("detached HEAD", result.stderr)
                        self.assertEqual((project / ".codex" / "skills" / "agent-qa" / "SKILL.md").read_text(encoding="utf-8"), "---\nname: agent-qa\n---\n")


if __name__ == "__main__":
    unittest.main()
