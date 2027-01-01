"""Add Latin Core accents and symbols to a Centrion TTF."""
from pathlib import Path
import math
import sys, unicodedata
import pathops
from fontTools.agl import toUnicode
from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.svgLib.path import parse_path
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

HERE = Path(__file__).resolve().parent

# Center lines in font coordinates.
SYMBOLS = {
 '$': ['M450 580 C390 720 135 710 105 550 C65 365 460 405 460 215 C460 30 150 5 75 170','M270 760 L270 -60'],
 '%': ['M100 0 L500 700','M150 700 C-5 700 0 390 150 390 C300 390 305 700 150 700 Z','M450 310 C295 310 300 0 450 0 C600 0 605 310 450 310 Z'],
 '&': ['M505 40 L190 425 C20 625 185 770 310 655 C445 510 65 345 65 160 C65 -65 425 -30 505 340'],
 '+': ['M70 350 L450 350','M260 160 L260 540'],
 '−': ['M70 350 L450 350'],
 '=': ['M70 430 L450 430','M70 270 L450 270'],
 '<': ['M445 540 L80 350 L445 160'],
 '>': ['M75 540 L440 350 L75 160'],
 '^': ['M80 420 L260 690 L440 420'],
 '~': ['M70 340 Q165 490 260 350 Q355 210 450 360'],
 '#': ['M150 0 L250 700','M350 0 L450 700','M70 250 L485 250','M90 460 L505 460'],
 '@': ['M450 125 C300 -60 40 45 40 350 C40 730 520 775 540 390 Q560 200 435 220 Q390 225 410 400 C360 580 170 495 170 310 C170 120 360 145 410 400'],
 '¢': ['M430 475 C280 625 95 495 95 300 C95 100 300 10 430 150','M265 620 L265 0'],
 '£': ['M450 580 C410 740 170 745 160 545 L160 180 Q160 70 70 30 L470 30','M65 350 L350 350'],
 '¥': ['M65 700 L260 370 L455 700','M260 370 L260 0','M110 320 L410 320','M110 200 L410 200'],
 '§': ['M430 620 C350 760 110 680 130 540 C155 415 420 430 420 270 C420 100 130 90 100 260','M100 260 C35 380 160 470 245 430','M420 270 C495 150 350 -10 160 40'],
 '°': ['M260 700 C100 700 100 455 260 455 C420 455 420 700 260 700 Z'],
 '¶': ['M390 700 L390 -160','M280 700 L280 -160','M280 700 C10 710 5 340 280 340'],
 '×': ['M100 520 L420 180','M420 520 L100 180'],
 '÷': ['M70 350 L450 350'],
 '€': ['M465 570 C315 820 70 675 70 350 C70 30 320 -85 465 125','M20 420 L365 420','M20 290 L340 290'],
 '™': ['M30 650 L240 650','M135 650 L135 350','M280 350 L280 650 L390 480 L500 650 L500 350'],
 '[': ['M300 770 L135 770 L135 -150 L300 -150'],
 ']': ['M135 770 L300 770 L300 -150 L135 -150'],
 '{': ['M340 770 Q170 770 180 570 Q190 370 85 310 Q190 250 180 50 Q170 -150 340 -150'],
 '}': ['M110 770 Q280 770 270 570 Q260 370 365 310 Q260 250 270 50 Q280 -150 110 -150'],
 '\\': ['M100 750 L420 -100'],
 '*': ['M260 650 L260 300','M95 560 L425 390','M95 390 L425 560'],
 '«': ['M260 490 L80 310 L260 130','M440 490 L260 310 L440 130'],
 '»': ['M80 490 L260 310 L80 130','M260 490 L440 310 L260 130'],
 '‹': ['M360 490 L160 310 L360 130'],
 '›': ['M160 490 L360 310 L160 130'],
 '–': ['M60 330 L490 330'],
 '—': ['M40 330 L860 330'],
}
MARKS = {
 '\u0300': ['M-65 115 L25 35'],
 '\u0301': ['M-25 35 L65 115'],
 '\u0302': ['M-85 35 L0 110 L85 35'],
 '\u0303': ['M-100 45 Q-55 125 0 65 Q55 5 100 85'],
 '\u0304': ['M-95 65 L95 65'],
 '\u0306': ['M-95 105 Q0 -5 95 105'],
 '\u0307': ['M0 65 L0 66'],
 '\u0308': ['M-65 65 L-65 66','M65 65 L65 66'],
 '\u030A': ['M0 130 C-110 130 -110 0 0 0 C110 0 110 130 0 130 Z'],
 '\u030B': ['M-95 35 L-25 115','M15 35 L85 115'],
 '\u030C': ['M-85 110 L0 35 L85 110'],
 '\u0327': ['M20 0 L-20 -45 Q90 -50 45 -110 Q10 -145 -50 -115'],
 '\u0328': ['M35 0 Q-85 -85 10 -120 Q40 -135 70 -105'],
 '\u0326': ['M15 -25 Q50 -65 -15 -110'],
}


def stroke(paths, width):
    total = pathops.Path()
    for d in paths:
        p = pathops.Path()
        parse_path(d, p.getPen())
        p.stroke(width, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        p.convertConicsToQuads()
        total = pathops.op(total, p, pathops.PathOp.UNION, clockwise=True)
    return total


def transformed(path, matrix):
    out = pathops.Path()
    path.draw(TransformPen(out.getPen(), matrix))
    return out


def main(src, dest):
    f = TTFont(src)
    glyf, hmtx = f['glyf'], f['hmtx'].metrics
    cmap = f.getBestCmap().copy()
    order = list(f.getGlyphOrder())
    stroke_width = 48 if 'Text' in str(src) else 58

    def base(ch, scale=1, dx=0, dy=0, sy=None):
        name = cmap[ord(ch)]
        p = pathops.Path()
        glyf[name].draw(TransformPen(p.getPen(), (scale,0,0,sy if sy is not None else scale,dx,dy)), glyf)
        return p

    def union(a, b):
        return pathops.op(a, b, pathops.PathOp.UNION, clockwise=True)

    def add_unencoded(name, path, advance):
        if name in hmtx:
            raise ValueError(f"Duplicate glyph: {name}")
        path = pathops.simplify(path, clockwise=True)
        path.convertConicsToQuads()
        pen = TTGlyphPen(None)
        path.draw(Cu2QuPen(pen, 0.75))
        g = pen.glyph()
        g.recalcBounds(glyf)
        glyf[name] = g
        hmtx[name] = (advance, getattr(g, 'xMin', 0))
        order.append(name)

    def add(ch, name, path, advance):
        if name in hmtx:
            name = f'uni{ord(ch):04X}'
        add_unencoded(name, path, advance)
        cmap[ord(ch)] = name

    entries = [n for n in (HERE/'GF_Latin_Core.txt').read_text().splitlines()
               if n and not n.startswith('#')]
    entries += ['Tbar', 'tbar']
    for name in entries:
        ch = toUnicode(name)
        if len(ch) != 1 or ord(ch) in cmap:
            continue
        nfd = unicodedata.normalize('NFD', ch)
        if len(nfd) == 2 and ord(nfd[0]) in cmap and nfd[1] in MARKS:
            letter, mark = nfd
            if ch == 'į':
                # Preserve the dot on standalone iogonek. Retain the former
                # dotless outline for use before an above mark.
                dotless = base('ı')
                bp = BoundsPen(None)
                glyf[cmap[0x131]].draw(bp, glyf)
                x0, y0, x1, y1 = bp.bounds
                ogonek = transformed(stroke(MARKS['\u0328'], stroke_width),
                                     (1, 0, 0, 1, x1 - 28, y0 + 4))
                add_unencoded("iogonek.dotless", union(dotless, ogonek),
                              hmtx[cmap[0x131]][0])
            elif letter == 'i' and 0x131 in cmap:
                letter = 'ı'
            p = base(letter)
            bp = BoundsPen(None)
            glyf[cmap[ord(letter)]].draw(bp, glyf)
            x0,y0,x1,y1 = bp.bounds
            adv = hmtx[cmap[ord(letter)]][0]
            below = mark in '\u0327\u0328\u0326'
            y = y0 + 4 if below else y1 + 28
            x = x1-28 if mark == '\u0328' else (x0+x1)/2
            p = union(p, transformed(stroke(MARKS[mark], stroke_width), (1,0,0,1,x,y)))
            add(ch, name, p, adv)
            continue
        if ch in MARKS:
            add(ch, name, stroke(MARKS[ch], stroke_width), 0)
            continue
        if ch in SYMBOLS:
            p = stroke(SYMBOLS[ch], stroke_width)
            if ch == '÷':
                p = union(p, stroke(['M260 520 L260 521','M260 180 L260 181'], stroke_width*1.5))
            add(ch, name, p, 920 if ch == '—' else 560)
            continue
        bars = {'Ø':('O','M85 20 L485 690'), 'ø':('o','M65 0 L400 500'),
                'Ð':('D','M10 350 L300 350'), 'Đ':('D','M10 350 L300 350'),
                'đ':('d','M190 610 L440 610'), 'Ħ':('H','M20 510 L520 510'),
                'ħ':('h','M15 540 L350 540'), 'Ł':('L','M5 250 L350 480'),
                'ł':('l','M0 220 L240 440'),
                'Ŧ':('T','M100 350 L430 350'), 'ŧ':('t','M40 320 L275 320')}
        if ch in bars:
            letter, line = bars[ch]
            add(ch, name, union(base(letter),stroke([line],stroke_width)), hmtx[cmap[ord(letter)]][0])
            continue
        if ch in 'ÆæŒœ':
            a,b = {'Æ':('A','E'),'æ':('a','e'),'Œ':('O','E'),'œ':('o','e')}[ch]
            wa,wb = (hmtx[cmap[ord(c)]][0] for c in (a,b))
            add(ch,name,union(base(a,.72,sy=1),base(b,.72,wa*.65,sy=1)),round(wa*.65+wb*.72))
            continue
        if ch in 'ßẞ':
            shape = pathops.Path()
            parse_path("M60 -170 L60 480 C60 650 148 740 280 740 C392 740 463 675 463 576 Q463 476 345 410 C443 376 488 307 488 205 C488 70 382 -10 244 -10 L216 -10 L216 65 Q391 65 391 210 C391 305 335 355 240 370 L240 425 C328 467 369 512 369 580 C369 641 337 676 276 676 C199 676 153 608 153 490 L153 -170 Z",shape.getPen())
            if ch == 'ẞ':
                shape=transformed(shape,(1,0,0,.93,0,158))
            add(ch,name,shape,550)
            continue
        if ch in 'Þþ':
            p = base('P',1,0,105,sy=.70) if ch=='Þ' else base('b')
            p = union(p,stroke(['M120 0 L120 700'] if ch=='Þ' else ['M110 0 L110 -170'],stroke_width*1.6))
            add(ch,name,p,550 if ch=='Þ' else hmtx[cmap[ord('b')]][0])
            continue
        if ch in 'ð':
            letter = {'Þ':'P','þ':'p','ß':'B','ẞ':'B','ð':'d'}[ch]
            p = base(letter)
            if ch in 'Þþ':
                p = union(p,stroke(['M105 -170 L105 250'] if ch=='þ' else ['M105 450 L105 100'],stroke_width*1.7))
            elif ch == 'ð':
                p = union(p,stroke(['M125 570 L330 710'],stroke_width))
            else:
                p = transformed(p,(.85,0,0,.9,0,0))
            add(ch,name,p,hmtx[cmap[ord(letter)]][0])
            continue
        if ch == 'ȷ':
            clip=pathops.Path()
            parse_path("M-500 -500 L1000 -500 L1000 520 L-500 520 Z",clip.getPen())
            p = pathops.op(base('j'),clip,pathops.PathOp.INTERSECTION,clockwise=True)
            add(ch,name,p,hmtx[cmap[ord('j')]][0])
            continue
        if ch in 'ªº':
            letter = 'a' if ch=='ª' else 'o'
            add(ch,name,base(letter,.6,0,380),310)
            continue
        if ch in '©®':
            letter = 'C' if ch=='©' else 'R'
            p=stroke(['M300 710 C-50 710 -50 10 300 10 C650 10 650 710 300 710 Z'],40)
            p=union(p,base(letter,.43,170,205))
            add(ch,name,p,610)
            continue
        if ch in '¡¿':
            letter = '!' if ch=='¡' else '?'
            w=hmtx[cmap[ord(letter)]][0]
            add(ch,name,base(letter,-1,w,700),w)
            continue
        if ch in '·•…':
            p=stroke(['M100 300 L100 301'],stroke_width*(1.8 if ch=='•' else 1))
            if ch=='…':
                p=stroke(['M90 20 L90 21','M250 20 L250 21','M410 20 L410 21'],stroke_width)
            add(ch,name,p,500 if ch=='…' else 220)
            continue
        if ch in "'\"‘’‚“”„":
            count=2 if ch in '"“”„' else 1
            y=0 if ch in '‚„' else 520
            p=stroke([f'M{100+i*130} {y+140} Q{65+i*130} {y+55} {115+i*130} {y}' for i in range(count)],stroke_width)
            add(ch,name,p,130*count+80)
            continue
        if ch == '\u00a0':
            add(ch,name,pathops.Path(),hmtx[cmap[32]][0])
            continue
        spacing_marks={'`':'\u0300','´':'\u0301','ˆ':'\u0302','˜':'\u0303','¯':'\u0304',
                       '˘':'\u0306','˙':'\u0307','¨':'\u0308','˚':'\u030A','˝':'\u030B',
                       'ˇ':'\u030C','¸':'\u0327','˛':'\u0328'}
        if ch in spacing_marks:
            add(ch,name,transformed(stroke(MARKS[spacing_marks[ch]],stroke_width),(1,0,0,1,180,550)),360)
            continue
        print('Unmapped', name, repr(ch))
    if 0x25CC not in cmap:
        # Reuse the design's period as the dots of the combining-mark guide.
        period = base('.')
        bounds = BoundsPen(None)
        glyf[cmap[ord('.')]].draw(bounds, glyf)
        x0, y0, x1, y1 = bounds.bounds
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        circle = pathops.Path()
        for i in range(12):
            angle = 2 * math.pi * i / 12
            x = 260 + 165 * math.cos(angle)
            y = 250 + 190 * math.sin(angle)
            dot = transformed(period, (.45, 0, 0, .45, x - .45 * cx, y - .45 * cy))
            circle = union(circle, dot)
        add("\u25cc", "uni25CC", circle, 520)
    for table in f['cmap'].tables:
        if table.isUnicode():
            table.cmap.update({cp:n for cp,n in cmap.items() if cp <= 0xFFFF or table.format == 12})
    # Position combining marks and provide tabular figures.
    digits = [cmap[ord(str(i))] for i in range(10)]
    tab_width = max(hmtx[n][0] for n in digits) + 30
    tab_names = []
    for digit in digits:
        name = digit + '.tf'
        old = glyf[digit]
        shift = round((tab_width - hmtx[digit][0])/2)
        pen = TTGlyphPen(None)
        old.draw(TransformPen(pen,(1,0,0,1,shift,0)),glyf)
        g=pen.glyph()
        g.recalcBounds(glyf)
        glyf[name]=g
        hmtx[name]=(tab_width,g.xMin)
        order.append(name)
        tab_names.append(name)
    f.setGlyphOrder(order)
    top_marks = [cmap[ord(c)] for c in MARKS if ord(c) in cmap and c not in '\u0327\u0328\u0326']
    bottom_marks = [cmap[ord(c)] for c in '\u0327\u0328\u0326' if ord(c) in cmap]
    features = []
    for mark in top_marks:
        features.append(f"markClass {mark} <anchor 0 0> @TOP;")
    for mark in bottom_marks:
        features.append(f"markClass {mark} <anchor 0 0> @BOTTOM;")
    features.append("@Above = [" + " ".join(top_marks) + "];")
    features.append("@Below = [" + " ".join(bottom_marks) + "];")
    features.append("feature ccmp {")
    for source, target in (("i", cmap[0x131]), ("j", cmap[0x237]),
                           (cmap[0x12f], "iogonek.dotless")):
        features.append(f"sub {source}' @Above by {target};")
        features.append(f"sub {source}' @Below @Above by {target};")
    features.append("} ccmp;")
    features.append("feature mark {")
    for cp, name in list(sorted(cmap.items())) + [(0x131, "iogonek.dotless")]:
        ch=chr(cp)
        if cp != 0x25CC and (not ch.isalpha() or not unicodedata.name(ch,'').startswith('LATIN')):
            continue
        bp=BoundsPen(None)
        glyf[name].draw(bp,glyf)
        if not bp.bounds:
            continue
        x0,y0,x1,y1=bp.bounds
        mid=round((x0+x1)/2)
        features.append(f"pos base {name} <anchor {mid} {round(y1+28)}> mark @TOP <anchor {mid} {round(y0+4)}> mark @BOTTOM;")
    features.append("} mark;")
    features.append("feature tnum {")
    features.extend(f"sub {a} by {b};" for a,b in zip(digits,tab_names))
    features.append("} tnum;")
    features.append("feature kern {")
    if 'kern' in f:
        for table in f['kern'].kernTables:
            for (a,b),value in table.kernTable.items():
                features.append(f"pos {a} {b} {value};")
    features.append("} kern;")
    addOpenTypeFeaturesFromString(f, "\n".join(features))
    f.save(dest)


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
