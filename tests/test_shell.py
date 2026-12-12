"""Fast exact regression tests. Use shell/replay.py for both verifiers."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent


class Shell(unittest.TestCase):
    def test_engineering_controls(self):
        result = subprocess.run([sys.executable, "-I", "-B", "shell/study.py"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Fold/bending", result.stdout)

    def test_reject_then_recover(self):
        result = subprocess.run([sys.executable, "-I", "-B", "shell/verify.py",
                                 "shell/verify.py", "shell/cases/fold.cert"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout, "REJECT\nACCEPT\n")
