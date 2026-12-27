"""Achromat design inputs and family-specific metadata."""
from pathlib import Path
import math

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont, newTable
from fontTools.otlLib.builder import buildStatTable

from . import alternates, hint, mono, proportional

ROOT = Path(__file__).resolve().parent
VERSION = "0.120"
EPOCH = 1798329600  # 2026-12-27 UTC, the EA source date
METADATA = {
    "metrics": (1000, 760, -220, 520, 700),
    "vendor": "LABS",
    "manufacturer": "Schema'Fox Labs",
    "copyright": (ROOT.parent / "OFL.txt").read_text(encoding="utf-8").splitlines()[0],
    "version": VERSION,
}
FACES = [(family, style) for family in ("Achromat", "Achromat Mono")
         for style in ("Regular", "Bold", "Italic")]


def compile_face(path, family, style):
    model = mono if family == "Achromat Mono" else proportional
    master = "Mono" if model is mono else style
    model.build_ttf(str(path), str(ROOT / (master + ".ufo")), style, METADATA)
    font = TTFont(path)
    alternates.finish_outlines(font, model is mono, style == "Bold", model.ITALIC_ANGLE if style == "Italic" else 0)
    font.save(path)
    hint.hint(str(path), align=True, bold=style == "Bold")
    finalize(path, family, style, model.ITALIC_ANGLE)
    font = TTFont(path)
    font["meta"] = newTable("meta")
    font["meta"].data = {"dlng": "Latn, Grek", "slng": "Latn, Grek"}
    # The Compact outlines replaced the generator's 520-unit x-height.
    pen = BoundsPen(None)
    font.getGlyphSet()["x"].draw(pen)
    font["OS/2"].sxHeight = round(pen.bounds[3])
    # Reserve space on every face for a stacked top accent and a low descender mark.
    metrics = font["OS/2"]
    metrics.sTypoLineGap = font["hhea"].lineGap = 0
    metrics.sTypoAscender = font["hhea"].ascent = 1130
    metrics.sTypoDescender = font["hhea"].descent = -370
    metrics.usWinAscent = 1190
    metrics.usWinDescent = 460
    font["head"].fontRevision = float(VERSION)
    # Static style links agree with OS/2 and CSS; no synthetic bold or italic.
    weight = dict(value=700, name="Bold") if style=="Bold" else dict(value=400, name="Regular", flags=2, linkedValue=700)
    slant = dict(value=1, name="Italic") if style=="Italic" else dict(value=0, name="Roman", flags=2, linkedValue=1)
    buildStatTable(font, [dict(tag="wght",name="Weight",values=[weight]),
                          dict(tag="ital",name="Italic",values=[slant])], macNames=False)
    # Drop legacy Mac duplicates only when the Unicode record is identical.
    names = font["name"]
    unicode_names = {(record.nameID, record.toUnicode()) for record in names.names
                     if record.isUnicode()}
    names.names = [record for record in names.names if record.platformID != 1
                   or (record.nameID, record.toUnicode()) not in unicode_names]
    return font


def finalize(path, family, style, angle):
    """Style-linking names and flags, italic angle, underline and strikeout from the font's own hyphen."""
    f = TTFont(path)
    bold, italic = "Bold" in style, "Italic" in style
    ps = f"{family.replace(' ', '')}-{style.replace(' ', '')}"
    n = f["name"]
    for pid, eid, lid in ((3, 1, 0x409), (1, 0, 0)):
        for nid, text in ((0, METADATA["copyright"]), (1, family), (2, style), (3, f"{VERSION};LABS;{ps}"),
                          (4, f"{family} {style}"), (6, ps), (9, "AliceTuna")):
            n.setName(text, nid, pid, eid, lid)
    n.removeNames(nameID=16)
    n.removeNames(nameID=17)
    os2 = f["OS/2"]
    os2.usWeightClass = 700 if bold else 400
    sel = os2.fsSelection & ~(0x01 | 0x20 | 0x40)
    sel |= (0x01 if italic else 0) | (0x20 if bold else 0) | (0x40 if not bold and not italic else 0)
    os2.fsSelection = sel | 0x180  # USE_TYPO_METRICS and WWS-compatible names
    f["head"].macStyle = (1 if bold else 0) | (2 if italic else 0)
    f["post"].italicAngle = -angle if italic else 0.0
    if italic:
        f["hhea"].caretSlopeRise = 1000
        f["hhea"].caretSlopeRun = round(1000 * math.tan(math.radians(angle)))
    else:
        f["hhea"].caretSlopeRise, f["hhea"].caretSlopeRun = 1, 0
    # strikeout over the hyphen, underline below the baseline in the hyphen's weight
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    bp = BoundsPen(gs)
    gs[cmap[ord("-")]].draw(bp)
    _, lo, _, hi = bp.bounds
    thick = round(hi - lo)
    os2.yStrikeoutPosition = round(hi)
    os2.yStrikeoutSize = thick
    f["post"].underlinePosition = -85
    f["post"].underlineThickness = 52
    f["head"].flags |= 1 << 3                                      # integer PPEM (hinted fonts)
    f["head"].fontRevision = float(VERSION)
    os2.recalcCodePageRanges(f)
    f.save(path)
