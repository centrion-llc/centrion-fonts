# Local build and QA results

## Environment

CPython 3.11.18 was built from the official python.org source archive into
the project-local virtual environment using the existing Xcode toolchain
and OpenSSL. The archive SHA-256 matched the python.org release page.
No system installation or settings changes were needed.

The PyPI packages installed include fonttools 4.69.1, Brotli 1.2.1,
skia-pathops 0.9.2, ufoLib2 0.19.1 and FontBakery 1.1.0 with its Google Fonts
extra. The full resolved package list is in `.venv/qa/pip-freeze.txt`.
`pip check` passed.

The official Fontspector 1.9.3 Apple Silicon release archive matched the
SHA-256 published in GitHub release metadata. macOS `spctl --assess --type
execute` returned 3 (rejected), although `codesign --verify --strict`
succeeded. The binary was not installed or executed. No security override
was used. Fontspector QA remains blocked.

## Build and checks

`PYTHON=.venv/bin/python ./sources/build.sh` completed successfully.
Repeated builds produced identical SHA-256 hashes for all four outputs.
FontTools decoded both TTF/WOFF2 pairs and verified 319 Latin Core codepoints
per family. CoreText opened both formats with matching BMP character maps.
Four unit tests passed, including Latin mark shaping and metadata checks.
The optional UFO exports were generated in `.venv/qa/ufo-export/` and their
feature code compiled successfully.

FontBakery 1.1.0 `check-googlefonts` was run with network checks enabled,
separately for each family. Both commands exited 0.

| Family | PASS | WARN | INFO | SKIP | FAIL |
| --- | ---: | ---: | ---: | ---: | ---: |
| Centrion Serif | 114 | 7 | 10 | 105 | 0 |
| Centrion Text | 115 | 6 | 10 | 105 | 0 |

Reports and logs are in `.venv/qa/CentrionSerif-Regular-network.json`,
`.venv/qa/CentrionText-Regular-network.json` and the corresponding `.log`
files. Remaining warnings concern decomposed carons, contour counts, missing
article metadata, unreachable subsets, auxiliary language coverage and
unregistered vendor ID. Serif also has jaggy-segment warnings. These need
design, metadata or onboarding decisions. No vendor ID or language coverage
was invented.

## Changes

`sources/finish.py` sets the Roman STAT link, smart-dropout instructions and
Latin script metadata. `sources/extend.py` adds contextual dot removal,
restores the dot on standalone iogonek and builds a dotted circle using the
existing period design. The other existing glyph outlines are unchanged.
The four font binaries were rebuilt. The SVG and existing UFO files remain
unchanged. `sources/tests/test_shaping.py` covers the new layout behavior.

The local checks do not establish Google Fonts acceptance. Fontspector and
the remaining review items are outstanding.
