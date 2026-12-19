import os, subprocess, sys, tempfile, unittest
from tests.helpers.xlsx_builder import build_xlsx

class TestAccessibility(unittest.TestCase):
    def test_report_semantics(self):
        with tempfile.TemporaryDirectory() as td:
            x = os.path.join(td, "m.xlsx")
            with open(x, "wb") as f:
                f.write(build_xlsx({"S": [
                    {"ref": "A1", "value": 2},
                    {"ref": "B1", "formula": "A1*3", "cached": 99},
                    {"ref": "B2", "formula": "DEC2HEX(10)", "cached": 1},
                ]}))
            h = os.path.join(td, "r.html")
            subprocess.run([sys.executable, "-m", "cellproof", "check", x, "--html", h],
                           capture_output=True, text=True, timeout=60)
            with open(h, encoding="utf-8") as f:
                t = f.read()
            self.assertIn('lang="en"', t)
            self.assertIn('name="viewport"', t)
            self.assertIn("<caption>", t)
            self.assertIn('scope="col"', t)
            self.assertIn("prefers-reduced-motion", t)
            self.assertNotIn('src="http', t)
            self.assertIn("UNSUPPORTED", t)
            self.assertIn("MISMATCH", t)

if __name__ == "__main__":
    unittest.main()
