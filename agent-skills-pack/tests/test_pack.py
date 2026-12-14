import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from tools import install

ROOT = install.ROOT
CORE = ("gitleaks", "semgrep", "osv-scanner", "trivy")


class PackTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.target = self.base / "test project"

    def deploy(self, *args, user=False, ok=True):
        mode = ["user"] if user else ["project", self.target]
        result = subprocess.run(["bash", ROOT / "install.sh", *mode, *args],
                                env=dict(os.environ, HOME=str(self.target)),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)

    def test_preserve_and_backup(self):
        self.deploy()
        self.deploy()
        path = self.target / ".agents/skills/designing-ui-ux/note"
        path.write_text("custom")
        self.deploy(ok=False)
        self.assertEqual(path.read_text(), "custom")
        self.deploy("--replace")
        self.assertFalse(path.exists())
        self.assertEqual(next(self.target.glob(".agents/.skill-stage-*/original/note")).read_text(), "custom")

    def test_user_link(self):
        self.deploy("--link", user=True)
        self.deploy("--link", user=True)
        self.assertTrue((self.target / ".grok/skills/securing-web-apps").is_symlink())

    def test_parent_link(self):
        self.target.mkdir()
        (self.target / ".agents").symlink_to(self.base)
        self.deploy("--replace", ok=False)
        self.assertFalse((self.target / ".claude").exists())
        self.assertFalse((self.base / "skills").exists())

    def test_rollback(self):
        self.deploy()
        note = self.target / ".claude/skills/designing-ui-ux/note"
        note.write_text("custom")
        args = argparse.Namespace(mode="project", target=self.target, link=False, replace=True)
        rename = Path.rename

        def interrupt(path, dst):
            if path.name == "new" and dst == note.parent:
                raise KeyboardInterrupt
            return rename(path, dst)

        with patch.object(Path, "rename", interrupt), self.assertRaises(KeyboardInterrupt):
            install.install(args)
        self.assertEqual(note.read_text(), "custom")

    def scan(self, tools, expected):
        for tool, status in tools.items():
            path = self.base / tool
            path.write_text(f'#!/bin/sh\necho "$@"\nexit {status}\n')
            path.chmod(0o700)
        result = subprocess.run(["/bin/bash", ROOT / "skills/securing-web-apps/scripts/scan.sh", self.base],
                                env={"PATH": str(self.base)}, capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_coverage(self):
        self.scan({}, 2)
        self.scan({"semgrep": 0}, 2)
        self.scan(dict.fromkeys(CORE, 0), 0)
        self.scan({"semgrep": 1}, 1)
        self.scan({"semgrep": 2}, 2)

    def test_python_source(self):
        (self.base / "requirements.txt").touch()
        self.scan(dict.fromkeys(CORE, 0), 2)
        self.assertIn("-r requirements.txt", self.scan({"pip-audit": 0}, 0))
