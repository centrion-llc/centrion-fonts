"""Build both families from SVG sources into fonts/ without modifying sources."""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "sources"
FAMILIES = ("CentrionSerif-Regular", "CentrionText-Regular")
MODULES = {
    "fontTools": "fonttools[woff]",
    "brotli": "Brotli",
    "pathops": "skia-pathops",
    "ufoLib2": "ufoLib2",
}


def check_dependencies():
    missing = [package for module, package in MODULES.items()
               if importlib.util.find_spec(module) is None]
    if missing:
        raise SystemExit("Missing build dependencies: " + ", ".join(missing))


def run(ufo_dir=None):
    check_dependencies()
    if ufo_dir is not None:
        ufo_dir = ufo_dir.resolve()
        for family in FAMILIES:
            target = ufo_dir / (family.split("-")[0] + ".ufo")
            if target.exists():
                raise SystemExit(f"Refusing to overwrite existing UFO: {target}")
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1767225600")
    from extend import main as extend
    from finish import finish
    from verify import verify_font_pair

    # All intermediate files stay outside the source and output directories.
    with TemporaryDirectory() as tmp:
        stage = Path(tmp)
        subprocess.run([sys.executable, str(SOURCES / "display/build.py"), str(stage)], check=True)
        subprocess.run([sys.executable, str(SOURCES / "text/build.py"),
                        str(stage / (FAMILIES[0] + ".ttf")), str(stage)], check=True)
        with TemporaryDirectory() as raw:
            for family in FAMILIES:
                target = stage / (family + ".ttf")
                original = Path(raw) / target.name
                shutil.copy2(target, original)
                extend(original, target)
                finish(target, ufo_dir)
                verify_font_pair(target, target.with_suffix(".woff2"))

        for family in FAMILIES:
            for suffix, directory in ((".ttf", "ttf"), (".woff2", "webfonts")):
                destination = ROOT / "fonts" / directory
                destination.mkdir(parents=True, exist_ok=True)
                shutil.copy2(stage / (family + suffix), destination / (family + suffix))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-ufo", type=Path, help="Export UFOs to a directory without existing family UFOs")
    run(parser.parse_args().export_ufo)
