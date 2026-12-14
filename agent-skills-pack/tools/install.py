"""Preflight and stage the whole pack before publishing any skill."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("designing-ui-ux", "securing-web-apps", "securing-android-apps",
          "building-secure-fullstack-apps")


def inventory(folder):
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError(f"Expected a real directory: {folder}")
    result = {}
    for base, dirs, files in os.walk(folder, onerror=fail):
        for name in dirs + files:
            p = Path(base) / name
            if p.is_symlink() or not (p.is_file() or p.is_dir()):
                raise ValueError(f"Unexpected link or special file: {p}")
            result[p.relative_to(folder)] = (None if p.is_dir() else
                (p.stat().st_mode & 0o111, hashlib.sha256(p.read_bytes()).digest()))
    return result


def fail(error):
    raise error


def install(args):
    project = args.mode == "project"
    if not project and args.target:
        raise ValueError("user mode uses HOME")
    base = (Path(args.target or ".") if project else Path.home()).absolute()
    if base.is_symlink():
        raise ValueError(f"Refusing linked root: {base}")
    base = base.resolve()
    roots = [".claude/skills", ".agents/skills"]
    if not project:
        roots.extend([".gemini/config/skills", ".grok/skills"])
    plan = []
    for rel in roots:
        parent = base
        for part in Path(rel).parts:
            parent /= part
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                raise ValueError(f"Unsafe destination: {parent}")
        for name in SKILLS:
            src, dst = ROOT / "skills" / name, parent / name
            expected = inventory(src)
            if not (src / "SKILL.md").is_file():
                raise ValueError(f"Incomplete source: {src}")
            if dst.is_symlink():
                if args.link and dst.resolve() == src:
                    continue
                raise ValueError(f"Review existing link manually: {dst}")
            old = inventory(dst) if dst.exists() else None
            if old == expected and not args.link:
                continue
            if old is not None and not args.replace:
                raise ValueError(f"Preserving {dst}. Review before using --replace.")
            plan.append((src, dst, expected, old))

    staged, applied, created = [], [], []
    try:
        for src, dst, expected, old in plan:
            dst.parent.mkdir(parents=True, exist_ok=True)
            work = Path(tempfile.mkdtemp(prefix=".skill-stage-", dir=dst.parent.parent))
            staged.append((work, dst, old))
            new = work / "new"
            if args.link:
                new.symlink_to(src, target_is_directory=True)
            else:
                shutil.copytree(src, new, symlinks=True)
                if inventory(new) != expected:
                    raise ValueError(f"Copy verification failed: {src}")
        for work, dst, old in staged:
            if dst.is_symlink() or (inventory(dst) if dst.exists() else None) != old:
                raise ValueError(f"Destination changed: {dst}")
            applied.append((work, dst))
            if old is not None:
                print(f"Backup for {dst}: {work / 'original'}", flush=True)
                dst.rename(work / "original")
            (work / "new").rename(dst)
        if project:
            for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
                dst = base / name
                if dst.exists() or dst.is_symlink():
                    continue
                with dst.open("xb") as output:
                    created.append(dst)
                    output.write((ROOT / name).read_bytes())
    except BaseException:
        for path in created:
            path.unlink()
        for work, dst in reversed(applied):
            if not os.path.lexists(work / "new"):
                dst.rename(work / "new")
            if (work / "original").exists():
                (work / "original").rename(dst)
        raise
    finally:
        for work, _, _ in staged:
            if not (work / "original").exists():
                shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["project", "user"])
    parser.add_argument("target", nargs="?")
    parser.add_argument("--link", action="store_true")
    parser.add_argument("--replace", action="store_true", help="Back up and replace differing folders")
    try:
        install(parser.parse_args())
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("Done. Restart the agent session to rescan skills.")
