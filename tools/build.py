"""Compile all masters and optionally assemble the illustrated distribution."""
import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from sources import family

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build"


def build_fonts(directory, epoch):
    files = []
    for name, style in family.FACES:
        filename = name.replace(" ", "") + "-" + style + ".ttf"
        path = directory / filename
        print("Building", filename, flush=True)
        font = family.compile_face(path, name, style)
        # TrueType counts seconds from 1904; never encode the runner clock.
        font.recalcTimestamp = False
        font["head"].created = font["head"].modified = epoch + 2082844800
        for record in font["name"].names:
            if record.nameID == 5:
                record.string = ("Version " + family.VERSION).encode(record.getEncoding())
        font.save(path)
        font.flavor = "woff2"
        font.save(path.with_suffix(".woff2"))
        files.extend((path, path.with_suffix(".woff2")))
    return files


def offline_readme(data):
    # Unwrap only pinned images whose click target is the matching local PNG.
    return re.sub(
        rb'\[(!\[[^\]]+\])\(https://cdn\.jsdelivr\.net/gh/SchemaFoxLabs/LABS-Font-Achromat@'
        rb'[0-9a-f]{64}/(\w+\.png)\)\]\(\2\)', rb'\1(\2)', data)


def package(directory, files, epoch):
    date = datetime.fromtimestamp(epoch, timezone.utc)
    archive = directory / f"Achromat-Family-{family.VERSION}-EA.zip"
    # Historical plates are documentation inputs, not prerequisites for font builds.
    docs = ["README.md", "Specimen.txt"] + [plate + suffix + ".png"
            for plate in ("Achromat", "Styles", "Specimen", "Reading", "Letterforms", "Spacing")
            for suffix in ("", "-dark")] + ["OFL.txt", "achromat.css"]
    with ZipFile(archive, "w") as output:
        for path in [*sorted(files), *(ROOT / name for name in docs)]:
            entry = ZipInfo(path.name, date.timetuple()[:6])
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            data = path.read_bytes()
            if path.name == "README.md":
                data = offline_readme(data)
            output.writestr(entry, data, compress_type=ZIP_DEFLATED)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum = archive.with_suffix(".zip.sha256")
    checksum.write_bytes(f"{digest}  {archive.name}\n".encode())
    return archive, checksum


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", action="store_true", help="also build the EA ZIP and SHA-256")
    args = parser.parse_args()
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH", family.EPOCH))
    os.environ["SOURCE_DATE_EPOCH"] = str(epoch)
    OUTPUT.mkdir(exist_ok=True)
    # Keep failures and intermediate unhinted files out of the final output.
    with TemporaryDirectory(dir=OUTPUT) as workspace:
        directory = Path(workspace)
        files = build_fonts(directory, epoch)
        if args.package:
            files.extend(package(directory, files, epoch))
        for path in files:
            path.replace(OUTPUT / path.name)


if __name__ == "__main__":
    main()
