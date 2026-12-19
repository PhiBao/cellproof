import hashlib, json, os, unittest
from cellproof.xlsx.reader import read_workbook

class TestCorpus(unittest.TestCase):
    def test_manifest(self):
        m = json.load(open("proof/corpus_manifest.json"))
        self.assertEqual(m["schema"], "cellproof.corpus/v1")
        self.assertTrue(m["files"])
        for f in m["files"]:
            data = open(f["file"], "rb").read()
            self.assertEqual(hashlib.sha256(data).hexdigest(), f["sha256"], f["file"])
            self.assertEqual(len(data), f["size_bytes"], f["file"])

    def test_real_model_counts(self):
        wb = read_workbook(path="examples/real_model.xlsx")
        self.assertGreaterEqual(wb.formula_count, 100)
        cached = sum(1 for sh in wb.sheets for c in sh.cells.values() if c.formula is not None and c.cached is not None)
        self.assertEqual(cached, wb.formula_count)
        # division input exists for break-scan proof
        forms = [c.formula for sh in wb.sheets for c in sh.cells.values() if c.formula]
        self.assertTrue(any("/" in (f or "") for f in forms))

    def test_real_model_2_counts(self):
        wb = read_workbook(path="examples/real_model_2.xlsx")
        self.assertGreaterEqual(wb.formula_count, 1000)

if __name__ == "__main__":
    unittest.main()
