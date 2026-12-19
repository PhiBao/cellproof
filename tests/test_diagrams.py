import unittest
import xml.etree.ElementTree as ET

class TestDiagrams(unittest.TestCase):
    def test_svgs_wellformed(self):
        for p in ("docs/architecture.svg", "docs/flow.svg"):
            text = open(p, encoding="utf-8").read()
            ET.fromstring(text)
            self.assertNotIn("<script", text)
            self.assertNotIn('href="http', text)
        self.assertIn("Evaluator", open("docs/architecture.svg", encoding="utf-8").read())
        self.assertIn("Dependency cone", open("docs/flow.svg", encoding="utf-8").read())

if __name__ == "__main__":
    unittest.main()
