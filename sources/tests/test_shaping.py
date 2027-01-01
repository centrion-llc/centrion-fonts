"""Regression checks for production metadata and Latin mark shaping."""
from pathlib import Path
import unittest

try:
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
except ImportError:
    hb = None

ROOT = Path(__file__).resolve().parents[2]


@unittest.skipIf(hb is None, "fontTools and uharfbuzz are required")
class ShapingTests(unittest.TestCase):
    def test_latin_marks_and_metadata(self):
        for path in sorted((ROOT / "fonts/ttf").glob("*.ttf")):
            with self.subTest(font=path.name), TTFont(path) as font:
                face = hb.Face(path.read_bytes())
                shaper = hb.Font(face)

                def shape(text):
                    buffer = hb.Buffer()
                    buffer.add_str(text)
                    buffer.guess_segment_properties()
                    hb.shape(shaper, buffer)
                    return [font.getGlyphName(info.codepoint) for info in buffer.glyph_infos]

                self.assertEqual(shape("i\u030a")[0], "dotlessi")
                self.assertEqual(shape("j\u0301")[0], font.getBestCmap()[0x237])
                self.assertEqual(shape("į")[0], font.getBestCmap()[0x12f])
                self.assertEqual(shape("į\u0301")[0], "iogonek.dotless")
                self.assertEqual(shape("◌\u0301")[0], font.getBestCmap()[0x25cc])
                self.assertEqual(font["meta"].data["dlng"], "Latn")
                self.assertEqual(font["meta"].data["slng"], "Latn")
                self.assertIn(bytes.fromhex("B8 01 FF 85 B0 04 8D"),
                              font["prep"].program.getBytecode())


if __name__ == "__main__":
    unittest.main()
