import io, unittest, zipfile
from cellproof.xlsx.archive import Archive
from cellproof.xlsx.xmlparse import safe_parse
from cellproof.errors import InputError, LimitError

def make_zip(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()

class TestArchive(unittest.TestCase):
    def test_read(self):
        a = Archive(data=make_zip({"a.txt": b"hello"}))
        self.assertEqual(a.read("a.txt"), b"hello")
    def test_bad_zip(self):
        with self.assertRaises(InputError):
            Archive(data=b"not a zip")
    def test_entity_rejected(self):
        with self.assertRaises(InputError):
            safe_parse(b'<!DOCTYPE x [<!ENTITY e "x">]><x>&e;</x>')

if __name__ == "__main__":
    unittest.main()
