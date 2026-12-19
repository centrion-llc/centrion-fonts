"""Rebuild both families from the editable SVGs and add Latin Core."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, shutil, sys
from fontTools.ttLib import TTFont
from extend import main as extend

ROOT = Path(__file__).resolve().parents[1]

def run():
    subprocess.run([sys.executable, str(ROOT/'source/display/build.py')], check=True)
    display = ROOT/'centrionserif/CentrionSerif-Regular.ttf'
    shutil.copy2(ROOT/'source/display/dist/CentrionSerif-Regular.ttf', display)
    subprocess.run([sys.executable, str(ROOT/'source/text/build.py')], check=True)
    text = ROOT/'centriontext/CentrionText-Regular.ttf'
    with TemporaryDirectory() as tmp:
        for target in (display, text):
            source = Path(tmp)/target.name
            shutil.copy2(target, source)
            extend(source, target)
            with TTFont(target) as font:
                font.flavor='woff2'
                font.save(target.with_suffix('.woff2'))

if __name__ == '__main__':
    run()
    from finish import run as finish
    finish()
