# Local preparation for Google Fonts #11778 and #11779

## Repository and structure

The origin is https://github.com/centrion-llc/centrion-fonts.git . Before
editing, local HEAD, origin/main and the remote HEAD were all
`28a46cb8103954b22d6476cc9c52186cb3bc4b3d`. The working tree was clean.

The [upstream guide](https://googlefonts.github.io/gf-guide/upstream.html)
calls for sources under `sources/`, a one-command build script or config,
and separate format directories under `fonts/`. The SVG inputs, scripts,
Latin Core reference and existing UFOs are now under `sources/`.
The unchanged font files are in `fonts/ttf/` and `fonts/webfonts/`.
`sources/build.sh` invokes the build without installing anything. The build
uses a temporary directory and verifies the resulting font pairs before
copying them to `fonts/`. Existing UFOs are preserved unless a new export
directory is explicitly requested. SVGs and scripts remain the authoritative
build inputs.

The root OFL, authors file, Glyphsets license, specimen and AI disclosure
are retained. The existing AUTHORS entry contains no contact information and
there is no CONTRIBUTORS.txt. The guide requests these records. Confirm
actual author and contributor details before supplying them. The project
template's automation is optional according to the guide. No claims about
copyright ownership, name uniqueness or maintenance commitments were added.

## Checks performed

On macOS arm64, Python 3.15.3 and 3.14.7 were available. Neither had the build
dependencies. No packages were downloaded or installed.

- `python3 sources/verify.py` passed for all four files. Both TTFs have
  16 tables with valid table checksums. Both WOFF2 headers have consistent
  lengths and 16 tables.
- `python3 sources/verify_coretext.py` passed. CoreText opened both formats
  for each family. Each has 332 glyphs and 326 mapped BMP characters, with
  identical glyph IDs for the two formats. This does not compare outlines or
  establish Google Fonts Latin Core coverage.
- `python3 -m unittest discover -s sources/tests -v` passed three tests,
  including truncated files and a corrupted TTF table.
- All Python files parsed with `ast.parse`; `bash -n sources/build.sh` passed.
- A Git blob hash comparison verified 769 moved non-Python files unchanged,
  including all four font binaries and the existing UFO data.
- `fc-scan` read both TTFs but returned exit 1 for both WOFF2 files. This
  installation's FreeType does not link Brotli. CoreText independently opened
  the WOFF2 files.
- `./sources/build.sh` exited 1 at its dependency preflight, reporting
  `fonttools[woff], Brotli, skia-pathops, ufoLib2` missing. No font build ran.
- `python3 sources/verify.py --fonttools` could not import fontTools.
  FontBakery and Fontspector were absent. Their Google Fonts profiles were
  not run. There are no fresh quality warnings or pass counts to report.
  The issue bot's earlier observations are historical and remain unverified
  against this local build.

## Proposed isolated environment

Use CPython 3.11 as a conservative candidate. Current fontTools metadata
requires 3.11 or later, ufoLib2 requires 3.10 or later, and FontBakery 1.1.0
requires 3.9 or later. Native wheel availability and dependency resolution
on this Mac still need testing. The installed 3.14 and 3.15 versions were
not validated for the dependency set. Python 3.11 is not currently on PATH.

The existing `requirements.txt` lists `fonttools[woff]>=4.55,<5`,
`brotli>=1.1,<2`, `skia-pathops>=0.9,<1` and `ufoLib2>=0.16,<1`.
For the Python QA profile, add `fontbakery[googlefonts]`. Let pip resolve
their transitive dependencies. After a successful run, record the resolved
versions for repeatable builds. Fontspector is a separate Rust CLI and can
be used without installing a Python package for it.

After authorization to install software, with CPython 3.11 already available,
the proposed commands from the repository root are

    python3.11 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt 'fontbakery[googlefonts]'
    .venv/bin/python -m pip check
    PYTHON=.venv/bin/python ./sources/build.sh
    .venv/bin/python sources/verify.py --fonttools
    .venv/bin/fontbakery check-googlefonts --json fontbakery-report.json fonts/ttf/*.ttf

For Fontspector, obtain the official Apple Silicon release from the linked
releases page, verify the release checksum if provided, and place the
executable in `.venv/bin/fontspector`. Then run

    .venv/bin/fontspector --profile googlefonts --skip-network --json fontspector-report.json fonts/ttf/*.ttf

The offline run skips network checks. Review those separately if needed.
The build overwrites the four outputs after validation. Review their diff,
and investigate QA warnings before any submission. The build has not yet
been executed successfully in this environment.

Official references

- https://pypi.org/project/fonttools/
- https://pypi.org/project/Brotli/
- https://pypi.org/project/skia-pathops/
- https://pypi.org/project/ufoLib2/
- https://pypi.org/project/fontbakery/
- https://fontbakery.readthedocs.io/en/stable/user/USAGE.html
- https://github.com/fonttools/fontspector/blob/main/INSTALLATION.md
- https://github.com/fonttools/fontspector/releases
- https://github.com/fonttools/fontspector/blob/main/USING.md

No commit, push, issue comment or checklist change was made. Google Fonts
acceptance and human design review remain pending.
