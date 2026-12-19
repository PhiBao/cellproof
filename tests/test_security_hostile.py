import io, unittest, zipfile
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.xlsx.archive import Archive
from cellproof.errors import CellproofError, InputError, LimitError
from cellproof.engine.evaluator import Engine

class TestSecurity(unittest.TestCase):
    def test_zip_bomb_ratio(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("xl/workbook.xml", b"x" * 500000)
        with self.assertRaises(LimitError):
            Archive(data=buf.getvalue())

    def test_truncated_zip(self):
        data = build_xlsx({"S": [{"ref": "A1", "value": 1}]})
        with self.assertRaises(CellproofError):
            Archive(data=data[:100])

    def test_traversal_entry_ignored(self):
        buf = io.BytesIO()
        base = build_xlsx({"S": [{"ref": "A1", "value": 1}]})
        zin = zipfile.ZipFile(io.BytesIO(base))
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for n in zin.namelist():
                zf.writestr(n, zin.read(n))
            zf.writestr("../evil.txt", b"x")
        arch = Archive(data=buf.getvalue())
        self.assertNotIn("../evil.txt", arch.names)

    def test_deep_formula_no_crash(self):
        formula = "(" * 500 + "1" + ")" * 500
        wb = read_workbook(data=build_xlsx({"S": [{"ref": "A1", "formula": formula, "cached": 1}]}))
        res = Engine(wb).evaluate()
        v = res.results[("S", 1, 1)].value
        self.assertEqual(v.kind.value, "error")  # controlled error, no crash

    def test_external_ref_blocked(self):
        wb = read_workbook(data=build_xlsx({"S": [{"ref": "A1", "formula": "'[Book.xlsx]Sheet1'!B2", "cached": 1}]}))
        res = Engine(wb).evaluate()
        self.assertEqual(res.results[("S", 1, 1)].status, "blocked")

    def test_macro_inventory(self):
        base = build_xlsx({"S": [{"ref": "A1", "value": 1}]})
        buf = io.BytesIO()
        zin = zipfile.ZipFile(io.BytesIO(base))
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for n in zin.namelist():
                zf.writestr(n, zin.read(n))
            zf.writestr("xl/vbaProject.bin", b"FAKEVBA")
        wb = read_workbook(data=buf.getvalue())
        self.assertTrue(any(d.kind == "macro" for d in wb.diagnostics))

    def test_whole_column_bounded(self):
        wb = read_workbook(data=build_xlsx({"S": [
            {"ref": "A1", "value": 1}, {"ref": "A2", "value": 2},
            {"ref": "B1", "formula": "SUM(A:A)", "cached": 3},
        ]}))
        res = Engine(wb).evaluate()
        self.assertEqual(res.results[("S", 1, 2)].value.data, 3.0)

if __name__ == "__main__":
    unittest.main()
