"""Install the repository's skills for selected coding agents."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

DEFAULT_SOURCE = "https://github.com/micsoftware/agent-extensions.git"
AGENTS = ("codex", "claude-code", "opencode", "github-copilot")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="mic-agent-extensions")
    parser.add_argument("command", nargs="?", default="install", choices=("install",))
    parser.add_argument("--source", default=DEFAULT_SOURCE, help="Local checkout or Git URL")
    parser.add_argument("--ref", help="Git tag, branch, or commit to install")
    parser.add_argument("--agent", action="append", choices=AGENTS, help="Repeat to select agents")
    parser.add_argument("--skill", action="append", help="Repeat to select skills (default: all)")
    parser.add_argument("--scope", choices=("user", "project"), default="user")
    parser.add_argument("--project-dir", type=Path, default=Path.cwd())
    parser.add_argument("--yes", action="store_true", help="Skip confirmation; requires --agent")
    parser.add_argument("--force", action="store_true", help="Replace previously installed skills")
    parser.add_argument("--dry-run", action="store_true", help="Show destinations without writing")
    return parser.parse_args(argv)


def choose_agents(args: argparse.Namespace) -> list[str]:
    if args.agent:
        return list(dict.fromkeys(args.agent))
    if args.yes or not sys.stdin.isatty():
        raise ValueError("Select at least one --agent in non-interactive mode")
    print("Choose coding agents (comma-separated numbers):")
    for number, agent in enumerate(AGENTS, 1):
        print(f"  {number}. {agent}")
    answer = input("Agents: ").strip()
    choices = [part.strip() for part in answer.split(",")]
    if not choices or any(not part.isdigit() or not 1 <= int(part) <= len(AGENTS) for part in choices):
        raise ValueError("Invalid agent selection")
    return list(dict.fromkeys(AGENTS[int(part) - 1] for part in choices))


def destination(agent: str, scope: str, project_dir: Path) -> Path:
    root = Path.home() if scope == "user" else project_dir.resolve()
    if agent == "codex":
        return root / ".codex" / "skills"
    if agent == "claude-code":
        return root / ".claude" / "skills"
    if agent == "github-copilot":
        return root / (".copilot" if scope == "user" else ".github") / "skills"
    return root / ".agents" / "skills"


def source_checkout(source: str, ref: str | None) -> tuple[Path, tempfile.TemporaryDirectory[str] | None]:
    local = Path(source).expanduser()
    if local.exists():
        if ref:
            raise ValueError("--ref is only supported with a Git URL")
        return local.resolve(), None
    stack = tempfile.TemporaryDirectory(prefix="mic-agent-extensions-")
    checkout = Path(stack.name) / "repo"
    if ref and ref.startswith("-"):
        stack.cleanup()
        raise ValueError("--ref cannot start with a hyphen")
    command = ["git", "clone", "--quiet", "--depth", "1"]
    if ref:
        command.append("--no-checkout")
    command += [source, str(checkout)]
    try:
        subprocess.run(command, check=True)
        if ref:
            subprocess.run(["git", "-C", str(checkout), "fetch", "--quiet", "--depth", "1", "origin", ref], check=True)
            subprocess.run(["git", "-C", str(checkout), "checkout", "--quiet", "--detach", "FETCH_HEAD^{}"], check=True)
    except subprocess.CalledProcessError:
        stack.cleanup()
        raise
    return checkout, stack


def load_manifest(root: Path) -> list[str]:
    manifest = json.loads((root / "install-manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schemaVersion") != 1 or manifest.get("agents") != list(AGENTS):
        raise ValueError("Unsupported install manifest")
    skills = manifest.get("skills")
    if not isinstance(skills, list) or not skills or any(not isinstance(name, str) or not name or name in (".", "..") or "/" in name or "\\" in name for name in skills):
        raise ValueError("Invalid skill list in install manifest")
    for name in skills:
        if not (root / "skills" / name / "SKILL.md").is_file():
            raise ValueError(f"Skill is missing SKILL.md: {name}")
    return skills


def install(args: argparse.Namespace) -> int:
    agents = choose_agents(args)
    root, temporary = source_checkout(args.source, args.ref)
    try:
        available = load_manifest(root)
        selected = list(dict.fromkeys(args.skill or available))
        unknown = set(selected) - set(available)
        if unknown:
            raise ValueError(f"Unknown skills: {', '.join(sorted(unknown))}")
        targets = [(name, destination(agent, args.scope, args.project_dir) / name, agent) for agent in agents for name in selected]
        for name, path, agent in targets:
            print(f"{agent}: {name} -> {path}")
        conflicts = [str(path) for _, path, _ in targets if path.exists() or path.is_symlink()]
        if conflicts and not args.force:
            raise ValueError("Already installed; use --force to replace: " + ", ".join(conflicts))
        if args.dry_run:
            return 0
        if not args.yes and not sys.stdin.isatty():
            raise ValueError("Pass --yes to install in non-interactive mode")
        if not args.yes and sys.stdin.isatty() and input("Install these skills? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Cancelled")
            return 0
        for name, path, _ in targets:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.is_symlink() or path.is_file():
                path.unlink()
            elif path.exists():
                shutil.rmtree(path)
            shutil.copytree(root / "skills" / name, path)
        print(f"Installed {len(selected)} skill(s) for {len(agents)} agent(s).")
        return 0
    finally:
        if temporary:
            temporary.cleanup()


def main(argv: list[str] | None = None) -> int:
    try:
        return install(parse_args(argv))
    except (ValueError, OSError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        print(f"mic-agent-extensions: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
