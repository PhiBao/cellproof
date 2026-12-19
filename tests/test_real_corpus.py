import subprocess, sys, unittest

class TestRealCorpus(unittest.TestCase):
    def test_generated_module_standalone_and_passing(self):
        text = open("proof/generated/model.py", encoding="utf-8").read()
        self.assertNotIn("import cellproof", text)
        self.assertNotIn("from cellproof", text)
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "proof/generated", "-v"],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_break_report_mentions_b4(self):
        text = open("proof/break_report.md", encoding="utf-8").read()
        self.assertIn("Sheet1!B4", text)
        self.assertIn("22", text)

    def test_parity_report_present(self):
        text = open("proof/parity_report.md", encoding="utf-8").read()
        self.assertIn("100%", text)

if __name__ == "__main__":
    unittest.main()
