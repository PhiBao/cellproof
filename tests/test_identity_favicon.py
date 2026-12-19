import subprocess, sys, tempfile, os, unittest
from pathlib import Path

class TestIdentity(unittest.TestCase):
    def test_favicon_svg(self):
        svg = Path("cellproof/report/assets/favicon.svg").read_text(encoding="utf-8")
        self.assertIn('viewBox="0 0 32 32"', svg)
        self.assertNotIn("<script", svg)
        self.assertNotIn("href=\"http", svg)
        self.assertIn("#0E6B4F", svg)

    def test_embedded_data_uri(self):
        with tempfile.TemporaryDirectory() as td:
            h = os.path.join(td, "r.html")
            subprocess.run([sys.executable, "-m", "cellproof", "check", "examples/real_model.xlsx", "--html", h],
                           capture_output=True, text=True, timeout=60)
            t = open(h, encoding="utf-8").read()
            self.assertIn("data:image/svg+xml", t)
            self.assertIn("Cellproof", t)
            self.assertIn("PROVE THE SPREADSHEET", t.upper())

if __name__ == "__main__":
    unittest.main()
