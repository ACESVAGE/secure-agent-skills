#!/usr/bin/env python3
"""Concatenate every skill (SKILL.md + references + text assets) into dist/ALL-IN-ONE-SKILLS.md.

For chat interfaces or tools without skill-folder support (paste as project knowledge / custom
instructions). Agents that support skills should use the folders instead: progressive disclosure
keeps context small. Usage: python3 tools/build_all_in_one.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "ALL-IN-ONE-SKILLS.md"
ORDER = ["designing-ui-ux", "securing-web-apps", "securing-android-apps", "building-secure-fullstack-apps"]
LANG = {".css": "css", ".kt": "kotlin", ".ts": "ts", ".yml": "yaml", ".yaml": "yaml", ".xml": "xml",
        ".sql": "sql", ".py": "python", ".sh": "bash", ".conf": "nginx", ".pro": "proguard", ".csv": "csv"}


def section(path: Path, base: Path) -> str:
    rel = path.relative_to(base)
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".md":
        return f"\n\n<!-- file: {rel} -->\n\n{text.strip()}\n"
    lang = LANG.get(path.suffix, "")
    return f"\n\n#### File: `{rel}`\n\n```{lang}\n{text.strip()}\n```\n"


def main():
    parts = ["# Agent Skills Pack: all-in-one\n",
             "Generated file. Source of truth is the `skills/` folders. Each skill starts at a level-1 heading.\n",
             (ROOT / "AGENTS.md").read_text(encoding="utf-8")]
    for name in ORDER:
        d = ROOT / "skills" / name
        parts.append(f"\n\n---\n\n<!-- skill: {name} -->\n")
        parts.append(section(d / "SKILL.md", d))
        for sub in ("references", "assets", "scripts"):
            for p in sorted((d / sub).glob("*")) if (d / sub).exists() else []:
                if p.is_dir():
                    for q in sorted(p.glob("*")):
                        parts.append(section(q, d))
                elif p.is_file():
                    parts.append(section(p, d))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("".join(parts), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
