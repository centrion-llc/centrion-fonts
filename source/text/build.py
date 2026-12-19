"""Build Centrion Text from the adjacent Display family."""
from pathlib import Path
import math
import pathops
from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "centrionserif/CentrionSerif-Regular.ttf"
OUT = ROOT / "CentrionText"


def main():
    font = TTFont(SOURCE)
    glyph_set = font.getGlyphSet()
    glyf = font["glyf"]
    hmtx = font["hmtx"].metrics
    # Expand each outline by half the stroke width and merge the edges.
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if name in {"C", "Ccedilla"} or not glyph.numberOfContours or glyph.isComposite():
            continue
        outline = pathops.Path()
        pen = outline.getPen()
        # Reverse the slight lean used in Display.
        glyph_set[name].draw(TransformPen(pen, (1, 0, -0.045, 1, 0, 0)))
        outline = pathops.simplify(outline, clockwise=True)
        edge = pathops.Path(outline)
        edge.stroke(16, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        edge.convertConicsToQuads()
        bold = pathops.op(outline, edge, pathops.PathOp.DIFFERENCE, clockwise=True)
        bold.convertConicsToQuads()
        target = TTGlyphPen(None)
        bold.draw(Cu2QuPen(target, max_err=0.75))
        new = target.glyph()
        new.recalcBounds(glyf)
        glyf[name] = new
        advance, _ = hmtx[name]
        hmtx[name] = (advance, new.xMin)
    names = font["name"]
    replacements = {
        1: "Centrion Text", 2: "Regular", 3: "CentrionText-Regular-1.001",
        4: "Centrion Text Regular", 5: "Version 1.001", 6: "CentrionText-Regular",
        16: "Centrion Text", 17: "Regular",
    }
    for rec in list(names.names):
        if rec.nameID in replacements:
            names.setName(replacements[rec.nameID], rec.nameID,
                          rec.platformID, rec.platEncID, rec.langID)
    font["OS/2"].usWeightClass = 400
    font["head"].fontRevision = 1.001
    OUT.mkdir(exist_ok=True)
    ttf = OUT / "CentrionText-Regular.ttf"
    woff = OUT / "CentrionText-Regular.woff2"
    font.save(ttf)
    font.flavor = "woff2"
    font.save(woff)
    for path in (ttf, woff):
        with TTFont(path, checkChecksums=2) as check:
            assert check.getBestCmap() and check["head"].unitsPerEm == 1000
        print(path.name)


if __name__ == "__main__":
    main()
