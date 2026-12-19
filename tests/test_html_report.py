import subprocess, sys, tempfile, os, unittest

class TestHtml(unittest.TestCase):
    def test_self_contained_and_escaped(self):
        from tests.helpers.xlsx_builder import build_xlsx
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.xlsx")
            open(p, "wb").write(build_xlsx({"S": [
                {"ref": "A1", "text": "<script>alert(1)</script>"},
                {"ref": "B1", "formula": "1/0", "cached_error": "#DIV/0!"},
                {"ref": "B2", "formula": "A1&\"x\"", "cached_text": "<b>hi</b>x"},
            ]}))
            h = os.path.join(td, "r.html")
            r = subprocess.run([sys.executable, "-m", "cellproof", "check", p, "--html", h], capture_output=True, text=True, timeout=60)
            text = open(h, encoding="utf-8").read()
            self.assertNotIn("<script>alert(1)</script>", text)  # must be escaped, may appear as &lt;script&gt;
            self.assertNotIn('src="http', text)
            self.assertNotIn('href="http', text.replace('href="data:', ''))
            self.assertIn("Cellproof", text)
            self.assertIn("data:image/svg+xml", text)
            self.assertIn('lang="en"', text)

if __name__ == "__main__":
    unittest.main()
