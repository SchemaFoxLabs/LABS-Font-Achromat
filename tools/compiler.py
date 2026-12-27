import math
from pathops import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

def rect(x0, y0, x1, y1):
    p = Path()
    pen = p.getPen()
    pen.moveTo((x0, y0)); pen.lineTo((x1, y0)); pen.lineTo((x1, y1)); pen.lineTo((x0, y1)); pen.closePath()
    return p


def ccw_sign():
    pen = AreaPen()
    rect(0, 0, 10, 10).draw(pen)
    return math.copysign(1, pen.value)


def oriented(path, sign):
    """A drawing function for the path with outer contours counter-clockwise (PostScript / UFO convention)."""
    pen = AreaPen()
    path.draw(pen)
    if pen.value == 0 or math.copysign(1, pen.value) == sign:
        return lambda p: path.draw(p)
    return lambda p: path.draw(ReverseContourPen(p))


def write_ttf(path, glyphs, family, metadata):
    sign = ccw_sign()
    draws = {glyph.name: oriented(glyph.ink, sign) for glyph in glyphs}
    units, ascent, descent, x_height, cap = metadata["metrics"]
    order = [g.name for g in glyphs]
    fb = FontBuilder(units, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({g.uni: g.name for g in glyphs if g.uni is not None})
    glyf, metrics = {}, {}
    for g in glyphs:
        tt = TTGlyphPen(None)
        draws[g.name](Cu2QuPen(tt, max_err=1.0, reverse_direction=True))
        glyf[g.name] = tt.glyph()
        b = BoundsPen(None)
        g.ink.draw(b)
        metrics[g.name] = (g.adv, int(round(b.bounds[0])) if b.bounds else 0)
    fb.setupGlyf(glyf)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ascent + 40, descent=descent - 30)
    ps = family.replace(" ", "") + "-Regular"
    # IDs 3, 4 and 6 are required: Windows refuses a font without a full name and a PostScript name
    fb.setupNameTable({"familyName": family, "styleName": "Regular", "copyright": metadata["copyright"],
                       "uniqueFontIdentifier": f"{metadata['version']};{metadata['vendor']};{ps}", "fullName": f"{family} Regular", "psName": ps,
                       "manufacturer": metadata["manufacturer"],
                       "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
                       "licenseInfoURL": "https://openfontlicense.org", "version": f"Version {metadata['version']}"})
    fb.setupOS2(version=4, sTypoAscender=ascent, sTypoDescender=descent, sTypoLineGap=200, usWinAscent=ascent + 40, usWinDescent=-(descent - 30),
                sxHeight=x_height, sCapHeight=cap, achVendID=metadata["vendor"], fsType=0, fsSelection=0x40 | 0x80, usWeightClass=400)
    fb.setupPost()
    fb.save(path)
