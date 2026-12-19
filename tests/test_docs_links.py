import os, unittest

class TestDocs(unittest.TestCase):
    def test_readme_headings(self):
        t = open("README.md", encoding="utf-8").read()
        for needle in ["Try it in 60 seconds", "Precision", "python3 -m unittest discover -s tests -v",
                       "Prove the spreadsheet", "docs/SUPPORTED.md", "proof/parity_report.md"]:
            self.assertIn(needle, t)

    def test_local_links_resolve(self):
        import re
        t = open("README.md", encoding="utf-8").read()
        for link in re.findall(r"\]\(([^)]+)\)", t):
            if link.startswith("http"):
                continue
            self.assertTrue(os.path.exists(link), f"broken link {link}")

    def test_supported_lists_138(self):
        from cellproof.engine.functions import load_all, REGISTRY
        load_all()
        specials = {"IF", "IFS", "IFERROR", "IFNA", "CHOOSE"}
        self.assertEqual(len(set(REGISTRY) | specials), 138)

if __name__ == "__main__":
    unittest.main()
