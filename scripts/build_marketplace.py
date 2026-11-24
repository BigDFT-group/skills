#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate .claude-plugin/marketplace.json from views.toml.

Usage:
  python scripts/build_marketplace.py          # write the marketplace file
  python scripts/build_marketplace.py --check  # fail if it is stale or a view is inconsistent

Design notes (Claude Code plugin docs):
- The repository root must NOT contain .claude-plugin/plugin.json. Without it,
  each marketplace entry is the plugin manifest, and an entry whose source is the
  marketplace root loads only the listed `skills` directories.
- The root plugin.json is the Codex portable manifest for the whole repository;
  Claude Code does not read it.
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
VIEWS = ROOT / "views.toml"
OUT = ROOT / ".claude-plugin" / "marketplace.json"
ALL_VIEW = "bigdft-skills-all"


def skill_names() -> list[str]:
    return sorted(p.parent.name for p in SKILLS.glob("*/SKILL.md"))


def references(name: str, names: list[str]) -> set[str]:
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    return {
        other
        for other in names
        if other != name and re.search(rf"(?<![\w-]){re.escape(other)}(?![\w-])", text)
    }


def check_views(views: dict, names: list[str]) -> list[str]:
    errors: list[str] = []
    covered: set[str] = set()
    for view, spec in views.items():
        listed = spec.get("skills", [])
        ack = set(spec.get("acknowledged_outside", []))
        if len(set(listed)) != len(listed):
            errors.append(f"{view}: duplicate skills")
        for skill in listed:
            if skill not in names:
                errors.append(f"{view}: unknown skill {skill}")
                continue
            covered.add(skill)
            for ref in sorted(references(skill, names) - set(listed) - ack):
                errors.append(
                    f"{view}: {skill} refers to {ref}, which is neither in the view "
                    "nor in acknowledged_outside"
                )
        for skill in sorted(ack - set(names)):
            errors.append(f"{view}: acknowledged_outside names unknown skill {skill}")
    for skill in sorted(set(names) - covered):
        errors.append(f"skill {skill} is not part of any view")
    return errors


def build(config: dict) -> dict:
    meta = config["marketplace"]
    plugins = [
        {
            "name": ALL_VIEW,
            "source": "./",
            "description": "All skills of the repository in one plugin.",
            "homepage": meta["repository"],
            "license": "GPL-3.0-or-later",
            "skills": ["./skills"],
        }
    ]
    for view, spec in config["views"].items():
        plugins.append(
            {
                "name": view,
                "source": "./",
                "description": spec["description"],
                "homepage": meta["repository"],
                "license": "GPL-3.0-or-later",
                "skills": [f"./skills/{s}" for s in spec["skills"]],
            }
        )
    return {
        "name": meta["name"],
        "owner": {"name": meta["owner"]},
        "metadata": {
            "description": meta["description"],
            "generatedFrom": "views.toml (scripts/build_marketplace.py)",
        },
        "plugins": plugins,
    }


def main(argv: list[str]) -> int:
    check = "--check" in argv
    config = tomllib.loads(VIEWS.read_text(encoding="utf-8"))
    names = skill_names()
    errors = check_views(config["views"], names)
    if (ROOT / ".claude-plugin" / "plugin.json").exists():
        errors.append(
            ".claude-plugin/plugin.json must not exist: it would make every view load all skills"
        )
    if ALL_VIEW in config["views"]:
        errors.append(f"{ALL_VIEW} is generated automatically; do not define it in views.toml")
    if errors:
        print("\n".join(f"ERROR: {e}" for e in errors), file=sys.stderr)
        return 1
    text = json.dumps(build(config), indent=2) + "\n"
    if check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print(
                f"ERROR: {OUT.relative_to(ROOT)} is stale; run python scripts/build_marketplace.py",
                file=sys.stderr,
            )
            return 1
        print("Marketplace views are consistent and up to date.")
        return 0
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(config['views']) + 1} plugins)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
