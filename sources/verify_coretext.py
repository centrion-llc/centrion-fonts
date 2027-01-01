"""Compare the TTF and WOFF2 character maps using macOS CoreText."""
import ctypes as c
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    cf = c.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    ct = c.CDLL("/System/Library/Frameworks/CoreText.framework/CoreText")

    def bind(lib, name, result, *args):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = result, list(args)
        return fn

    ptr, integer = c.c_void_p, c.c_long
    url_create = bind(cf, "CFURLCreateFromFileSystemRepresentation", ptr, ptr, c.c_char_p, integer, c.c_bool)
    count = bind(cf, "CFArrayGetCount", integer, ptr)
    item = bind(cf, "CFArrayGetValueAtIndex", ptr, ptr, integer)
    release = bind(cf, "CFRelease", None, ptr)
    descriptors = bind(ct, "CTFontManagerCreateFontDescriptorsFromURL", ptr, ptr)
    create = bind(ct, "CTFontCreateWithFontDescriptor", ptr, ptr, c.c_double, ptr)
    glyph_count = bind(ct, "CTFontGetGlyphCount", integer, ptr)
    glyphs = bind(ct, "CTFontGetGlyphsForCharacters", c.c_bool, ptr,
                  c.POINTER(c.c_uint16), c.POINTER(c.c_uint16), integer)
    codepoints = [n for n in range(32, 0xfffe) if not 0xd800 <= n <= 0xdfff]
    chars = (c.c_uint16 * len(codepoints))(*codepoints)

    def inspect(path):
        raw = str(path.resolve()).encode()
        url = url_create(None, raw, len(raw), False)
        array = descriptors(url) if url else None
        font = None
        try:
            if not array or count(array) != 1:
                raise ValueError(f"Cannot read one font descriptor from {path}")
            font = create(item(array, 0), 12, None)
            if not font:
                raise ValueError(f"Cannot create font from {path}")
            result = (c.c_uint16 * len(codepoints))()
            glyphs(font, chars, result, len(codepoints))
            return glyph_count(font), {cp: gid for cp, gid in zip(codepoints, result) if gid}
        finally:
            for obj in (font, array, url):
                if obj:
                    release(obj)

    for family in ("CentrionSerif-Regular", "CentrionText-Regular"):
        a = inspect(ROOT / "fonts/ttf" / (family + ".ttf"))
        b = inspect(ROOT / "fonts/webfonts" / (family + ".woff2"))
        if a != b:
            raise ValueError(f"{family}: glyph counts or BMP character maps differ")
        print(f"{family}: CoreText decoded both formats; {a[0]} glyphs, {len(a[1])} mapped BMP characters, identical glyph IDs")


if __name__ == "__main__":
    main()
