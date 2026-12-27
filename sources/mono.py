import math
import unicodedata
import pathops
from tools import compiler, ufo
from . import letter_extensions

CELL = 560
ITALIC_ANGLE = 6.5


def weighted_ink(ink, char):
    from .symbol_finish import transform, union

    # Grow inside the fixed cell. Tight counters and small numbers need less ink.
    base = unicodedata.normalize("NFD", char)[0]
    horizontal, vertical = 11, 8
    if base in "mwMW":
        horizontal, vertical = 8, 7
    elif base in "il|":
        horizontal = 12
    elif base in "0Øø" or unicodedata.category(char) in ("Mn", "No") or ink.bounds[3]-ink.bounds[1] < 320:
        horizontal, vertical = 6, 5
    # An elliptical stroke around the outline expands outside edges and closes counters.
    for growth in (horizontal, horizontal * .65, horizontal * .35):
        ratio = horizontal / vertical
        edge = transform(ink, scale_y=ratio)
        edge.stroke(2*growth, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        edge.convertConicsToQuads(.5)
        result = union(ink, transform(edge, scale_y=1/ratio))
        if len(list(result.contours)) == len(list(ink.contours)):
            break
    else:
        return ink
    # Restore the vertical extent of full-size bodies, not thin bars or dots.
    low, high = ink.bounds[1::2]
    if high-low >= 400:
        bottom, top = result.bounds[1::2]
        scale = (high-low)/(top-bottom)
        result = transform(result, scale_y=scale, dy=low-bottom*scale)
    return result


def style_mono(path, style, cell=CELL):
    """Derive styles from the finished upright outlines, before hinting."""
    from fontTools.ttLib import TTFont
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.areaPen import AreaPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.pens.cu2quPen import Cu2QuPen
    from .symbol_finish import transform

    font = TTFont(path)
    slope = math.tan(math.radians(ITALIC_ANGLE)) if "Italic" in style else 0
    glyphs = font.getGlyphSet()
    encoded = {name: code for code, name in font.getBestCmap().items()}
    for name, code in encoded.items():
        advance, bearing = font["hmtx"][name]
        target = cell * (advance // CELL) if advance in (CELL, 2*CELL) else advance
        ink = pathops.Path()
        glyphs[name].draw(ink.getPen())
        if not len(ink):
            font["hmtx"][name] = target, bearing
            continue
        if "Bold" in style:
            ink = weighted_ink(ink, chr(code))
        if slope:
            tilted = pathops.Path()
            # In a fixed cell, keep high quotes centred when the pen leans.
            pivot = 580 if chr(code) in letter_extensions.DIRECTIONAL_QUOTES else 245
            ink.draw(TransformPen(tilted.getPen(), (1, 0, slope, 1, -pivot*slope, 0)))
            ink = tilted
        # Reposition before compressing. Marks have no cell and attach via GPOS.
        if advance >= CELL:
            left, _, right, _ = ink.bounds
            # Keep a minimum gap even between wide neighbours such as DQ and ww.
            margin = 25 if cell < CELL else 12
            scale = min(1, (target-2*margin)/(right-left))
            offset = max(margin-left*scale, min((target-advance)/2, target-margin-right*scale))
            ink = transform(ink, scale_x=scale, dx=offset)
        pen = TTGlyphPen(None)
        # PathOps union returns positive outer area; glyf uses clockwise outers.
        area = AreaPen()
        ink.draw(area)
        ink.draw(Cu2QuPen(pen, max_err=1, reverse_direction=area.value > 0))
        glyph = pen.glyph()
        glyph.recalcBounds(font["glyf"])
        font["glyf"][name] = glyph
        font["hmtx"][name] = target, glyph.xMin
    font.save(path)


def balance_al(font):
    # A narrow l leaves an open entry. Only compensate after close-sided
    # capitals; La and Ta already have open space on the other side of a.
    def forms(letters):
        return " ".join(name for code, name in font.getBestCmap().items()
                        if unicodedata.normalize("NFD", chr(code))[0] in letters)

    # Move ink, never the cursor. Apply before mark attachment so stacked
    # accents follow the base and the next character stays on its grid line.
    return f"""
    feature kern {{
        lookupflag IgnoreMarks;
        pos [{forms('BDGHMNOQU')}] [{forms('a')}]' <12 0 0 0> [{forms('l')}];
    }} kern;
    """


def build_ttf(ttf, source, style, metadata):
    cell = CELL
    from .symbol_finish import finish
    from fontTools.ttLib import TTFont
    glyphs = ufo.load(source)
    finish(glyphs, mono=True)
    letter_extensions.extend(glyphs, mono=True)
    compiler.write_ttf(ttf, glyphs, "Achromat Mono", metadata)
    from .symbol_finish import compact_ttf
    compact_ttf(ttf, mono=True)
    if style != "Regular":
        style_mono(ttf, style, cell)
        compact_ttf(ttf, topology_only=True)
    f = TTFont(ttf)
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    angle = ITALIC_ANGLE if "Italic" in style else 0
    addOpenTypeFeaturesFromString(f, letter_extensions.positioning(
        f, angle=angle, before_marks=balance_al(f)))
    f["post"].isFixedPitch = 1
    # Latin Text defines proportion 9 as monospaced.
    f["OS/2"].panose.bFamilyType = 2
    f["OS/2"].panose.bProportion = 9
    f.save(ttf)
    return ttf
