#!/usr/bin/env python3
"""Copy canonical skills into distributable plugins, or check for drift."""

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_SKILLS = {
    "mic-quality": ("agent-qa", "review-to-resolution", "review-loop"),
    "mic-delivery": ("release-evidence", "docs-handoff-sync", "release-orchestrator", "pr-description", "pr-create"),
    "mic-starters": ("app-scaffold",),
}
PLUGIN_TEMPLATES = {
    "mic-quality": ("docs/qa.md", "agent-instructions.md"),
}


def files_under(directory: Path) -> dict[Path, bytes]:
    return {
        path.relative_to(directory): path.read_bytes()
        for path in directory.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Exit nonzero if packaged skills differ from source")
    args = parser.parse_args()
    problems = []
    for plugin, skills in PLUGIN_SKILLS.items():
        output_root = ROOT / "plugins" / plugin / "skills"
        for skill in skills:
            source = files_under(ROOT / "skills" / skill)
            target_dir = output_root / skill
            packaged = files_under(target_dir) if target_dir.exists() else {}
            if args.check:
                if source != packaged:
                    missing = source.keys() - packaged.keys()
                    extra = packaged.keys() - source.keys()
                    changed = {path for path in source.keys() & packaged.keys() if source[path] != packaged[path]}
                    problems.append(f"{plugin}/{skill}: missing={sorted(map(str, missing))}, extra={sorted(map(str, extra))}, changed={sorted(map(str, changed))}")
            else:
                if packaged.keys() - source.keys():
                    problems.append(f"{plugin}/{skill}: remove unexpected packaged files manually before rebuilding")
                    continue
                for relative, contents in source.items():
                    destination = target_dir / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(contents)
        for relative in PLUGIN_TEMPLATES.get(plugin, ()):
            source_file = ROOT / "templates" / relative
            target_file = ROOT / "plugins" / plugin / "templates" / relative
            if args.check:
                if not target_file.is_file() or target_file.read_bytes() != source_file.read_bytes():
                    problems.append(f"{plugin}/templates/{relative}: differs from source")
            else:
                target_file.parent.mkdir(parents=True, exist_ok=True)
                target_file.write_bytes(source_file.read_bytes())
    if problems:
        raise SystemExit("\n".join(problems))
    print("Plugin skill copies match source" if args.check else "Built plugin skill copies")


if __name__ == "__main__":
    main()
