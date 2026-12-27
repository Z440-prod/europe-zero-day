#!/usr/bin/env python3
"""Check launcher exit propagation without opening a game window."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


class RunnerTest(unittest.TestCase):
    def test_exit_status_and_complete_output(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            shutil.copyfile(Path(__file__).with_name("run-test.sh"), root / "tools/run-test.sh")
            utility = root / "utility.sh"
            utility.write_text("#!/bin/sh\nprintf '%040d\\n' 0\n")
            utility.chmod(0o755)
            launch = root / "launch-game.sh"
            env = dict(os.environ, XDG_CONFIG_HOME=directory, TMPDIR=directory)
            env.pop("EZD_SUPPORT_ROOT", None)
            for status in (0, 7, 124):
                with self.subTest(status=status):
                    launch.write_text(f"#!/bin/sh\ni=0\nwhile [ $i -lt 100 ]; do echo HARNESS $i; i=$((i+1)); done\nexit {status}\n")
                    launch.chmod(0o755)
                    run = subprocess.run(["sh", root / "tools/run-test.sh", "test", "5"],
                                         env=env, capture_output=True, text=True)
                    self.assertEqual(run.returncode, status, run.stderr)
                    self.assertIn("HARNESS 99", run.stdout)
                    self.assertEqual(len(run.stdout.splitlines()), 100)
            logs = root / "openra/Logs"
            logs.mkdir(parents=True)
            launch.write_text("#!/bin/sh\nsleep 0.1\necho crash > \"$XDG_CONFIG_HOME/openra/Logs/exception.log\"\nsleep 0.1\necho finished\n")
            run = subprocess.run(["sh", root / "tools/run-test.sh", "test", "5"],
                                 env=env, capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("crash", run.stdout)
            self.assertTrue((logs / "exception.log").is_file())
            launch.write_text("#!/bin/sh\nsleep 5\n")
            run = subprocess.run(["sh", root / "tools/run-test.sh", "test", "0.1"],
                                 env=env, capture_output=True, text=True)
            self.assertEqual(run.returncode, 124)
            self.assertFalse(list(root.glob("ezd-test.*")))


if __name__ == "__main__":
    unittest.main()
