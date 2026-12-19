import random, unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.errors import CellproofError

class TestFuzzXlsx(unittest.TestCase):
    def test_mutations_controlled(self):
        base = bytearray(build_xlsx({"S": [{"ref": "A1", "value": 1}, {"ref": "B1", "formula": "A1+1", "cached": 2}]}))
        rng = random.Random(42)
        for _ in range(200):
            data = bytearray(base)
            for _ in range(rng.randint(1, 8)):
                data[rng.randrange(len(data))] = rng.randrange(256)
            if rng.random() < 0.5:
                data = data[:rng.randrange(1, len(data))]
            try:
                read_workbook(data=bytes(data))
            except CellproofError:
                pass
            except Exception as e:
                self.fail(f"uncaught {type(e).__name__}: {e}")

if __name__ == "__main__":
    unittest.main()
