# Centrion Fonts

![Centrion font specimen](specimen.png)

Centrion Serif is a display family with a subtle forward lean. Centrion Text is a lighter upright companion for captions and reading. The uppercase C and Ç retain the Display outlines.

## Fonts

- TrueType files are in `fonts/ttf/`.
- WOFF2 files are in `fonts/webfonts/`.
- Both directories contain Centrion Serif Regular and Centrion Text Regular.

The font software is licensed under the SIL Open Font License 1.1. See OFL.txt.

## Sources and building

Editable base outlines are in `sources/display/glyphs/`. The build uses
`sources/text/build.py` to derive the Text outlines and `sources/extend.py`
to add Latin Core characters and OpenType features. UFO exports are included
in `sources/ufo/` for inspection and editing. The SVGs and build scripts are
the inputs for the reproducible build. Changes to UFO exports are not
automatically incorporated into that build.

With the dependencies in `requirements.txt` available, run from the repository root

    ./sources/build.sh

Set `PYTHON` to select a specific Python executable. The command builds both families in a temporary directory, checks the font
pairs and writes the TTF and WOFF2 files to `fonts/`. Existing UFO exports
are preserved. To export UFOs alongside a build, use a new directory

    python3 sources/build_all.py --export-ufo /path/to/new-ufo-directory

For a dependency-free container check, run `python3 sources/verify.py`.
With fontTools and Brotli available, add `--fonttools` to decode and compare
the font pairs and check Latin Core coverage.

The Latin Core reference data comes from
https://github.com/googlefonts/glyphsets.

## Design and production

The design was developed from the Centrion mark with AI assistance. AI tools assisted with outline generation, refinement and build scripts. The source files contain the editable outlines and the procedures used to build both families.

The Latin Core reference data is from Google Fonts Glyphsets and is distributed under Apache 2.0. See licenses/glyphsets-LICENSE.txt.
