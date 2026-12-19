import os, subprocess, sys, tempfile, unittest

class TestAccessibility(unittest.TestCase):
    def test_report_semantics(self):
        with tempfile.TemporaryDirectory() as td:
            h = os.path.join(td, "r.html")
            subprocess.run([sys.executable, "-m", "cellproof", "check", "examples/real_model.xlsx", "--html", h],
                           capture_output=True, text=True, timeout=60)
            t = open(h, encoding="utf-8").read()
            self.assertIn('lang="en"', t)
            self.assertIn('name="viewport"', t)
            self.assertIn("<caption>", t)
            self.assertIn('scope="col"', t)
            self.assertIn("prefers-reduced-motion", t)
            self.assertNotIn('src="http', t)
            # Status never color-only: tag text present
            self.assertIn("UNSUPPORTED", t)

if __name__ == "__main__":
    unittest.main()
