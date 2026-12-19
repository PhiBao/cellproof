import re, subprocess, unittest
from pathlib import Path

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"),
]

class TestHygiene(unittest.TestCase):
    def test_env_example_no_values(self):
        text = Path(".env.example").read_text(encoding="utf-8")
        for line in text.splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            self.assertNotIn("=", s, f".env.example must hold names only, found: {line}")
        tracked = subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout.splitlines()
        self.assertNotIn(".env", tracked)

    def test_no_secrets_in_tracked_text(self):
        tracked = subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout.splitlines()
        for f in tracked:
            if Path(f).suffix.lower() in (".xlsx", ".xlsm", ".png", ".svg"):
                continue
            try:
                text = Path(f).read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for pat in SECRET_PATTERNS:
                self.assertIsNone(pat.search(text), f"{pat.pattern} found in {f}")

    def test_no_network_imports_in_product(self):
        for p in Path("cellproof").rglob("*.py"):
            text = p.read_text(encoding="utf-8")
            for bad in ("import requests", "import urllib", "import socket", "import http.client", "import subprocess"):
                self.assertNotIn(bad, text, f"{bad} in {p}")

if __name__ == "__main__":
    unittest.main()
