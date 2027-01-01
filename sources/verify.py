"""Check font containers with the standard library and font data with fontTools."""
import argparse
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = ("CentrionSerif-Regular", "CentrionText-Regular")


def check_container(path):
    data = path.read_bytes()
    if path.suffix == ".woff2":
        if len(data) < 48 or data[:4] != b"wOF2":
            raise ValueError(f"{path}: invalid WOFF2 header")
        length, tables, reserved, sfnt_size, compressed_size = struct.unpack_from(">IHHII", data, 8)
        if length != len(data) or not tables or reserved or not sfnt_size or compressed_size > len(data) - 48:
            raise ValueError(f"{path}: invalid WOFF2 lengths or table count")
        return f"WOFF2, {tables} tables, {length} bytes (header only)"
    if len(data) < 12 or data[:4] != b"\x00\x01\x00\x00":
        raise ValueError(f"{path}: not a TrueType sfnt")
    tables = struct.unpack_from(">H", data, 4)[0]
    if not tables or 12 + tables * 16 > len(data):
        raise ValueError(f"{path}: invalid table directory")
    tags = set()
    for i in range(tables):
        tag, checksum, offset, size = struct.unpack_from(">4sIII", data, 12 + 16 * i)
        if tag in tags or offset + size > len(data) or offset % 4:
            raise ValueError(f"{path}: invalid table {tag!r}")
        tags.add(tag)
        table = data[offset:offset + size]
        if tag == b"head" and size >= 12:
            table = table[:8] + b"\0\0\0\0" + table[12:]
        table += b"\0" * (-len(table) % 4)
        actual = sum(v[0] for v in struct.iter_unpack(">I", table)) & 0xffffffff
        if actual != checksum:
            raise ValueError(f"{path}: checksum mismatch in {tag!r}")
    if not {b"head", b"name", b"cmap", b"glyf", b"loca", b"hmtx"} <= tags:
        raise ValueError(f"{path}: missing required TrueType tables")
    return f"TTF, {tables} tables, {len(data)} bytes, table checksums valid"


def verify_font_pair(ttf, woff):
    from fontTools.agl import toUnicode
    from fontTools.ttLib import TTFont
    core = (ROOT / "sources/GF_Latin_Core.txt").read_text(encoding="utf-8").splitlines()
    characters = {ord(ch) for name in core if name and not name.startswith("#")
                  for ch in toUnicode(name)}
    with TTFont(ttf, checkChecksums=2) as a, TTFont(woff, checkChecksums=2) as b:
        if a.getBestCmap() != b.getBestCmap() or a.getGlyphOrder() != b.getGlyphOrder():
            raise ValueError(f"{ttf}: TTF and WOFF2 character maps or glyph orders differ")
        if a["hmtx"].metrics != b["hmtx"].metrics:
            raise ValueError(f"{ttf}: TTF and WOFF2 metrics differ")
        missing = characters - set(a.getBestCmap())
        if missing:
            raise ValueError(f"{ttf}: missing Latin Core codepoints " +
                             ", ".join(f"U+{n:04X}" for n in sorted(missing)))
        for font in (a, b):
            if not {"glyf", "GPOS", "GSUB", "name", "OS/2"} <= set(font.keys()):
                raise ValueError(f"{ttf}: missing production tables")
            for name in font.getGlyphOrder():
                font["glyf"][name].getCoordinates(font["glyf"])
    print(f"Verified {ttf.name} and {woff.name}: {len(characters)} Latin Core codepoints")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonttools", action="store_true", help="Also decode and compare both formats")
    args = parser.parse_args()
    for family in FAMILIES:
        ttf = ROOT / "fonts/ttf" / (family + ".ttf")
        woff = ROOT / "fonts/webfonts" / (family + ".woff2")
        for path in (ttf, woff):
            print(f"{path.relative_to(ROOT)}: {check_container(path)}")
        if args.fonttools:
            verify_font_pair(ttf, woff)


if __name__ == "__main__":
    main()
