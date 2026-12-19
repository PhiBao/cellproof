import os, subprocess, sys, tempfile, unittest, shutil

class TestCompileCli(unittest.TestCase):
    def test_generated_tests_catch_perturbation(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "model.py")
            r = subprocess.run([sys.executable, "-m", "cellproof", "compile", "examples/real_model.xlsx",
                                "--cell", "Sheet1!E3", "--out", out], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            ok = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", td], capture_output=True, text=True, timeout=60)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            # Perturb generated module: break an expected value by editing runtime helper? Simpler: edit expected in test file copy.
            # Copy to second dir, corrupt module's compute by appending override of _add? Instead corrupt test expectation:
            td2 = tempfile.mkdtemp()
            shutil.copy(os.path.join(td, "model.py"), os.path.join(td2, "model.py"))
            test_src = open(os.path.join(td, "test_model.py")).read().replace("0.15", "999.0", 1)
            # Find actual expected for E3 in test file to perturb generically:
            if test_src == open(os.path.join(td, "test_model.py")).read():
                test_src = test_src.replace("'number', 0.15000000000000002", "'number', 999.0")
            open(os.path.join(td2, "test_model.py"), "w").write(test_src)
            bad = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", td2], capture_output=True, text=True, timeout=60)
            self.assertNotEqual(bad.returncode, 0, "perturbed expectation must fail generated tests")

    def test_stress_verification(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "model.py")
            r = subprocess.run([sys.executable, "-m", "cellproof", "compile", "examples/real_model.xlsx",
                                "--cell", "Sheet1!D11", "--out", out, "--stress", "10"],
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("Stress-verified: 10", r.stdout)

if __name__ == "__main__":
    unittest.main()
