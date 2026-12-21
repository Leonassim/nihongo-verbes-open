import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class PythonSelectionTests(unittest.TestCase):
    def test_macos_rejects_old_python_and_finds_homebrew(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            binaries = base / "bin"
            binaries.mkdir()
            def executable(path, content):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("#!/bin/bash\n" + content + "\n")
                path.chmod(0o755)
            executable(binaries / "uname", "echo Darwin")
            executable(binaries / "python3", "exit 1")
            modern = base / "homebrew/opt/python@3.14/libexec/bin/python3"
            executable(modern, "exit 0")
            selector = base / "python-bin.sh"
            code = (ROOT / "python-bin.sh").read_text()
            for original, substitute in (
                ("/opt/homebrew", base / "homebrew"),
                ("/usr/local", base / "local"),
                ("/Library/Frameworks", base / "frameworks"),
            ):
                code = code.replace(original, str(substitute))
            selector.write_text(code)
            env = dict(os.environ, PATH=str(binaries) + ":/usr/bin:/bin")
            def run():
                return subprocess.run(["bash", str(selector)], env=env, text=True, capture_output=True)
            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), str(modern))
            executable(binaries / "python3", "exit 0")
            result = run()
            self.assertEqual(result.stdout.strip(), str(binaries / "python3"))
            executable(binaries / "python3", "exit 1")
            modern.unlink()
            result = run()
            self.assertEqual(result.returncode, 1)
            self.assertIn("Tcl/Tk 8.6.9+", result.stderr)
