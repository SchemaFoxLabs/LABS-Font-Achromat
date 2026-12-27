"""Check production files independently of the font generator."""
import argparse
import re
import unicodedata
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import freetype
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from sources.family import VERSION

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def advance(font, text, features=None):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, features)
    require(all(info.codepoint for info in buffer.glyph_infos), f"Missing glyph in {text}")
    return sum(pos.x_advance for pos in buffer.glyph_positions)


def ink_bounds(font, text):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    bounds = []
    for glyph, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        extent = font.get_glyph_extents(glyph.codepoint)
        top = position.y_offset + extent.y_bearing
        bounds.append((top + extent.height, top))
    return min(low for low, _ in bounds), max(high for _, high in bounds)


def check_symbols(path, shaping):
    """Compare coverage in cell coordinates, not glyph IDs or cropped images."""
    face = freetype.Face(str(path))
    pairs = ("‘’", "“”", "-−", "–—", "≈=", ",‚", "ʻʼ", "‰‱", "|¦", "`´", "+÷")
    # Each of these marks should retain at least one half-covered pixel.
    visible = "·◌|¦'`´"
    symbols = sorted(set("".join(pairs) + visible))
    for size in (*range(12, 19), 24):
        face.set_pixel_sizes(0, size)
        for phase in range(0, 64, 4):
            face.set_transform(freetype.Matrix(65536, 0, 0, 65536), freetype.Vector(phase, 0))
            for flags in (0, freetype.FT_LOAD_NO_HINTING):
                masks = {}
                context = f"{path.name}: {size}px, phase {phase}/64, flags {flags}"
                for char in symbols:
                    face.load_char(char, freetype.FT_LOAD_RENDER | flags)
                    slot = face.glyph
                    bitmap = slot.bitmap
                    coverage = bytes(bitmap.buffer)
                    masks[char] = {(slot.bitmap_left+col, slot.bitmap_top-row)
                                   for row in range(bitmap.rows) for col in range(bitmap.width)
                                   if coverage[row*bitmap.pitch+col] >= 128}
                    require(masks[char], f"{context}: faint {char}")
                for first, second in pairs:
                    require(masks[first] != masks[second], f"{context}: identical {first}{second}")
    # Legacy negative pairs can pull the tip into an adjacent upright.
    for text in ("I‘", "t’", "a’", "“t", "”Y", "t”"):
        require(advance(shaping, text) >= advance(shaping, text, {"kern": False}),
                f"{path.name}: negative quote kerning in {text}")


def check_breathings(path):
    """Compare in baseline coordinates so the bitmap bearing is not lost."""
    face = freetype.Face(str(path))
    samples = "ἈἉἊἋἌἍἎἏἀἁἂἃἄἅἆἇἠἡἢἣἤἥἦἧ"
    for size in (12, 15, 18, 24):
        face.set_pixel_sizes(0, size)
        # The Mono alpha apex can change hinting between quarter-pixel samples.
        phases = range(0, 64, 4) if "Mono" in path.name else range(0, 64, 16)
        for phase in phases:
            face.set_transform(freetype.Matrix(65536, 0, 0, 65536), freetype.Vector(phase, 0))
            masks = {}
            tested = samples if phase % 16 == 0 else "ἎἏ"
            for char in tested:
                face.load_char(char, freetype.FT_LOAD_RENDER)
                slot = face.glyph
                bitmap = slot.bitmap
                coverage = bytes(bitmap.buffer)
                masks[char] = {(slot.bitmap_left+column, slot.bitmap_top-row)
                               for row in range(bitmap.rows) for column in range(bitmap.width)
                               if coverage[row*bitmap.pitch+column] >= 128}
            for smooth, rough in zip(tested[::2], tested[1::2]):
                require(masks[smooth] != masks[rough],
                        f"{path.name}: identical {smooth}/{rough} at {size}px, phase {phase}/64")


def check(reference=False, package=False):
    outputs = []
    for family in ("Achromat", "Achromat Mono"):
        for style in ("Regular", "Bold", "Italic"):
            stem = family.replace(" ", "") + "-" + style
            desktop, web = (BUILD / (stem + ext) for ext in (".ttf", ".woff2"))
            outputs.extend((desktop, web))
            with TTFont(desktop) as font, TTFont(web) as browser:
                cmap = font.getBestCmap()
                require(len(cmap) == 748 and cmap == browser.getBestCmap(), stem + ": cmap")
                require(set(range(32, 127)) <= cmap.keys(), stem + ": missing printable ASCII")
                # Each rate symbol adds another hollow diamond beside the slash.
                for char, count in (("‰", 7), ("‱", 9)):
                    require(font["glyf"][cmap[ord(char)]].numberOfContours == count,
                            stem + ": lost rate counter " + char)
                require(all(ord(char) in cmap for char in "₹◌ẼẽǾǿʻἈἄ\u2028\u2029"), stem + ": missing forms")
                require(font["name"].getDebugName(5) == f"Version {VERSION}", stem + ": version")
                require(font["OS/2"].fsSelection & 0x100, stem + ": WWS")
                require(font["meta"].data["slng"] == "Latn, Grek", stem + ": scripts")
                require(font["hmtx"].metrics == browser["hmtx"].metrics, stem + ": metrics")
                require(font["name"].getDebugName(1) == family and
                        font["name"].getDebugName(2) == style, stem + ": style linking")
                require(font["OS/2"].sTypoLineGap == font["hhea"].lineGap == 0, stem + ": line gap")
                require(font["OS/2"].sxHeight == 490, stem + ": x-height")
                line = font["hhea"].ascent - font["hhea"].descent
                if family == "Achromat Mono":
                    if style == "Regular":
                        # A2 changes only the shaft length, not the vertical position.
                        hyphen = font["glyf"][cmap[0x2D]]
                        # The rounded end's off-curve control extends beyond the ink.
                        require((hyphen.xMin, hyphen.xMax, hyphen.yMin, hyphen.yMax) ==
                                (155, 404, 215, 295), stem + ": A2 hyphen geometry")
                    exceptions = {0x2009: 200, 0x200A: 100, 0x202F: 200, 0x3001: 1120,
                                  0x2028: 0, 0x2029: 0}
                    for code, glyph in cmap.items():
                        default = 0 if unicodedata.category(chr(code)) == "Mn" else 560
                        require(font["hmtx"][glyph][0] == exceptions.get(code, default),
                                f"{stem}: unexpected advance at U+{code:04X}")
            shaping = hb.Font(hb.Face(desktop.read_bytes()))
            check_symbols(desktop, shaping)
            check_breathings(desktop)
            lowest = min(ink_bounds(shaping, char+"\u0323")[0] for char in "gpyq")
            highest = max(ink_bounds(shaping, char+marks)[1] for char in "dHAn"
                          for marks in ("\u0302\u0301", "\u0308\u0300"))
            require(line+lowest-highest >= 30, stem + ": stacked accents too close")
            require(len({advance(shaping, f"{number:02d}") for number in range(100)}) == 1,
                    stem + ": unequal two-digit widths")
            require(advance(shaping, "n\u0301\u0307") == advance(shaping, "n"), stem + ": marks")
            for char in "įᵢⁱʲⱼ":
                buffer = hb.Buffer()
                buffer.add_str(char + "\u0301")
                buffer.guess_segment_properties()
                hb.shape(shaping, buffer)
                require(buffer.glyph_infos[0].codepoint != shaping.get_nominal_glyph(ord(char)),
                        stem + ": accent did not replace dot on " + char)
                require(advance(shaping, char + "\u0301") == advance(shaping, char),
                        stem + ": accent changed width")
            if family == "Achromat Mono":
                # Compare glyph positions, not just the sum of the advances.
                for text, offsets in (("Halfway", [0, 12, 0, 0, 0, 0, 0]),
                                      ("Hál", [0, 12, 0]), ("Ha\u0307l", [0, 12, 12, 0]),
                                      ("Tal", [0]*3), ("all", [0]*3), ("null", [0]*4)):
                    positions = []
                    for enabled in (False, True):
                        buffer = hb.Buffer()
                        buffer.add_str(text)
                        buffer.guess_segment_properties()
                        hb.shape(shaping, buffer, {"kern": enabled})
                        positions.append(buffer.glyph_positions)
                    require([after.x_offset-before.x_offset for before, after in zip(*positions)] == offsets
                            and all(before.x_advance == after.x_advance for before, after in zip(*positions)),
                            stem + ": contextual placement " + text)
                for text in ("Camel", "1Iil|", "fileName.length", "Δt", "Halfway La Ne"):
                    require(advance(shaping, text) == 560 * len(text), stem + ": " + text)
            else:
                if style == "Regular":
                    # Check upright, round and diagonal spacing without relying on kerning.
                    for char, width in {"n": 536, "o": 506, "y": 436, "0": 580, " ": 337}.items():
                        require(advance(shaping, char) == width, stem + ": reading width " + repr(char))
                # Check actual shaping, including the class/exception split and
                # the independent camel-case feature in both directions.
                for pair, offset in (("Ha", -8), ("La", -8), ("Ne", -8), ("nH", 25)):
                    width = advance(shaping, pair)
                    require(width < advance(shaping, pair, {"kern": False}), stem + ": kern " + pair)
                    require(advance(shaping, pair, {"ss01": True}) == width + offset,
                            stem + ": ss01 " + pair)
                require(advance(shaping, "Há") - advance(shaping, "á") ==
                        advance(shaping, "Ha") - advance(shaping, "a"), stem + ": accented Ha")
    for path in outputs:
        if reference:
            require(path.read_bytes() == (ROOT / path.name).read_bytes(), path.name + ": reference mismatch")
        print(sha256(path.read_bytes()).hexdigest(), path.name)
    if package:
        from tools.build import offline_readme

        archive = BUILD / f"Achromat-Family-{VERSION}-EA.zip"
        with ZipFile(archive) as bundle:
            readme = (ROOT / "README.md").read_bytes().decode("utf-8")
            # Check the public and offline paths independently of the packager.
            plates = ["Achromat", "Styles", "Specimen", "Reading", "Letterforms", "Spacing"]
            embedded = re.findall(r'!\[[^\]]+\]\(([^)]+)\)', readme)
            prefix = "https://cdn.jsdelivr.net/gh/SchemaFoxLabs/LABS-Font-Achromat@"
            require(len(embedded) == len(plates) and not re.search(r'<(?:picture|source|img)\b', readme, re.I),
                    "Expected six light README plates")
            for url, plate in zip(embedded, plates):
                filename = plate + ".png"
                require(re.fullmatch(re.escape(prefix) + r'[0-9a-f]{64}/' + re.escape(filename), url)
                        and f"({url})]({filename})" in readme, "Invalid image pin or link: " + filename)
            offline = bundle.read("README.md").decode("utf-8")
            require(re.findall(r'!\[[^\]]+\]\(([^)]+)\)', offline) == [name + ".png" for name in plates]
                    and prefix not in offline,
                    "Archived README must resolve all images offline")
            images = set(re.findall(r'(?<!!)\[[^\]]+\]\(([\w-]+\.png)\)', readme))
            require(images == {plate + suffix for plate in plates for suffix in (".png", "-dark.png")},
                    "README must link to both versions of each specimen")
            docs = [ROOT / name for name in ("OFL.txt", "README.md", "achromat.css", "Specimen.txt", *images)]
            expected = [path.name for path in outputs + docs]
            require(bundle.testzip() is None and sorted(bundle.namelist()) == sorted(expected), "Invalid EA archive")
            for path in outputs + docs:
                data = offline_readme(path.read_bytes()) if path.name == "README.md" else path.read_bytes()
                require(bundle.read(path.name) == data, path.name + ": archive mismatch")
        require(archive.with_suffix(".zip.sha256").read_text().split()[0] ==
                sha256(archive.read_bytes()).hexdigest(), "Bad archive checksum")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", action="store_true", help="compare with the checked-in release")
    parser.add_argument("--package", action="store_true", help="verify the EA ZIP")
    check(**vars(parser.parse_args()))
