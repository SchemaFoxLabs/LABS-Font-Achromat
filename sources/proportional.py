import math
import pathops
from fontTools.ufoLib import UFOReader
from fontTools.pens.transformPen import TransformPen
from tools import compiler, ufo
from . import letter_extensions, hint
from .optical_fit import fit_pairs, kern_rules, open_reading_bearings
from .symbol_finish import finish, compact_ttf

ITALIC_ANGLE = 9.0         # degrees
ITALIC_PIVOT = 245         # slant about this height (middle of the x-height)


SS01_BEFORE_CAPITAL = 25     # lowercase -> capital
SS01_AFTER_CAPITAL = -8      # capital -> lowercase


def slanted(glyphs):
    t = math.tan(math.radians(ITALIC_ANGLE))
    out = []
    for g in glyphs:
        ng = ufo.Glyph(g.name, g.uni, g.adv)
        p = pathops.Path()
        g.ink.draw(TransformPen(p.getPen(), (1, 0, t, 1, -t * ITALIC_PIVOT, 0)))
        ng.ink = p
        out.append(ng)
    return out


def regular_metrics(glyphs, pairs, figure_width=580):
    from fontTools.pens.transformPen import TransformPen
    import unicodedata

    # Centre each figure in the median advance without scaling the pen strokes.
    for glyph in glyphs:
        if glyph.uni in range(48, 58) or glyph.uni == 0x3001:
            width = 1000 if glyph.uni == 0x3001 else figure_width
            shifted = pathops.Path()
            offset = (width - glyph.adv) // 2 if glyph.uni != 0x3001 else 0
            glyph.ink.draw(TransformPen(shifted.getPen(), (1, 0, 0, 1, offset, 0)))
            glyph.ink, glyph.adv = shifted, width

    # Correct x-height gaps locally; the o/o pair already matches n/n.
    corrections = {"bo": 20, "do": 20, "od": 20, "ob": 10, "ol": 15,
                   "ok": 15, "of": 10, "om": -15, "go": -15, "op": -10,
                   "or": -10, "ou": -10, "on": -10, "no": 5,
                   # Clear the t crossbar and r shoulder without changing tracking.
                   "ts": 35, "ro": 50,
                   # Balance the open C and the short exit of e against uprights.
                   "am": -14, "me": 6, "el": 22}
    bases = {}
    for glyph in glyphs:
        if glyph.uni:
            base = unicodedata.normalize("NFD", chr(glyph.uni))[0]
            bases.setdefault(base, []).append(glyph.name)
    # Clear the overhang in T7 and Y7 at the source. Offset only following
    # letters, so a tabular digit never changes the width of its neighbour.
    by_name = {glyph.name: glyph for glyph in glyphs}
    for capital, extra in (("T", 76), ("Y", 30)):
        for first in bases[capital]:
            by_name[first].adv += extra
            for letter, names in bases.items():
                if letter.isascii() and letter.isalpha():
                    for second in names:
                        pairs[first, second] = pairs.get((first, second), 0) - extra
    for (left, right), delta in corrections.items():
        original = pairs.get((left, right), 0)
        for first in bases[left]:
            for second in bases[right]:
                pair = first, second
                pairs[pair] = pairs.get(pair, original) + delta
    # Leave a visible break beside the aperture, including accented forms.
    # Match by base glyph rather than applying tracking to the entire word.
    for neighbor, minimum in {"o": -5, "i": 8, "a": -8, "e": -12, "c": -14, "l": -18}.items():
        for first in bases["c"]:
            for second in bases[neighbor]:
                pair = first, second
                pairs[pair] = max(pairs.get(pair, 0), minimum)


def build_ttf(ttf, source, style, metadata):
    family = "Achromat"
    glyphs = ufo.load(source)
    pairs = ufo.flat_kerning(UFOReader(source))
    # The old narrow quotes used up to 70 units of negative kerning.
    # Keep positive clearances and let the new bevel use its full bearings.
    quotes = {glyph.name for glyph in glyphs if glyph.uni and
              chr(glyph.uni) in letter_extensions.DIRECTIONAL_QUOTES}
    pairs = {pair: value for pair, value in pairs.items()
             if value >= 0 or quotes.isdisjoint(pair)}
    regular_metrics(glyphs, pairs, 632 if style == "Bold" else 580)
    finish(glyphs)
    letter_extensions.extend(glyphs, mono=False, bold=style == "Bold")
    if style == "Italic":
        glyphs = slanted(glyphs)
    compiler.write_ttf(ttf, glyphs, family, metadata)
    from fontTools.ttLib import TTFont
    if style == "Regular":
        font = TTFont(ttf)
        hint.finish_reading_i(font)
        font.save(ttf)
    variants = fit_pairs(ttf, glyphs, pairs)
    if pairs:
        from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
        font = TTFont(ttf)
        if style == "Regular":
            open_reading_bearings(font)
        fea = "feature kern {\n" + "\n".join(kern_rules(pairs, variants)) + "\n} kern;\n"
        # ss01 "camel case": a little room before a capital that follows a lowercase letter, and the capital
        # drawn in towards its own word. Only mixed-case seams change; all caps and line starts don't.
        lower = [g.name for g in glyphs if g.uni and chr(g.uni).islower()]
        upper = [g.name for g in glyphs if g.uni and chr(g.uni).isupper()]
        fea += (f"@ss01_lower = [{' '.join(lower)}];\n@ss01_upper = [{' '.join(upper)}];\n"
                f"feature ss01 {{\n    featureNames {{ name \"Camel case\"; }};\n"
                f"    pos @ss01_lower @ss01_upper {SS01_BEFORE_CAPITAL};\n"
                f"    pos @ss01_upper @ss01_lower {SS01_AFTER_CAPITAL};\n}} ss01;\n")
        fea = letter_extensions.positioning(font, italic=style=="Italic") + fea
        addOpenTypeFeaturesFromString(font, fea)
        font.save(ttf)
    compact_ttf(ttf, bold=style == "Bold", italic=style == "Italic")
