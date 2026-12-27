"""Achromat reading masters: tune resolved outlines, then bound pair spacing."""
from collections import defaultdict
from itertools import product
from math import radians, tan
from statistics import median
from string import ascii_letters
from unicodedata import category, normalize

import freetype

from tools import geometry as topology
from .symbol_finish import identity_marks, stroke, transform, union

LOWER_CLEARANCE = 82
OTHER_CLEARANCE = 74
INK_THRESHOLD = bytes(int(value >= 128) for value in range(256))


def open_reading_bearings(font):
    """Add space outside the fitted pairs, before computing mark anchors."""
    table = font["glyf"]
    for code, name in font.getBestCmap().items():
        char = chr(code)
        if category(char) not in {"Lu", "Ll", "Lt"}:
            continue
        # Uprights need more separation than diagonals and open terminals.
        # Dotless substitutes and accented forms must keep their base width.
        base = normalize("NFD", char)[0]
        base = {"ı": "i", "ȷ": "j"}.get(base, base)
        left = 8 if base in "bhiklmnpur" else 5 if base in "tvwxy" else 7
        right = 8 if base in "dhikmnu" else 5 if base in "flrtvwxy" else 7
        glyph = table[name]
        advance, bearing = font["hmtx"][name]
        glyph.coordinates.translate((left, 0))
        glyph.recalcBounds(table)
        font["hmtx"][name] = advance + left + right, bearing + left


def finish_h(font, *, mono, bold, italic):
    """Apply the approved h study after shoulder alignment, before hinting."""
    slope = tan(radians(9)) if italic else 0
    growth = 0 if mono else 43 if bold else 40
    names = {font.getBestCmap()[ord(char)] for char in "hĥħ"}
    for name in names:
        glyph = font["glyf"][name]
        advance, bearing = font["hmtx"][name]
        barred = name == "hbar"
        # The bar and the detached circumflex stay with the ascender. Measure
        # from the upright stem so the Italic arch opens by the same amount.
        points = glyph.coordinates
        stem = round(points[0][0] - slope * (points[0][1]-245))
        inner = stem + (94 if bold else 67)
        width = 147 if bold else 158
        for index, (x, y) in enumerate(points):
            if y > 520:
                continue
            if mono and not barred:
                # Straighten the right stem in the fixed 560-unit cell.
                if y < 410:
                    x = stem + {378: 375, 304: 307, 308: 307, 373: 375}.get(x-stem, x-stem)
            else:
                across = (x-slope*(y-245)-inner)/width
                x += round(growth * min(1, max(0, across)))
            # Lower only the inside of the arch, keeping x-height unchanged.
            low, high = (390, 440) if barred else (390, 423)
            if low <= y <= high and x-slope*(y-245) > inner+10:
                y -= 5
            points[index] = x, y
        font["hmtx"][name] = advance+growth, bearing
        glyph.recalcBounds(font["glyf"])

    # Above-base marks share the horizontal shift of the arch centre.
    if not growth:
        return
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup.LookupType != 4:
            continue
        for subtable in lookup.SubTable:
            for name, record in zip(subtable.BaseCoverage.glyphs, subtable.BaseArray.BaseRecord):
                if name in names:
                    for anchor in record.BaseAnchor:
                        if anchor and anchor.YCoordinate > 490:
                            anchor.XCoordinate += round(growth/2)


def tune_outlines(source, mono, bold):
    identity_marks(source.values(), "Bold" if bold else "Regular")
    # The 67-unit stem is independent of the Mono cell. Widen a counter by
    # moving its own sides, never by scaling the surrounding ascender or foot.
    stem = 93 if bold else 67
    for char, item in source.items():
        base = normalize("NFD", char)[0]
        if mono and base == "ı":
            # The shaping engine substitutes this form when i takes a mark.
            base = "i"
        if mono and char in "()":
            # Match the ascender line without widening the parentheses.
            item.ink = transform(item.ink, scale_y=1.06, dy=10)
            continue
        if base not in ("=NRabdefghiklmnopqrtu" if mono else "Hghnopqru"):
            continue
        contours = topology.contours_of(item.ink)
        if mono and base == "=":
            # Extend the bars without scaling their rounded caps.
            for part in contours:
                part[:] = [(kind, *((x + (37 if x > 280 else -37), y)
                                    for x, y in points)) for kind, *points in part]
            item.ink = topology.to_path(contours)
            continue
        body = [part for part in contours if min(p[1] for _, p, *_ in part) < 490
                and max(p[1] for _, p, *_ in part) > 250]
        if not body:
            continue
        if mono and base == "e":
            # Open the bowl towards the next letter without scaling its stroke.
            def open_bowl(point):
                horizontal, vertical = point
                return horizontal + 14*max(0, min(1, (horizontal-166)/220)), vertical
            for part in body:
                part[:] = [(kind, *map(open_bowl, points)) for kind, *points in part]
        if base in "opq" or (mono and base in "bdg"):
            if len(body) == 2:
                shell, hole = sorted(body, key=lambda part: topology.to_path([part]).bounds[0])
                left, _, right, high = topology.to_path([shell]).bounds
                # q's bottom terminal extends beyond the right upright.
                if base == "q":
                    right = max(point[0] for _, point, *_ in shell if point[1] > 0)
                inner = topology.to_path([hole])
                x0, y0, x1, y1 = inner.bounds
                thickness = stem + (1 if base in "obdg" else 0)
                # The bowl ends at the baseline overshoot, not at the descender.
                bottom = (60 if bold else 52) if base in "pq" else y0
                top = high-(79 if bold else 64) if base in "pq" else y1
                sx = (right-left-2*thickness)/(x1-x0)
                sy = (top-bottom)/(y1-y0)
                corrected = transform(inner, sx, sy, left+thickness-x0*sx, bottom-y0*sy)
                hole[:] = topology.contours_of(corrected)[0]

        # Edit complete vertical runs, including tangent handles. Detached
        # accents retain their shape and follow subsequent bearing changes.
        outer = max(body, key=lambda part: abs(topology.to_path([part]).area))
        left, _, right, _ = topology.to_path([outer]).bounds

        def adjust(point):
            x, y = point
            if mono and base == "N":
                # Recover nine units on each side without kerning the fixed grid.
                x += 20 * max(-1, min(1, ((left + right)/2 - x)/155))
            elif mono and base == "f":
                # Keep both stem edges vertical through the crossbar intersection.
                if 420 <= y <= 495:
                    # Keep the crossbar ends in place when the stem moves right.
                    if x > right-110:
                        x += 40
                    elif x < left+64:
                        x -= 32
                    y = 490 - (490-y)*62/66
                if y <= 621 and 198 <= x <= 272:
                    x = 203 if x < 235 else 268
            elif mono and base == "i" and y <= 70:
                if x < left+70:
                    x -= 22
                elif x > right-84:
                    x += 22
            elif mono and base == "l":
                # Lighten the upright without pulling back the hooked terminal.
                centre = left + 88
                x = centre + (x - centre) * 1.015
                if y < 150:
                    x += 74 * max(0, min(1, (x - right + 115)/95))
            if mono and base == "u":
                # Tuck the left upright inward without thinning it or moving the exit.
                x += 14 * max(0, min(1, (right - 94 - x) / 218))
            # Extend the Mono crossbar ends without changing its stem or cell.
            if mono and base == "t" and 410 <= y <= 475:
                if x < left + 54:
                    x -= 24
                elif x > right - 54:
                    x += 16
            if base == "n" and abs(x-(right-stem)) < 16:
                # At 28 ppem both 67-unit Mono stems can rasterize to one
                # column. Move only the inner edges, preserving the cell.
                x = right-(69 if mono else stem)
            elif mono and base == "n" and abs(x-(right-283)) < 1:
                x += 2
            elif base == "p" and abs(x-(left+stem)) <= 18:
                x = left+stem
            elif base == "H" and not mono and not bold and abs(x-(right-69)) < 2:
                x = right-69
            elif mono and base == "m":
                # Three slightly lighter stems leave both arches open.
                for edge, delta in ((147, -3), (267, 2), (336, -2), (451, 3)):
                    if abs(x-edge) < 2:
                        x += delta
                        break
            elif mono and base == "h" and abs(x-(left+65)) < 1:
                x = left+67
            elif mono and base == "r":
                # Hold the upright farther into the shoulder and avoid straddling
                # the third pixel boundary at 12 ppem. Keep the slab ends fixed.
                if abs(x-273) < 2:
                    x += 2
                if 270 <= x <= 286 and 285 < y < 350:
                    x = 275
                if 170 < x < 350:
                    x -= 16 * min(1, (350-x)/60)
            return x, y

        outer[:] = [(kind, *map(adjust, points)) for kind, *points in outer]
        item.ink = topology.to_path(contours)
        if mono:
            if base == "i":
                # The short entry occupies the empty upper left in fi without moving the dot.
                item.ink = union(item.ink, stroke(63, (left+71, 457), (left+180, 457)))
            # Rebalance one-sided shapes inside the cell, keeping the cut slabs.
            # Keep d's ascender off the 12 ppem grid boundary and balance the
            # two h uprights at 18 ppem without changing either stem width.
            # Static placement survives cell-by-cell drawing without GPOS.
            offset = {"k": -13, "h": -18, "d": 11, "l": 4, "n": -16, "r": 4, "R": 12,
                      "a": 14, "f": 8, "m": -6, "e": 5}.get(base, 0)
            if offset:
                item.ink = transform(item.ink, dx=offset)
        else:
            trim_left, trim_right = {"u": (12, 12), "r": (9, 0), "h": (6, 0),
                                     "g": (0, 5)}.get(base, (0, 0))
            item.adv -= trim_left + trim_right
            if trim_left:
                item.ink = transform(item.ink, dx=-trim_left)


def mixed_space(left, right, minimum):
    """Balance the x-height region without letting open shapes swallow a neighbour."""
    # Sample three bands separately. Cap open space behind a foot or crossbar;
    # it is part of the letter, not all usable as inter-letter whitespace.
    bands = []
    for bottom in (35, 175, 315):
        gaps = [left[row][1] + right[row][0] for row in range(bottom, bottom+140, 5)
                if row in left and row in right]
        if gaps:
            bands.append(min(median(gaps), minimum + 80))
    return sum(bands)/len(bands) if bands else None


def mixed_adjustment(space, previous, initial):
    if space is None:
        return 0
    # Preserve a slightly wider boundary before a capital in identifiers.
    target = 140 if initial else 156
    error = target - previous - space
    if abs(error) < 6:
        return 0
    return max(-34, min(10, round(error * 0.8)))


def fit_pairs(path, glyphs, pairs):
    """Limit close approaches after UFO class expansion and manual corrections."""
    face = freetype.Face(str(path))
    face.set_pixel_sizes(0, face.units_per_EM)
    variants = defaultdict(list)
    profiles = {}
    accents = {}
    for glyph in glyphs:
        if not glyph.uni:
            continue
        char = chr(glyph.uni)
        base = normalize("NFD", char)[0]
        if base not in ascii_letters:
            continue
        variants[base].append(glyph.name)
        face.load_char(char, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        slot = face.glyph
        bitmap = slot.bitmap
        data = bytes(bitmap.buffer).translate(INK_THRESHOLD)
        profile = {}
        for row in range(bitmap.rows):
            line = data[row*bitmap.pitch:row*bitmap.pitch+bitmap.width]
            start = line.find(b'\x01')
            if start >= 0:
                profile[slot.bitmap_top-row-1] = (slot.bitmap_left+start,
                    glyph.adv-slot.bitmap_left-line.rfind(b'\x01')-1)
        if char == base:
            profiles[char] = profile
        else:
            accents[glyph.name] = profile

    # Preserve the existing optical rhythm. Short crossbars and terminals
    # need a hard floor even when the mean whitespace looks generous.
    for first, second in product(ascii_letters, repeat=2):
        left, right = profiles[first], profiles[second]
        minimum = min(left[y][1]+right[y][0] for y in left.keys() & right.keys())
        floor = LOWER_CLEARANCE if first.islower() and second.islower() else OTHER_CLEARANCE
        # Balance the bowl against the short t crossbar, including accented forms.
        if first + second == "Ca":
            floor = 88
        elif first + second == "at":
            floor = 100
        mixed = first.isupper() != second.isupper()
        space = mixed_space(left, right, minimum) if mixed else None
        for names in product(variants[first], variants[second]):
            previous = pairs.get(names, 0)
            if mixed:
                # Base forms determine rhythm; accents may veto tightening.
                delta = mixed_adjustment(space, previous, first.isupper())
                clearance = minimum
                if delta < 0 and (names[0] in accents or names[1] in accents):
                    before = accents.get(names[0], left)
                    after = accents.get(names[1], right)
                    clearance = min(clearance, min(before[row][1] + after[row][0]
                                    for row in before.keys() & after.keys()))
                # Reserve space for the optional -8 ss01 word-initial adjustment.
                if delta < 0:
                    limit = max(floor, 86 if first.isupper() else 80)
                    delta = max(delta, min(0, limit-clearance-previous))
                if delta:
                    previous += delta
                    pairs[names] = previous
            if first + second == "ma":
                previous -= 8
                pairs[names] = previous
            if previous + minimum < floor:
                pairs[names] = floor-minimum
    return variants


def kern_rules(pairs, variants):
    """Encode complete, uniform accent families as classes; keep exceptions literal."""
    remaining = pairs.copy()
    for left, right in product(variants.values(), repeat=2):
        values = {pairs.get(pair, 0) for pair in product(left, right)}
        if len(values) == 1 and 0 not in values:
            yield f"pos [{' '.join(left)}] [{' '.join(right)}] {values.pop()};"
            for pair in product(left, right):
                del remaining[pair]
    for (first, second), value in remaining.items():
        if value:
            yield f"pos {first} {second} {value};"
