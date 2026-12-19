import json, unittest
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine
from cellproof.model import Kind

def matches(computed, cached):
    if computed.kind is not cached.kind:
        # bool vs number 1/0? Excel cached bool distinct; keep strict except blank==blank handled
        return False
    if computed.kind is Kind.BLANK:
        return True
    if computed.kind is Kind.NUMBER:
        return abs(computed.data - cached.data) <= max(1e-9, 1e-9 * max(abs(computed.data), abs(cached.data)))
    if computed.kind is Kind.TEXT:
        return computed.data == cached.data
    if computed.kind is Kind.BOOL:
        return computed.data == cached.data
    if computed.kind is Kind.ERROR:
        return computed.data == cached.data
    return computed.data == cached.data

def classify(path):
    wb = read_workbook(path=path)
    eng = Engine(wb)
    res = eng.evaluate()
    counts = {"match": 0, "mismatch": 0, "unsupported": 0, "blocked": 0, "cycle": 0, "volatile": 0, "missing_cached": 0, "total": 0}
    unsupported_funcs = {}
    mismatches = []
    for sh in wb.sheets:
        for (r, c), cell in sh.cells.items():
            if cell.formula is None:
                continue
            counts["total"] += 1
            cr = res.results.get((sh.name, r, c))
            if cell.parse_error:
                counts["unsupported"] += 1
                continue
            if cr is None:
                counts["unsupported"] += 1
                continue
            if cr.status == "unsupported":
                counts["unsupported"] += 1
                fn = eng._first_unsupported_name(cell.ast)
                if fn: unsupported_funcs[fn] = unsupported_funcs.get(fn, 0) + 1
                continue
            if cr.status == "blocked":
                counts["blocked"] += 1; continue
            if cr.status == "cycle":
                counts["cycle"] += 1; continue
            if cr.status == "volatile":
                counts["volatile"] += 1; continue
            if cell.cached is None:
                counts["missing_cached"] += 1; continue
            if matches(cr.value, cell.cached):
                counts["match"] += 1
            else:
                counts["mismatch"] += 1
                if len(mismatches) < 10:
                    mismatches.append({"cell": cell.ref, "formula": cell.formula, "computed": str(cr.value.data), "cached": str(cell.cached.data)})
    supported = counts["match"] + counts["mismatch"]
    pct = (counts["match"] / supported * 100.0) if supported else 0.0
    return {"file": path, "counts": counts, "supported": supported, "parity_pct_supported": round(pct, 2),
            "unsupported_funcs": unsupported_funcs, "sample_mismatches": mismatches}

class TestSpikeParity(unittest.TestCase):
    def test_spike(self):
        results = [classify("examples/real_model.xlsx"), classify("examples/real_model_2.xlsx")]
        passed = any(r["counts"]["total"] >= 100 and r["supported"] >= 50 and r["parity_pct_supported"] >= 90.0 for r in results)
        report = {"schema": "cellproof.spike/v1", "passed": passed, "workbooks": results,
                  "note": "Spike with core evaluator (T08, +POWER fix). Full function library follows in T10-T14; unsupported conversion/depreciation functions counted as unsupported and never as matches."}
        with open("proof/spike_parity.json", "w") as f:
            f.write(json.dumps(report, indent=2) + "\n")
        for r in results:
            print(r["file"], r["counts"], "parity_supported=", r["parity_pct_supported"])
        self.assertTrue(passed, "Spike failed: no workbook reached 90% parity on supported cells")

if __name__ == "__main__":
    unittest.main()
