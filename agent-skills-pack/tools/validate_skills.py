#!/usr/bin/env python3
"""Validate skills against the Agent Skills spec and vendor best practices.

Usage: python3 tools/validate_skills.py [skills_dir]   (default: ./skills)
Checks: frontmatter present; name 1-64 chars, lowercase letters/digits/hyphens, no leading,
trailing, or consecutive hyphens, matches folder, no reserved words; description 1-1024 chars,
no XML tags; body under 500 lines; referenced files exist; references one level deep;
no emojis; scripts executable; agents/openai.yaml has required keys.
Exit 1 on any error. Standard library only.
"""
import os
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RESERVED = ("claude", "anthropic")
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF]")


def parse_frontmatter(text):
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 4)
    if end == -1:
        return None, text
    raw, body = text[4:end], text[end + 4:].lstrip("\n")
    fm, key = {}, None
    for line in raw.splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m and not line.startswith(" "):
            key, val = m.group(1), m.group(2).strip()
            fm[key] = val.strip('"').strip("'")
        elif key and line.startswith(" "):
            fm[key] = (fm[key] + " " + line.strip()).strip() if fm[key] else line.strip()
    return fm, body


def check_skill(d: Path):
    errs, warns = [], []
    skill_md = d / "SKILL.md"
    if not skill_md.exists():
        return [f"{d.name}: missing SKILL.md"], warns
    text = skill_md.read_text(encoding="utf-8")
    fm, body = parse_frontmatter(text)
    if fm is None:
        return [f"{d.name}: missing or malformed YAML frontmatter"], warns

    name = fm.get("name", "")
    if not (1 <= len(name) <= 64):
        errs.append(f"{d.name}: name length {len(name)} not in 1-64")
    if not NAME_RE.match(name):
        errs.append(f"{d.name}: name '{name}' must be lowercase letters/digits/single hyphens")
    if name != d.name:
        errs.append(f"{d.name}: name '{name}' does not match folder")
    if any(r in name for r in RESERVED):
        errs.append(f"{d.name}: name contains reserved word")

    desc = fm.get("description", "")
    if not (1 <= len(desc) <= 1024):
        errs.append(f"{d.name}: description length {len(desc)} not in 1-1024")
    if re.search(r"<[^>]+>", desc):
        errs.append(f"{d.name}: description contains XML/HTML tags")
    if "use when" not in desc.lower():
        warns.append(f"{d.name}: description should say when to use the skill ('Use when ...')")
    if re.match(r"^(I|You)\b", desc):
        warns.append(f"{d.name}: description should be third person")

    n_lines = body.count("\n") + 1
    if n_lines >= 500:
        errs.append(f"{d.name}: SKILL.md body has {n_lines} lines (keep under 500)")

    # Referenced files exist
    for ref in sorted(set(re.findall(r"`((?:references|assets|scripts)/[^`\s]+)`", text))):
        ref_path = ref.split(" ")[0].split("#")[0].rstrip(".,:;")
        if not (d / ref_path).exists():
            errs.append(f"{d.name}: referenced file not found: {ref_path}")

    # References one level deep
    refs = d / "references"
    if refs.exists():
        for p in refs.rglob("*"):
            if p.is_file() and p.parent != refs:
                warns.append(f"{d.name}: nested reference {p.relative_to(d)} (keep one level deep)")
        for p in refs.glob("*.md"):
            lines = p.read_text(encoding="utf-8").splitlines()
            if len(lines) > 100 and not any("contents" in l.lower() for l in lines[:20]):
                warns.append(f"{d.name}: {p.name} is {len(lines)} lines; add a Contents list near the top")

    # Emojis and script permissions
    for p in d.rglob("*"):
        if p.is_file() and p.suffix in {".md", ".py", ".sh", ".kt", ".css", ".ts", ".yaml", ".yml", ".xml", ".sql", ".csv", ".pro", ""}:
            try:
                if EMOJI_RE.search(p.read_text(encoding="utf-8")):
                    warns.append(f"{d.name}: emoji found in {p.relative_to(d)}")
            except UnicodeDecodeError:
                pass
    scripts = d / "scripts"
    if scripts.exists():
        for p in scripts.iterdir():
            if p.suffix in {".py", ".sh"} and not os.access(p, os.X_OK):
                warns.append(f"{d.name}: script not executable: {p.name}")

    oa = d / "agents" / "openai.yaml"
    if oa.exists():
        t = oa.read_text(encoding="utf-8")
        for k in ("display_name", "short_description", "default_prompt"):
            if k not in t:
                errs.append(f"{d.name}: agents/openai.yaml missing interface.{k}")
    else:
        warns.append(f"{d.name}: no agents/openai.yaml (optional, used by Codex UI)")
    return errs, warns


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "skills")
    dirs = sorted(p for p in root.iterdir() if p.is_dir())
    total_e = 0
    for d in dirs:
        e, w = check_skill(d)
        total_e += len(e)
        status = "OK " if not e else "ERR"
        print(f"[{status}] {d.name}")
        for x in e:
            print(f"   error: {x}")
        for x in w:
            print(f"   warn:  {x}")
    print(f"\n{len(dirs)} skills checked, {total_e} errors")
    sys.exit(1 if total_e else 0)


if __name__ == "__main__":
    main()
