"""Release-only additions drawn from the finished Achromat outlines."""
import math
import unicodedata as unicode

import pathops
from fontTools import agl
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.statisticsPen import StatisticsPen

from tools import geometry as topology
from tools.ufo import Glyph
from tools.geometry import ellipse_path
from .symbol_finish import diamond, polygon, stroke, transform, union


def fit(path, left, bottom, width, height):
    xmin, ymin, xmax, ymax = path.bounds
    scale_x, scale_y = width/(xmax-xmin), height/(ymax-ymin)
    return transform(path, scale_x, scale_y, left-xmin*scale_x, bottom-ymin*scale_y)


def cut(outer, inner):
    return pathops.op(outer, inner, pathops.PathOp.DIFFERENCE)


def finish_diagonal(item, mono):
    # Parallel right legs and a short landing retain the cut without a one-pixel spur.
    letter = unicode.normalize("NFD", chr(item.uni))[0]
    slopes = {"x": .675, "X": 3/5 if mono else 16/25, "k": 3/4, "R": 11/12}
    if letter not in slopes:
        return
    contours = topology.contours_of(item.ink)
    for contour in contours:
        for index, segment in enumerate(contour):
            before, after = contour[index-1], contour[(index+1) % len(contour)]
            if any(part[0] != "L" for part in (before, segment, after)):
                continue
            inner, outer = segment[1:]
            if not (65 < outer[0]-inner[0] < 110 and 0 <= outer[1] < inner[1] <= 40
                    and before[1][1] > 150 and after[2][1] > 215):
                continue
            slope = slopes[letter]
            if letter == "x":
                # One unit at the inner junction balances the two diagonal bands.
                joint = before[1][0]-1, before[1][1]
                contour[index-2] = (*contour[index-2][:-1], joint)
                before = ("L", joint, inner)
            tip = round(after[2][0]+slope*(after[2][1]-outer[1])), outer[1]
            heel = round(before[1][0]+slope*(before[1][1]-inner[1])), inner[1]
            landing = tip[0]-18, tip[1]
            contour[index-1] = ("L", before[1], heel)
            contour[(index+1) % len(contour)] = ("L", tip, after[2])
            contour[index:index+1] = [("L", heel, landing), ("L", landing, tip)]
            item.ink = topology.to_path(contours)
            return


DIRECTIONAL_QUOTES = "‘’“”"


def reading_marks(source, bold):
    # Keep the tips in different pixel columns at text sizes. Build both
    # directions from one bevel, separate from ASCII and modifier letters.
    head, tip = (68, 54) if bold else (57.5, 44)
    mark = polygon((-68-head, 678), (-49-head, 700), (-68+head, 689),
                   (68+tip, 449), (68-tip, 465))
    for char in DIRECTIONAL_QUOTES:
        item = source[char]
        direction = 1 if char in "‘“" else -1
        offsets = (-90, 90) if char in "“”" else (0,)
        item.ink = union(*(transform(mark, scale_x=direction, dx=item.adv/2+offset)
                           for offset in offsets))

    # Increase ink at reading sizes without moving the baseline or the advance.
    # Each dot keeps its own centre, including the three dots of the ellipsis.
    for char in ".,:;…!?¡¿·'\";·":
        item = source[char]
        result = pathops.Path()
        for part in item.ink.contours:
            left, low, right, high = part.bounds
            width, height = right-left, high-low
            center = (left+right)/2
            if height <= 130:
                size = (127 if bold else 111) + (8 if char in "?¿" else 0)
                if char in "··":
                    size = 178 if bold else 166
                bottom = (low+high-size)/2 if char in "··" else high-size if low>300 else low
                part = fit(part, center-size/2, bottom, size, size)
            elif char in ",;;'\"":
                span = width*(1.15 if bold else 1.24)
                if char == "'":
                    span = 99 if bold else 90
                rise = 22 if low<0 else 12
                part = fit(part, center-span/2, low if low<0 else low-rise, span, height+rise)
            part.draw(result.getPen())
        item.ink = result

    # A low quote is a lowered closing mark, not a copy of the comma.
    for char in "‚„":
        item = source[char]
        offsets = (0,) if char == "‚" else (-84, 84)
        item.ink = union(*(transform(mark, scale_x=-0.78, dx=item.adv/2+offset, dy=-480)
                           for offset in offsets))
    # Only the standalone accents change. Combining marks retain their anchors.
    for char, direction in (("`", 1), ("´", -1)):
        item = source[char]
        item.ink = transform(mark, scale_x=direction, dx=item.adv/2, dy=92)
    # Give modifier letters a curved return, distinct from straight quotes.
    hook = stroke(86 if bold else 74, (-62, 474), ((70, 512), (76, 618), (-10, 665)))
    for char, direction in (("ʻ", -1), ("ʼ", 1)):
        item = source[char]
        item.ink = transform(hook, scale_x=direction, scale_y=direction,
                             dx=item.adv/2, dy=1139 if direction < 0 else 0)


def extend(glyphs, mono, bold=False):
    # Case accent components have already been resolved by the UFO reader.
    glyphs[:] = [g for g in glyphs if g.uni is not None or not g.name.endswith(".case")]
    source = {chr(item.uni): item for item in glyphs if item.uni}
    for item in source.values():
        finish_diagonal(item, mono)
    if mono:
        # Remove the two-unit inward taper before deriving ţ and ŧ. Keep the
        # first Bézier handle vertical so the stem flows into its foot.
        contours = topology.contours_of(source["t"].ink)
        def straighten(point):
            horizontal, vertical = point
            if 100 <= vertical <= 417:
                if abs(horizontal-279) <= 2:
                    return (277, vertical)
                if abs(horizontal-209) <= 1:
                    return (209, vertical)
            return point
        source["t"].ink = topology.to_path([
            [(kind, *map(straighten, points)) for kind, *points in contour]
            for contour in contours
        ])

    # Derived forms and their anchors must see the same adjusted bases.
    from .optical_fit import tune_outlines
    tune_outlines(source, mono, bold)

    def add(char, path, width):
        if char in source:
            return
        code = ord(char)
        item = Glyph(agl.UV2AGL.get(code, f"uni{code:04X}"), code, width)
        item.ink = path
        glyphs.append(item)
        source[char] = item

    def symbol(char, path, width=600):
        if bold and width == 458:
            width = 501
        width = 560 if mono else width
        left, bottom, right, top = path.bounds
        span = min(right-left, width-70)
        add(char, fit(path, (width-span)/2, bottom, span, top-bottom), width)

    # Keep nonspacing marks centred on the origin even for non-shaping clients.
    for char, item in source.items():
        if unicode.combining(char):
            left, bottom, right, top = item.ink.bounds
            if char == "\u0303" and bold:
                # A continuous nib avoids the self-intersection in the expanded tilde.
                wave = stroke(58, (0, 0), ((72, 140), (170, -95), (248, 50)))
                item.ink = fit(wave, left, bottom, right-left, top-bottom)
            # Shorten the double acute's rise so an additional macron clears the previous descender.
            if char == "\u030b":
                item.ink = fit(item.ink, left, bottom, right-left, 116)
            item.ink = transform(item.ink, dx=-round((left+right)/2))
            item.adv = 0
    add("\u0323", transform(source["\u0307"].ink, dy=-780), 0)
    for char, width in (("\u2009", 200), ("\u200a", 100), ("\u202f", 200)):
        add(char, pathops.Path(), width)
    # Discretionary hyphens are selected by the layout engine.
    for char in "\u2028\u2029":
        add(char, pathops.Path(), 0)
    add("ʻ", source["‘"].ink, source["‘"].adv)
    add("ʼ", source["’"].ink, source["’"].adv)
    # Fewer, larger dots keep the mark placeholder visible on a coarse grid.
    radius = 53 if bold else 48
    dots = [ellipse_path(280 + 205*math.cos(step*math.pi/4),
                         245 + 205*math.sin(step*math.pi/4), radius, radius)
            for step in range(8)]
    add("◌", union(*dots), 560)
    weight = 86 if bold else 66
    rupee = union(stroke(weight, (0, 660), (395, 660)),
                  stroke(weight, (0, 514), (395, 514)),
                  stroke(weight, (90, 660), ((340, 660), (340, 348), (90, 348)),
                         (26, 348), (337, 32)))
    symbol("₹", rupee, 632 if bold else 580)

    # Reuse the same contour and spacing for composed and decomposed accents.
    # Ezh has a Z-like upper diagonal and the lower bowl of a reversed three.
    for char, bottom, height in (("Ʒ", -12, 712), ("ʒ", -220, 710)):
        form = stroke(weight, (32, 664), (406, 664), (147, 398),
                      ((530, 474), (478, -94), (110, 53)), (40, 92))
        add(char, fit(form, 58, bottom, 432, height), 560 if mono else 548)
    for char, original, level in (("Ǥ", "G", 194), ("ǥ", "g", -91)):
        body = source[original]
        right = body.ink.bounds[2]
        add(char, union(body.ink, stroke(weight*.82, (right-136, level),
                                        (min(body.adv-35, right+32), level))), body.adv)
    if bold:
        # The original heavy double acute fused into a single mark.
        body = source["U"].ink
        center = sum(body.bounds[::2])/2
        marks = [stroke(62, (center+offset-26, 786), (center+offset+26, 875))
                 for offset in (-63, 63)]
        source["Ű"].ink = union(body, *marks)
        # Reopen the join that closed the two counters in the heavy sharp s.
        source["ß"].ink = cut(source["ß"].ink, polygon((162,320),(260,320),(260,450),(162,450)))
    for char in "ĴĵŖŗŢţŨũẼẽǾǿǦǧȞȟǨǩǮǯǓǔǍǎ":
        letter, accent = unicode.normalize("NFD", char)
        item = source["ȷ" if letter == "j" else letter]
        mark = source[accent].ink
        left, bottom, right, top = item.ink.bounds
        center = (left+right)/2
        if letter in "Jj":
            center = right-36
        if letter in "RrTt":
            center = item.adv/2 if letter in "Tt" else left+40
        if letter in "Øø":
            # The slash rises above the bowl on the right. Seat the acute over
            # the bowl itself, slightly left of centre, without flattening it.
            center -= 36
            mark = fit(mark, -78, 0, 156, 168)
            offset = (712 if letter == "Ø" else 503) + 66
        elif accent == "\u0327":
            offset = 0
        elif accent == "\u0326":
            offset = bottom-58-mark.bounds[3]
        else:
            offset = top+58-mark.bounds[1]
            if top > 665 and top+58+mark.bounds[3]-mark.bounds[1] > 968:
                mark = fit(mark, mark.bounds[0], mark.bounds[1], mark.bounds[2]-mark.bounds[0],
                           max(138, 968-top-60))
                offset = top+60-mark.bounds[1]
        add(char, union(item.ink, transform(mark, dx=center, dy=offset)), item.adv)

    def pair(char, first, last, gap):
        left, right = source[first], source[last]
        offset = left.ink.bounds[2]+gap-right.ink.bounds[0]
        symbol(char, union(left.ink, transform(right.ink, dx=offset)), round(offset+right.adv))

    pair("Ĳ", "I", "J", 65)
    pair("ĳ", "i", "j", 62)
    pair("ŉ", "’", "n", 52)
    for char, letter in (("Ŀ", "L"), ("ŀ", "l")):
        item = source[letter]
        dot_x = item.ink.bounds[0] + 232
        if mono and letter == "l":
            # Anchor to the upright crossing the dot height, not the extended entry stroke.
            stem_right = max(start[0] for contour in topology.contours_of(item.ink)
                             for kind, start, *points in contour
                             if kind == "L" and min(start[1], points[-1][1]) < 298 < max(start[1], points[-1][1]))
            dot_x = stem_right + 112
        symbol(char, union(item.ink, diamond(dot_x, 298, 43, 44)), max(406, item.adv))
    for char, letter in (("Ŧ", "T"), ("ŧ", "t")):
        item = source[letter]
        center = item.adv/2
        level = 345 if letter == "T" else 227
        add(char, union(item.ink, stroke(53, (center-125, level), (center+125, level))), item.adv)
    # Eng carries the right stem down into the same rounded return as j.
    for char, letter in (("Ŋ", "N"), ("ŋ", "n")):
        item = source[letter]
        stem = item.ink.bounds[2]-32
        hook = stroke(64, (stem, 60), (stem, -67),
                      ((stem, -190), (stem-112, -222), (stem-183, -158)))
        add(char, union(item.ink, hook), item.adv)
    symbol("ĸ", union(stroke(66, (0, 32), (0, 458)), stroke(63, (315, 463), (5, 192)),
                      stroke(64, (131, 299), (325, 29))), 480)
    symbol("ſ", stroke(66, (0, 24), (0, 577), ((0, 715), (89, 758), (199, 700))), 321)
    science(symbol)
    from .greek_scripts import add_forms
    add_forms(glyphs, mono, bold)
    # Derive ŉ and Greek punctuation before the reading pass so widths stay stable.
    reading_marks({chr(item.uni): item for item in glyphs if item.uni}, bold)
    # A stroked corner may intersect its own inside edge. Resolve before rounding.
    for item in glyphs:
        if item.uni and chr(item.uni) in "∫∑√∧∨✓¬ǤǥƷʒǮǯ":
            item.ink = pathops.op(item.ink, pathops.Path(), pathops.PathOp.UNION)


def science(symbol):
    # Mathematical signs share the existing 255-unit axis and round pen terminals.
    def line(*points):
        return stroke(56, *points)

    loop = line((0, 255), ((-117, 496), (-306, 456), (-306, 255)),
                ((-306, 54), (-117, 14), (0, 255)))
    symbol("∞", union(loop, transform(loop, -1)), 782)
    symbol("∝", union(loop, line((0, 255), ((62, 377), (117, 431), (198, 415))),
                      line((0, 255), ((62, 133), (117, 79), (198, 95)))), 458)
    symbol("√", line((0, 261), (85, 284), (201, 0), (410, 707), (535, 707)), 690)
    symbol("∑", line((441, 597), (441, 674), (4, 674), (262, 318), (4, -96), (456, -96), (456, -20)), 634)
    symbol("∏", union(line((0, 672), (520, 672)), line((69, 667), (69, -90)),
                      line((451, 667), (451, -90))), 685)
    symbol("∫", line((0, -121), ((196, -218), (96, 346), (191, 631)), ((215, 703), (258, 748), (345, 700))), 497)
    symbol("∂", union(line((60, 647), ((389, 803), (470, 171), (262, 39))),
                      line((355, 336), ((204, 527), (-15, 385), (12, 166)),
                           ((26, 26), (144, -24), (262, 39)))), 514)
    for char, inverted in (("∆", False), ("∇", True), ("△", False), ("▲", False)):
        triangle = polygon((0, 0), (313, 676), (626, 0))
        if char != "▲":
            triangle = cut(triangle, polygon((94, 59), (313, 533), (532, 59)))
        symbol(char, transform(triangle, 1, -1, 0, 676) if inverted else triangle, 750)
    symbol("∀", union(line((0, 673), (235, 24), (470, 673)), line((113, 334), (357, 334))), 620)
    symbol("∃", union(line((0, 671), (373, 671), (373, 28), (0, 28)), line((0, 350), (373, 350))), 540)
    subset = line((394, 447), (190, 447), ((-57, 447), (-57, 63), (190, 63)), (394, 63))
    member = union(subset, line((13, 255), (347, 255)))
    for char, shape in (("∈", member), ("∉", union(member, line((71, -45), (330, 563)))),
                        ("⊂", subset), ("⊆", union(transform(subset, dy=58), line((16, -18), (396, -18))))):
        symbol(char, shape, 458)
    bowl = line((0, 480), (0, 218), ((0, -57), (388, -57), (388, 218)), (388, 480))
    wedge = line((0, 43), (190, 467), (380, 43))
    for char, path in (("∪", bowl), ("∧", wedge), ("∩", transform(bowl, 1, -1, 0, 510)),
                       ("∨", transform(wedge, 1, -1, 0, 510))):
        symbol(char, path)
    for char, shape in (("●", ellipse_path(0, 255, 219, 219)),
                        ("■", polygon((-217, 38), (217, 38), (217, 472), (-217, 472)))):
        symbol(char, shape)
        symbol("○" if char == "●" else "□", cut(shape, transform(shape, .74, .74, dy=66)))
    symbol("✓", line((0, 207), (145, 26), (451, 552)))
    symbol("✕", union(line((0, 52), (410, 458)), line((0, 458), (410, 52))))

    def arrow(start, end, both=False, double=False):
        length = math.dist(start, end)
        along = (end[0]-start[0])/length, (end[1]-start[1])/length
        def point(distance, side):
            return (start[0]+distance*along[0]-side*along[1], start[1]+distance*along[1]+side*along[0])
        reach = 207 if double else 146
        parts = [line(point(length-152, -reach), end, point(length-152, reach))]
        if both:
            parts.append(line(point(152, -reach), start, point(152, reach)))
        for side in ((-57, 57) if double else (0,)):
            inset = abs(side)*152/reach
            parts.append(line(point(inset if both else 0, side), point(length-inset, side)))
        return union(*parts)

    for char, horizontal, vertical in (("↗", 1, 1), ("↘", 1, -1), ("↖", -1, 1), ("↙", -1, -1)):
        symbol(char, arrow((-206*horizontal, 255-206*vertical), (206*horizontal, 255+206*vertical)))
    for char in "↔⇒⇔":
        symbol(char, arrow((0, 255), (560, 255), char != "⇒", char != "↔"), 750)
    symbol("↕", arrow((0, -43), (0, 634), True))
    symbol("↵", union(arrow((420, 181), (0, 181)), line((420, 181), (420, 539))))
    symbol("⌥", union(line((0, 503), (115, 503), (345, 10), (457, 10)), line((295, 503), (457, 503))))
    symbol("⇧", cut(polygon((0, 299), (245, 592), (490, 299), (369, 299), (369, 0), (121, 0), (121, 299)),
                    polygon((107, 353), (245, 514), (383, 353), (315, 353), (315, 54), (175, 54), (175, 353))))
    symbol("⌫", union(line((0, 255), (164, 473), (614, 473), (614, 37), (164, 37), (0, 255)),
                      line((292, 167), (466, 343)), line((292, 343), (466, 167))), 788)
    symbol("⎋", union(line((0, 484), (0, 304), (180, 304)), line((0, 304), (226, 530),
                      ((535, 530), (556, 2), (226, 2)), ((89, 2), (46, 80), (28, 135)))), 660)
    loops = []
    for horizontal in (-1, 1):
        for vertical in (-1, 1):
            center = (horizontal*170, 255+vertical*170)
            loops.append(cut(ellipse_path(*center, 99, 99), ellipse_path(*center, 49, 49)))
    for edge in (-96, 96):
        loops.extend([stroke(50, (edge, 85), (edge, 425)), stroke(50, (-170, 255+edge), (170, 255+edge))])
    symbol("⌘", union(*loops), 682)


def positioning(font, italic=False, *, angle=None, before_marks=""):
    """Generate anchors from ink bounds, never from the fixed Mono cell."""
    cmap = font.getBestCmap()
    glyphs = font.getGlyphSet()
    from .greek_scripts import script_features
    marks, bases, rules = {}, {}, ["languagesystem DFLT dflt;", "languagesystem latn dflt;",
                                  "languagesystem grek dflt;", before_marks]
    slope = math.tan(math.radians(angle if angle is not None else 9 if italic else 0))
    for code, name in cmap.items():
        char = chr(code)
        if not (unicode.combining(char) or char.isalnum() or char == "◌"):
            continue
        # Signed outline moments subtract counters. Use the area centroid for
        # balance, but keep actual ink extrema for vertical clearance.
        pen = BoundsPen(None)
        glyphs[name].draw(pen)
        if not pen.bounds:
            continue
        left, low, right, high = pen.bounds
        moments = StatisticsPen(glyphs)
        glyphs[name].draw(moments)
        center = moments.meanX if moments.area else (left+right)/2
        origin = moments.meanY if moments.area else (low+high)/2
        if unicode.combining(char):
            group = {0x327: "cedilla", 0x328: "ogonek", 0x326: "below", 0x323: "dot"}.get(code, "above")
            marks[name] = group, center, origin, round(low), round(high)
            edge = low if group == "above" else high if group in ("below","dot") else 0
            rules.append(f"markClass {name} <anchor {round(center+slope*(edge-origin))} {round(edge)}> @{group};")
        else:
            # Integrate the body separately so descenders do not pull top accents sideways.
            base = unicode.normalize("NFD", char)[0]
            if base in "pqgyφηρχψςζξβμ":
                from .symbol_finish import polygon
                body = pathops.Path()
                glyphs[name].draw(body.getPen())
                band = polygon((-500,0),(1800,0),(1800,505),(-500,505))
                clipped = pathops.op(body,band,pathops.PathOp.INTERSECTION)
                local = StatisticsPen(None)
                clipped.draw(local)
                if local.area:
                    center, origin = local.meanX, local.meanY
            if char in "ȷı" or base in "Jj":
                center = round(right-35) if char != "ı" else round(font["hmtx"][name][0]/2)
                origin = high
            elif char in "Ll":
                center = round(left+35)
                origin = low
            bases[name] = center, origin, round(low), round(high), round(right-43)

    from .alternates import soft_dotted, stack_marks
    dot_rules = soft_dotted(font, bases, cmap)
    rules.extend(stack_marks(font, bases, marks, slope))
    rules.extend(dot_rules)
    for group in ("above", "below", "dot", "cedilla", "ogonek"):
        rules.append(f"feature mark {{ lookup attach_{group} {{")
        for name, (center, origin, low, high, edge) in bases.items():
            height = high+50 if group == "above" else low-45 if group in ("below","dot") else low+10
            position = edge if group == "ogonek" else round(center+slope*(height-origin))
            if group == "dot" and name in ("p", "q"):
                # Place the dot under the bowl, beside the descender instead of below it.
                height = -58
                position = round(center+slope*(height-origin)+(36 if name=="p" else -36))
            rules.append(f"pos base {name} <anchor {position} {height}> mark @{group};")
        rules.append(f"}} attach_{group}; }} mark;")
    # A second accent clears the first accent, not just the base letter.
    for group in ("above", "below", "dot"):
        rules.append(f"feature mkmk {{ lookup stack_{group} {{")
        for name, (kind, center, origin, low, high) in marks.items():
            if (kind == "above") == (group == "above"):
                height = high+32 if group == "above" else low-38
                rules.append(f"pos mark {name} <anchor {round(center+slope*(height-origin))} {height}> mark @{group};")
        rules.append(f"}} stack_{group}; }} mkmk;")
    return "\n".join(rules)+"\n"+script_features(cmap)
