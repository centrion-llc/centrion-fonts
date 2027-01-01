"""Standard-library tests for the font container checks."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify import ROOT, FAMILIES, check_container


class ContainerTests(unittest.TestCase):
    def test_checked_in_fonts(self):
        for family in FAMILIES:
            for directory, suffix in (("ttf", ".ttf"), ("webfonts", ".woff2")):
                with self.subTest(family=family, suffix=suffix):
                    path = ROOT / "fonts" / directory / (family + suffix)
                    self.assertIn("tables", check_container(path))

    def test_truncated_containers(self):
        with tempfile.TemporaryDirectory() as directory:
            for suffix in (".ttf", ".woff2"):
                with self.subTest(suffix=suffix):
                    path = Path(directory) / ("bad" + suffix)
                    path.write_bytes(b"bad")
                    with self.assertRaises(ValueError):
                        check_container(path)

    def test_ttf_table_corruption(self):
        import struct
        data = bytearray((ROOT / "fonts/ttf" / (FAMILIES[0] + ".ttf")).read_bytes())
        offset = struct.unpack_from(">I", data, 20)[0]
        data[offset] ^= 1
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.ttf"
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "checksum"):
                check_container(path)


if __name__ == "__main__":
    unittest.main()
