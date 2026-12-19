"""Differential test: compiled standalone module must match the engine on a broad formula battery."""
import importlib.util, os, subprocess, sys, tempfile, unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine
from cellproof.model import Value, Kind

INPUTS = [
    {"ref": "A1", "value": 10}, {"ref": "A2", "value": 20}, {"ref": "A3", "value": 30},
    {"ref": "B1", "text": "apple"}, {"ref": "B2", "text": "Banana"}, {"ref": "B3", "text": "cherry"},
    {"ref": "C1", "value": 1}, {"ref": "C2", "value": 2}, {"ref": "C3", "value": 3},
    {"ref": "E1", "formula": "1/0", "cached_error": "#DIV/0!"},
    {"ref": "E2", "formula": "NA()", "cached_error": "#N/A"},
    {"ref": "E3", "bool": True},
]

FORMULAS = [
    "A1+A2*3", "A1/A2", "A1^2", "A1&\"x\"", "A1>A2", "A1=A1", "IF(A1>5,\"yes\",\"no\")",
    "IFERROR(E1,42)", "IFNA(E2,7)", "IFERROR(E1,IFNA(E2,1))", "IFS(A1=1,\"a\",A1=10,\"b\")",
    "CHOOSE(2,\"a\",\"b\",\"c\")", "SUM(A1:A3)", "AVERAGE(A1:A3)", "COUNT(A1:A3)", "COUNTA(A1:B3)",
    "COUNTBLANK(A1:A6)", "COUNTIF(A1:A3,\">15\")", "COUNTIFS(A1:A3,\">=10\",B1:B3,\"apple\")",
    "SUMIF(B1:B3,\"apple\",A1:A3)", "SUMIFS(A1:A3,B1:B3,\"apple\")", "AVERAGEIF(A1:A3,\">15\")",
    "AVERAGEIFS(A1:A3,B1:B3,\"apple\")", "SUMPRODUCT(A1:A3,C1:C3)", "MEDIAN(A1:A3)",
    "LARGE(A1:A3,2)", "SMALL(A1:A3,2)", "RANK(20,A1:A3)", "STDEV.S(A1:A3)", "STDEV.P(A1:A3)",
    "VAR.S(A1:A3)", "VAR.P(A1:A3)", "CORREL(A1:A3,C1:C3)", "SLOPE(C1:C3,A1:A3)", "INTERCEPT(C1:C3,A1:A3)",
    "ABS(-5)", "SQRT(16)", "POWER(2,10)", "MOD(10,3)", "ROUND(2.567,2)", "ROUNDDOWN(2.999,2)",
    "ROUNDUP(2.001,2)", "INT(-1.5)", "TRUNC(1.987,2)", "CEILING(2.1,2)", "FLOOR(2.9,2)",
    "MROUND(10,3)", "SIGN(-5)", "EVEN(3)", "ODD(2)", "EXP(1)", "LN(EXP(1))", "LOG(100)",
    "LOG10(1000)", "DEGREES(PI())", "RADIANS(180)", "SIN(0)", "COS(0)", "TAN(0)", "ACOS(0.5)",
    "ASIN(0.5)", "ATAN(1)", "ATAN2(1,1)", "PRODUCT(A1:A3)",
    "AND(TRUE,1=1)", "OR(FALSE,TRUE)", "NOT(TRUE)", "XOR(TRUE,FALSE)", "TRUE()", "FALSE()",
    "ISBLANK(A6)", "ISBLANK(A1)", "ISERR(E1)", "ISERROR(E2)", "ISNA(E2)", "ISNUMBER(A1)",
    "ISTEXT(B1)", "ISLOGICAL(E3)", "ISNONTEXT(A1)", "N(TRUE)", "T(B1)", "TYPE(A1)",
    "ERROR.TYPE(E1)", "ERROR.TYPE(E2)",
    "LEN(B1)", "LEFT(B1,3)", "RIGHT(B1,3)", "MID(B1,2,3)", "UPPER(B1)", "LOWER(B1)",
    "PROPER(\"hello world\")", "TRIM(\"  a   b  \")", "EXACT(\"a\",\"A\")", "FIND(\"l\",\"hello\")",
    "SEARCH(\"L\",\"hello\")", "SUBSTITUTE(\"a-b-a\",\"a\",\"x\")", "REPLACE(\"abcdef\",2,3,\"X\")",
    "REPT(\"ab\",3)", "CHAR(65)", "CODE(\"A\")", "CONCAT(\"a\",\"b\",A1)", "CONCATENATE(\"a\",B1)",
    "TEXTJOIN(\"-\",TRUE,\"a\",\"\",\"b\")", "VALUE(\"12.5\")", "TEXT(1234.5,\"#,##0.00\")",
    "TEXT(0.25,\"0%\")", "TEXT(44927,\"yyyy-mm-dd\")",
    "DATE(2023,1,1)", "DATEVALUE(\"2023-01-01\")", "DAY(44927)", "MONTH(44927)", "YEAR(44927)",
    "DAYS(DATE(2023,1,10),DATE(2023,1,1))", "EDATE(DATE(2023,1,31),1)", "EOMONTH(DATE(2023,1,15),1)",
    "HOUR(TIME(13,30,15))", "MINUTE(TIME(13,30,15))", "SECOND(TIME(13,30,15))", "TIME(13,30,15)",
    "TIMEVALUE(\"13:30:15\")", "WEEKDAY(DATE(2023,1,1),1)", "WEEKDAY(DATE(1900,1,1),1)",
    "WEEKNUM(DATE(2023,1,1),2)", "NETWORKDAYS(DATE(2023,1,1),DATE(2023,1,7))",
    "WORKDAY(DATE(2023,1,6),1)", "DATEDIF(DATE(2020,1,31),DATE(2021,3,1),\"M\")",
    "VLOOKUP(20,A1:B3,2,FALSE)", "VLOOKUP(25,A1:B3,2,TRUE)", "INDEX(B1:B3,2)", "INDEX(A1:B3,2,2)",
    "LOOKUP(20,A1:A3,B1:B3)", "MATCH(20,A1:A3,0)", "MATCH(25,A1:A3,1)",
    "XLOOKUP(20,A1:A3,B1:B3)", "XLOOKUP(99,A1:A3,B1:B3,\"none\")", "XLOOKUP(25,A1:A3,A1:A3,,-1)",
    "XLOOKUP(25,A1:A3,A1:A3,,1)", "ROW(A5)", "COLUMN(C1)", "ROWS(A1:A3)", "COLUMNS(A1:C1)",
    "PMT(0.05/12,360,-100000)", "FV(0.1,1,0,-1000)", "PV(0.1,1,0,-1100)", "NPV(0.1,100,100)",
    "NPER(0.1,-200,1000)", "RATE(12,-100,1000)", "IPMT(0.1,1,3,1000)", "PPMT(0.1,1,3,1000)",
    "SLN(30000,7500,10)", "SYD(30000,7500,10,1)", "DB(1000000,100000,6,1)", "DDB(2400,300,10,2)",
    "VDB(575000,5000,10,3,5,1.5,FALSE)", "VDB(1,0,14,3.5,4.5,1.25,FALSE)",
]

def _cached_fields(v):
    if v.kind is Kind.NUMBER: return {"cached": float(v.data)}
    if v.kind is Kind.TEXT: return {"cached_text": v.data}
    if v.kind is Kind.BOOL: return {"cached": bool(v.data)}
    if v.kind is Kind.ERROR: return {"cached_error": v.data}
    return {"cached": 0}

class TestCompileDifferential(unittest.TestCase):
    def test_engine_vs_compiled(self):
        # Pass 1: engine values with placeholder cache
        cells = list(INPUTS) + [{"ref": f"H{i+1}", "formula": f, "cached": 0} for i, f in enumerate(FORMULAS)]
        wb = read_workbook(data=build_xlsx({"S": cells}))
        eng = Engine(wb)
        res = eng.evaluate()
        expected = {}
        for i, f in enumerate(FORMULAS):
            v = res.results[("S", i + 1, 8)].value
            expected[f"S!H{i+1}"] = v
        # Pass 2: rebuild with cached values = engine outputs (so compile self-verify can run)
        cells2 = list(INPUTS)
        for i, f in enumerate(FORMULAS):
            c = {"ref": f"H{i+1}", "formula": f}
            c.update(_cached_fields(expected[f"S!H{i+1}"]))
            cells2.append(c)
        wb2 = read_workbook(data=build_xlsx({"S": cells2}))
        eng2 = Engine(wb2)
        res2 = eng2.evaluate()
        with tempfile.TemporaryDirectory() as td:
            x = os.path.join(td, "m.xlsx")
            with open(x, "wb") as fh:
                fh.write(build_xlsx({"S": cells2}))
            out = os.path.join(td, "model.py")
            args = [sys.executable, "-m", "cellproof", "compile", x, "--out", out, "--stress", "20"]
            for i in range(len(FORMULAS)):
                args += ["--cell", f"S!H{i+1}"]
            r = subprocess.run(args, capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-1000:])
            spec = importlib.util.spec_from_file_location("m", out)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            vals = mod.compute_all()
            bad = []
            for i, f in enumerate(FORMULAS):
                ref = f"S!H{i+1}"
                got = vals[ref]
                want = expected[ref]
                if want.kind is Kind.ERROR:
                    ok = getattr(got, "code", None) == want.data
                elif want.kind is Kind.NUMBER:
                    try: ok = abs(float(got) - want.data) <= max(1e-9, 1e-9 * max(abs(float(got)), abs(want.data)))
                    except Exception: ok = False
                elif want.kind is Kind.TEXT:
                    ok = got == want.data
                elif want.kind is Kind.BOOL:
                    ok = got == want.data
                else:
                    ok = got is None
                if not ok:
                    bad.append((ref, f, repr(got), repr(want)))
            self.assertEqual(bad, [], f"{len(bad)} differential mismatches: {bad[:15]}")

if __name__ == "__main__":
    unittest.main()
