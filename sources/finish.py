"""Apply project metadata and export editable UFO sources."""
from pathlib import Path
import unicodedata
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from ufoLib2 import Font
from extend import MARKS

COPYRIGHT = "Copyright 2026 The Centrion Project Authors (https://github.com/centrion-llc/centrion-fonts)"
LICENSE = "This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org"

def finish(path, ufo_dir=None):
    with TTFont(path) as f:
        import pathops
        from fontTools.pens.ttGlyphPen import TTGlyphPen
        from fontTools.pens.cu2quPen import Cu2QuPen
        from fontTools.otlLib.builder import buildStatTable
        glyf=f["glyf"]
        for name in f.getGlyphOrder():
            g=glyf[name]
            if g.numberOfContours <= 0 or g.isComposite():
                continue
            if name not in {"C","Ccedilla"}:
                outline=pathops.Path()
                g.draw(outline.getPen(),glyf)
                outline=pathops.simplify(outline,clockwise=True)
                outline.convertConicsToQuads()
                pen=TTGlyphPen(None)
                outline.draw(Cu2QuPen(pen,max_err=0.75))
                g=pen.glyph()
                g.recalcBounds(glyf)
                glyf[name]=g
                advance,_=f["hmtx"].metrics[name]
                f["hmtx"].metrics[name]=(advance,g.xMin)
            if g.numberOfContours > 0:
                g.flags[0] &= ~0x40
        names=f["name"]
        values={0:COPYRIGHT, 8:"Centrion", 9:"Centrion", 13:LICENSE, 14:"https://openfontlicense.org"}
        names.names=[r for r in names.names if r.nameID not in {0,7,8,9,10,11,12,13,14}]
        for id,value in values.items():
            names.setName(value,id,3,1,0x409)
            names.setName(value,id,1,0,0)
        os2=f["OS/2"]
        os2.version=4
        os2.fsType=0
        os2.fsSelection=(os2.fsSelection & ~0x21) | 0xC0
        os2.sTypoAscender=1000
        os2.sTypoDescender=-400
        os2.sTypoLineGap=0
        os2.usWinAscent=1000
        os2.usWinDescent=400
        os2.ulCodePageRange1=1
        os2.ulCodePageRange2=0
        f["hhea"].ascent=1000
        f["hhea"].descent=-400
        f["hhea"].lineGap=0
        from fontTools.ttLib import newTable
        if "gasp" not in f:
            f["gasp"]=newTable("gasp")
        f["gasp"].gaspRange={65535:15}
        if "STAT" not in f:
            buildStatTable(f, [
                {"tag":"wght","name":"Weight","values":[{"value":400,"name":"Regular","flags":2}]},
                {"tag":"ital","name":"Italic","values":[{"value":0,"linkedValue":1,"name":"Roman","flags":2}]}
            ])
        if "meta" not in f:
            f["meta"] = newTable("meta")
        # Both designs are Latin-script typefaces.
        f["meta"].data.update({"dlng": "Latn", "slng": "Latn"})
        # Enable smart dropout control without changing glyph outlines.
        from fontTools.ttLib.tables.ttProgram import Program
        if "prep" not in f:
            f["prep"] = newTable("prep")
            f["prep"].program = Program()
            f["prep"].program.fromBytecode(bytes.fromhex("B8 01 FF 85 B0 04 8D"))
            f["maxp"].maxStackElements = max(f["maxp"].maxStackElements, 1)
        f.save(path)
    with TTFont(path) as f:
        f.flavor="woff2"
        f.save(path.with_suffix(".woff2"))
    if ufo_dir is None:
        return
    with TTFont(path) as f:
        ufo=Font()
        n=f["name"]
        family=n.getDebugName(1)
        style=n.getDebugName(2)
        ufo.info.familyName=family
        ufo.info.styleName=style
        ufo.info.unitsPerEm=f["head"].unitsPerEm
        ufo.info.ascender=f["hhea"].ascent
        ufo.info.descender=f["hhea"].descent
        ufo.info.capHeight=f["OS/2"].sCapHeight
        ufo.info.xHeight=f["OS/2"].sxHeight
        ufo.info.versionMajor=1
        ufo.info.versionMinor=0
        ufo.info.copyright=COPYRIGHT
        ufo.info.openTypeNameDesigner="Centrion"
        ufo.info.openTypeNameManufacturer="Centrion"
        ufo.info.openTypeNameLicense=LICENSE
        ufo.info.openTypeNameLicenseURL="https://openfontlicense.org"
        ufo.info.openTypeOS2WeightClass=f["OS/2"].usWeightClass
        glyphset=f.getGlyphSet()
        cmap=f.getBestCmap()
        reverse={}
        for cp,name in cmap.items():
            reverse.setdefault(name,[]).append(cp)
        for name in f.getGlyphOrder():
            glyph=ufo.newGlyph(name)
            glyph.width=f["hmtx"].metrics[name][0]
            glyph.unicodes=reverse.get(name,[])
            glyphset[name].drawPoints(glyph.getPointPen())
        for table in f["kern"].kernTables:
            ufo.kerning.update(table.kernTable)
        digits=[cmap[ord(str(i))] for i in range(10)]
        top=[cmap[ord(c)] for c in MARKS if ord(c) in cmap and c not in '\u0327\u0328\u0326']
        bottom=[cmap[ord(c)] for c in '\u0327\u0328\u0326' if ord(c) in cmap]
        fea=[]
        for name in top:
            fea.append(f"markClass {name} <anchor 0 0> @TOP;")
        for name in bottom:
            fea.append(f"markClass {name} <anchor 0 0> @BOTTOM;")
        fea.append("@Above = [" + " ".join(top) + "];")
        fea.append("@Below = [" + " ".join(bottom) + "];")
        fea.append("feature ccmp {")
        for source, target in (("i", cmap[0x131]), ("j", cmap[0x237]),
                               (cmap[0x12f], "iogonek.dotless")):
            fea.append(f"sub {source}' @Above by {target};")
            fea.append(f"sub {source}' @Below @Above by {target};")
        fea.append("} ccmp;")
        fea.append("feature mark {")
        for cp,name in list(sorted(cmap.items())) + [(0x131, "iogonek.dotless")]:
            ch=chr(cp)
            if cp != 0x25cc and (not ch.isalpha() or not unicodedata.name(ch,'').startswith('LATIN')):
                continue
            bp=BoundsPen(None)
            glyphset[name].draw(bp)
            if not bp.bounds:
                continue
            x0,y0,x1,y1=bp.bounds
            mid=round((x0+x1)/2)
            fea.append(f"pos base {name} <anchor {mid} {round(y1+28)}> mark @TOP <anchor {mid} {round(y0+4)}> mark @BOTTOM;")
        fea.append("} mark;")
        fea.append("feature tnum {")
        fea.extend(f"sub {d} by {d}.tf;" for d in digits)
        fea.append("} tnum;")
        ufo.features.text="\n".join(fea)+"\n"
        out=ufo_dir/(family.replace(" ","")+".ufo")
        out.parent.mkdir(parents=True,exist_ok=True)
        if out.exists():
            raise FileExistsError(out)
        ufo.save(out)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("font", type=Path)
    parser.add_argument("--ufo-dir", type=Path)
    args = parser.parse_args()
    finish(args.font, args.ufo_dir)
