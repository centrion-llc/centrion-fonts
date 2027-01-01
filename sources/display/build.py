"""Build TTF and WOFF2 from editable SVG glyphs into the supplied directory."""
from pathlib import Path
import sys
import json
import xml.etree.ElementTree as ET
from fontTools.fontBuilder import FontBuilder
from fontTools.svgLib.path import SVGPath
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.agl import UV2AGL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0

ROOT = Path(__file__).resolve().parent
CHARS = "".join(dict.fromkeys("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789çğıİöşüÇĞİÖŞÜ.,-:;/|!?()-_"))



def name(ch):
    return UV2AGL.get(ord(ch), f"uni{ord(ch):04X}")


def main(out):
    spacing = json.loads((ROOT / "spacing.json").read_text(encoding="utf-8"))
    pairs = json.loads((ROOT / "kerning.json").read_text(encoding="utf-8"))
    glyphs = {}
    metrics = {".notdef": (600, 50), "space": (300, 0)}
    pen = TTGlyphPen(None)
    # Visible missing character box, with a counter.
    for contour in [[(50,0),(50,700),(550,700),(550,0)],
                    [(110,60),(490,60),(490,640),(110,640)]]:
        pen.moveTo(contour[0])
        for pt in contour[1:]:
            pen.lineTo(pt)
        pen.closePath()
    glyphs[".notdef"] = pen.glyph()
    glyphs["space"] = TTGlyphPen(None).glyph()
    cmap = {32: "space"}
    for ch in CHARS:
        path = ROOT / "glyphs" / f"U{ord(ch):04X}.svg"
        data = path.read_text(encoding="utf-8")
        root = ET.fromstring(data)
        # SVG uses baseline y=800. All paths must be closed filled outlines.
        rec = RecordingPen()
        SVGPath.fromstring(data, transform=(1,0,0,-1,0,800)).draw(rec)
        bounds = BoundsPen(None)
        rec.replay(bounds)
        if not bounds.bounds:
            raise ValueError(f"Empty glyph: {path}")
        xmin, ymin, xmax, ymax = bounds.bounds
        if any(op == "endPath" for op, _ in rec.value):
            raise ValueError(f"Open contour: {path}")
        override = spacing.get("glyphs", {}).get(ch, {})
        left = round(override.get("left", spacing["left"]))
        right = round(override.get("right", spacing["right"]))
        shift = round(left - xmin)
        width = round(xmax + shift + right)
        tt = TTGlyphPen(None)
        rec.replay(TransformPen(Cu2QuPen(tt, max_err=0.75), (1,0,0,1,shift,0)))
        g = tt.glyph()
        if g.numberOfContours > 0:
            g.flags[0] |= 0x40  # OVERLAP_SIMPLE: component outlines may overlap.
            g.recalcBounds(None)
        n = name(ch)
        glyphs[n] = g
        metrics[n] = (width, g.xMin)
        cmap[ord(ch)] = n
    order = [".notdef", "space"] + [name(ch) for ch in CHARS]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=950, descent=-220, lineGap=0)
    fb.setupNameTable({"familyName":"Centrion Serif", "styleName":"Regular",
                       "uniqueFontIdentifier":"CentrionSerif-Regular-1.003",
                       "fullName":"Centrion Serif Regular", "psName":"CentrionSerif-Regular",
                       "version":"Version 1.003"})
    fb.setupOS2(sTypoAscender=950, sTypoDescender=-220, sTypoLineGap=0,
                usWinAscent=950, usWinDescent=220, sCapHeight=700, sxHeight=500)
    fb.setupPost()
    fb.setupMaxp()
    font = fb.font
    font["head"].fontRevision = 1.003
    kern = {}
    for pair, value in pairs.items():
        if len(pair) != 2 or any(c not in CHARS for c in pair):
            raise ValueError(f"Invalid kerning pair: {pair!r}")
        kern[(name(pair[0]), name(pair[1]))] = int(value)
    feature = "feature kern {\n" + "".join(
        f"pos {a} {b} {v};\n" for (a,b),v in kern.items()) + "} kern;"
    addOpenTypeFeaturesFromString(font, feature)
    table = newTable("kern")
    table.version = 0
    sub = KernTable_format_0()
    sub.version, sub.coverage, sub.kernTable = 0, 1, kern
    table.kernTables = [sub]
    font["kern"] = table
    out.mkdir(parents=True, exist_ok=True)
    ttf = out / "CentrionSerif-Regular.ttf"
    woff = out / "CentrionSerif-Regular.woff2"
    font.save(ttf)
    font.flavor = "woff2"
    font.save(woff)
    for output in (ttf, woff):
        with TTFont(output, checkChecksums=2) as check:
            assert check["head"].unitsPerEm == 1000
            assert all(ord(c) in check.getBestCmap() for c in CHARS)
            assert "GPOS" in check and "kern" in check
            assert all(check["glyf"][name(c)].numberOfContours > 0 for c in CHARS)
            check.getGlyphSet()
        print(f"Verified {output.name}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
