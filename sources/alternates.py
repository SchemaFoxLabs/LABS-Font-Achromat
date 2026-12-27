"""Derived TrueType forms that need the finished contours of each face."""
from math import radians, tan

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from tools.contours import clean


def contours(glyph):
    start = 0
    for end in glyph.endPtsOfContours:
        yield list(zip(glyph.coordinates[start:end+1], glyph.flags[start:end+1]))
        start = end+1


def put(font, name, width, parts):
    table = font["glyf"]
    glyph = Glyph()
    glyph.program = Program()
    glyph.program.fromBytecode(b"")
    glyph.coordinates = GlyphCoordinates()
    glyph.flags = bytearray()
    glyph.endPtsOfContours = []
    for part in parts:
        for point, flag in part:
            glyph.coordinates.append(point)
            glyph.flags.append(flag)
        glyph.endPtsOfContours.append(len(glyph.coordinates)-1)
    glyph.numberOfContours = len(parts)
    glyph.recalcBounds(table)
    table[name] = glyph
    font["hmtx"][name] = width, glyph.xMin


def soft_dotted(font, bases, cmap):
    # The hand-edited ogonek master is the dotless form. Use it as the alternate,
    # and restore the same dot as the current i on the default encoded form.
    table = font["glyf"]
    dot = max(contours(table["i"]), key=lambda part: min(point[1] for point, _ in part))
    alternates = {"i": "dotlessi", "j": "uni0237"}
    for char in "įⁱʲᵢⱼ":
        name = cmap[ord(char)]
        width = font["hmtx"][name][0]
        parts = list(contours(table[name]))
        alternate = name + ".dotless"
        if char == "į":
            put(font, name, width, parts+[dot])
        else:
            parts.remove(max(parts, key=lambda part: min(point[1] for point, _ in part)))
        put(font, alternate, width, parts)
        center, origin, low, high, edge = bases[name]
        bases[alternate] = center, origin, low, table[alternate].yMax, edge
        bases[name] = center, origin, low, table[name].yMax, edge
        alternates[name] = alternate
    rules = ["feature ccmp {"]
    for original, alternate in alternates.items():
        rules.append(f"sub {original}' @above by {alternate};")
        rules.append(f"sub {original}' @lowerMarks @above by {alternate};")
    return ["@lowerMarks = [@dot @below @cedilla @ogonek];", *rules, "} ccmp;"]


def stack_marks(font, bases, marks, slope):
    """Use shorter accents above tall letters and other marks, not in ordinary text."""
    tall = [name for name, (_, _, _, top, _) in bases.items() if top >= 680]
    rules = ["@tall = [" + " ".join(tall) + "];"]
    mappings = []
    for name, (group, center, origin, low, high) in list(marks.items()):
        if group != "above" or high-low <= 115:
            continue
        alternate = name + ".compact"
        scale = 115 / (high-low)
        parts = []
        for part in contours(font["glyf"][name]):
            adjusted = []
            for (x, y), flag in part:
                level = round(low + (y-low)*scale)
                adjusted.append(((round(x+slope*(level-y)), level), flag))
            parts.append(adjusted)
        put(font, alternate, 0, parts)
        anchor = center+slope*(low-origin)
        marks[alternate] = group, anchor, low, low, low+115
        rules.append(f"markClass {alternate} <anchor {round(anchor)} {low}> @above;")
        mappings.append(f"sub {name} by {alternate};")
    rules.extend(["lookup ShortAccent {", *mappings, "} ShortAccent;",
                  "feature ccmp {", "sub @tall @above' lookup ShortAccent;",
                  "sub @above @above' lookup ShortAccent;", "} ccmp;"])
    return rules


def finish_outlines(font, mono, bold, angle):
    table = font["glyf"]
    # Only settle the final integer outline, after all slant/weight transforms.
    for glyph_name in font.getGlyphOrder():
        glyph = table[glyph_name]
        if glyph.numberOfContours > 0:
            parts = list(contours(glyph))
            for part in parts:
                clean(part)
            put(font, glyph_name, font["hmtx"][glyph_name][0], parts)
    # Czech and Slovak use a short raised stroke beside these four letters.
    cmap = font.getBestCmap()
    slope = tan(radians(angle))
    width = 66 if bold else 54
    name = "caron.side"
    points = [(0, 0), (16, 155), (width+20, 155), (width-20, 0)]
    put(font, name, 0, [[((round(x+slope*y), y), 1) for x, y in points]])
    for char, base in zip("Ľľďť", "Lldt"):
        target, original = cmap[ord(char)], cmap[ord(base)]
        advance = font["hmtx"][target][0]
        level = 545 if base == "L" else 532 if base == "t" else 597
        edge = max(x-slope*(y-level) for x, y in table[original].coordinates if y >= level-12)
        start = round(edge+38)
        shift = min(0, advance-14-table[name].xMax-start)
        component = original
        if table[original].xMin+shift < 12:
            scale = (advance-26-table[name].xMax-38)/(edge-table[original].xMin)
            shift = round(12-table[original].xMin*scale)
            start = round(edge*scale+38)
            # Avoid fractional component matrices in legacy rasterizers.
            component = original + ".narrow"
            put(font, component, advance, [
                [((round(x*scale), y), flag) for (x, y), flag in part]
                for part in contours(table[original])])
        pen = TTGlyphPen(table)
        pen.addComponent(component, (1, 0, 0, 1, shift, 0))
        pen.addComponent(name, (1, 0, 0, 1, start+shift, level))
        glyph = pen.glyph()
        glyph.recalcBounds(table)
        table[target] = glyph
        font["hmtx"][target] = advance, glyph.xMin
