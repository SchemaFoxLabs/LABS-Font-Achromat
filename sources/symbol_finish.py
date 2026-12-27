"""Optical finishing for the two release faces, before hinting."""
import unicodedata

import pathops
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from tools import geometry as topology, refit as denoise
from tools.geometry import ellipse_path, polygon, stroke, transform, union


def hand_edited():
    entries = Path(__file__).with_name("hand_edited.txt").read_text(encoding="utf-8")
    return {line.strip() for line in entries.splitlines() if line.strip() and not line.startswith("#")}


def identity_marks(glyphs, style="Regular"):
    # Draw before italic shear and script derivation. Each nib retains its own
    # stem, baseline stroke, bar width and top bevel.
    stem, foot, bar, bevel = {
        "Regular": (70, 68, 86, 12),
        "Bold": (94, 90, 96, 15),
        "Handwriting": (74, 68, 74, 10),
        "Mild": (71, 60, 71, 14),
        "Etching": (74, 56, 74, 18),
    }[style]
    for glyph in glyphs:
        if glyph.uni not in (49, 124):
            continue
        centre = glyph.adv / 2
        path = pathops.Path()
        pen = path.getPen()
        if glyph.uni == 124:
            # Continuous pipe, square at the top and semicircular at the foot.
            radius = bar / 2
            bottom = -240 + radius
            handle = radius * .552285
            pen.moveTo((centre-radius, 790))
            pen.lineTo((centre+radius, 790))
            pen.lineTo((centre+radius, bottom))
            pen.curveTo((centre+radius, bottom-handle), (centre+handle, -240), (centre, -240))
            pen.curveTo((centre-handle, -240), (centre-radius, bottom-handle), (centre-radius, bottom))
        else:
            left = centre + 12 - stem/2
            right = left + stem
            top = 700 if style in ("Mild", "Etching") else 712
            # The diagonal ends in a round entry; the opposite edge has F's short cut.
            pen.moveTo((left, top))
            pen.lineTo((right-4, top))
            pen.lineTo((right, top-bevel))
            pen.lineTo((right, foot))
            pen.lineTo((centre+123, foot))
            pen.lineTo((centre+185, 0))
            pen.lineTo((centre-137, 0))
            pen.curveTo((centre-137-foot*.67, 0), (centre-137-foot*.67, foot), (centre-137, foot))
            pen.lineTo((left, foot))
            pen.lineTo((left, top-stem*1.30))
            tip = left-133
            pen.lineTo((tip+stem*.64, top-112-stem*.77))
            pen.curveTo((tip+stem*.13, top-112-stem*1.2),
                        (tip-stem*.51, top-112-stem*.43), (tip, top-112))
        pen.closePath()
        glyph.ink = path


def diamond(cx, cy, radius, height):
    return polygon((cx - radius, cy), (cx, cy + height), (cx + radius, cy), (cx, cy - height))


def rate(count, mono):
    if mono and count > 1:
        # Stack the shared pair at the right; the third counter forms the L foot.
        ring = pathops.op(diamond(0, 0, 78, 98), diamond(0, 0, 29, 39),
                          pathops.PathOp.DIFFERENCE)
        centers = [(78, 602), (414, 98), (414, 332)]
        if count == 3:
            centers.append((224, 98))
        slash = polygon((0, 0), (54, 0), (460, 700), (406, 700))
        return union(slash, *(transform(ring, dx=left, dy=bottom) for left, bottom in centers))

    # Leave a clear gap between adjacent diamond counters even in one Mono cell.
    span = 482 if mono else 558 + 207 * (count - 1)
    radius = min(96, (span - 100 - (count - 1) * 22) / (2 * count))
    height = min(142, radius * 1.55)
    inset = min(46, radius * 0.49)
    ring = pathops.op(diamond(0, 0, radius, height),
                      diamond(0, 0, radius - inset, height * (1 - inset / radius)),
                      pathops.PathOp.DIFFERENCE)
    marks = [transform(ring, dx=radius, dy=700-height)]
    for index in range(count):
        marks.append(transform(ring, dx=span-radius-index*(2*radius+22), dy=height))
    end = span - (count-1)*(2*radius+22)
    return union(polygon((26, 0), (78, 0), (end-26, 700), (end-78, 700)), *marks)


def designs(mono):
    shapes = {}
    # Smooth single S spine; the previous dollar doubled back at its lower terminal.
    shapes["$"] = union(stroke(68, (170, 550),
                                ((95, 735), (-181, 672), (-181, 510)),
                                ((-181, 315), (190, 410), (190, 197)),
                                ((190, 28), (-87, -12), (-192, 148))),
                        stroke(56, (0, -78), (0, 784)))
    shapes["€"] = union(stroke(66, (201, 598),
                                ((80, 764), (-144, 664), (-144, 350)),
                                ((-144, 36), (80, -64), (201, 102))),
                        stroke(51, (-225, 417), (104, 417)),
                        stroke(51, (-225, 283), (69, 283)))
    shapes["£"] = union(stroke(68, (178, 577),
                                ((135, 733), (-137, 703), (-121, 489)),
                                ((-111, 340), (-59, 160), (-192, 34))),
                        polygon((-210, 0), (-210, 68), (180, 68), (221, 0)),
                        stroke(56, (-205, 333), (82, 333)))
    shapes["¥"] = union(stroke(66, (-191, 673), (0, 375), (191, 673)),
                        stroke(66, (0, 375), (0, 32)),
                        stroke(51, (-147, 311), (147, 311)), stroke(51, (-147, 184), (147, 184)))
    shapes["¢"] = union(stroke(62, (153, 469),
                                ((66, 616), (-157, 531), (-157, 300)),
                                ((-157, 69), (66, -16), (153, 131))),
                        stroke(50, (1, -65), (1, 662)))
    # Two interlocking shoulders enclose one open, diagonal counter.
    shoulder = stroke(57, (105, 605), ((57, 731), (-109, 690), (-109, 586)),
                      ((-109, 456), (121, 455), (121, 328)),
                      ((121, 277), (89, 243), (50, 224)))
    shapes["§"] = union(shoulder, transform(shoulder, -1, -1, 0, 700))
    pilcrow = pathops.Path()
    pen = pilcrow.getPen()
    pen.moveTo((162, 700))
    pen.curveTo((-54, 700), (-54, 369), (136, 369))
    for point in ((136, -145), (198, -145), (198, 640), (280, 640), (280, -145),
                  (342, -145), (342, 700)):
        pen.lineTo(point)
    pen.closePath()
    shapes["¶"] = pilcrow
    for char, levels in (("†", (473,)), ("‡", (487, 86))):
        shapes[char] = union(polygon((-31, 700), (31, 700), (31, -119), (0, -177), (-31, -119)),
                             *(stroke(57, (-169, level), (169, level)) for level in levels))
    for count, char in enumerate("%‰‱", 1):
        shapes[char] = rate(count, mono)
    for char, radius in (("·", 45), ("•", 90)):
        shapes[char] = diamond(0, 255, radius, radius)
    shapes["°"] = pathops.op(ellipse_path(0, 587, 122, 122),
                             ellipse_path(0, 587, 65, 65), pathops.PathOp.DIFFERENCE)
    arms = [stroke(54, (sign*95, side*95+300), (sign*172, side*172+300))
            for sign in (-1, 1) for side in (-1, 1)]
    shapes["¤"] = pathops.op(union(ellipse_path(0, 300, 169, 169), *arms),
                             ellipse_path(0, 300, 108, 108), pathops.PathOp.DIFFERENCE)
    shapes["¦"] = union(stroke(86, (0, -171), (0, 116)), stroke(86, (0, 394), (0, 681)))
    shapes["¬"] = stroke(58, (-141, 312), (141, 312), (141, 155))
    # A straight, symmetric minus shares the arithmetic axis with plus.
    end = 218 if mono else 197
    shapes["−"] = polygon((-end, 218), (end, 218), (end, 292), (-end, 292))
    shapes["×"] = union(stroke(62, (-119, 136), (119, 374)), stroke(62, (-119, 374), (119, 136)))
    radius = 236 if mono else 308
    ring = pathops.op(ellipse_path(0, 350, radius, 310),
                      ellipse_path(0, 350, radius-63, 250), pathops.PathOp.DIFFERENCE)
    reach = radius - 49
    shapes["∅"] = union(ring, polygon((-reach-31, -10), (-reach+31, -10),
                                      (reach+31, 710), (reach-31, 710)))
    shapes["÷"] = union(stroke(58, (-137, 255), (137, 255)),
                        diamond(0, 67, 73, 73), diamond(0, 443, 73, 73))
    shapes["±"] = union(stroke(58, (-138, 314), (138, 314)), stroke(58, (0, 182), (0, 446)),
                        stroke(58, (-138, 49), (138, 49)))
    # Explicit peaks survive grid fitting where a shallow cubic became '='.
    wave = stroke(64, (-170, 0), ((-112, 162), (112, -162), (170, 0)))
    shapes["≈"] = union(transform(wave, dy=157), transform(wave, dy=353))
    for char, sign in (("≤", 1), ("≥", -1)):
        shapes[char] = union(stroke(56, (145*sign, 461), (-145*sign, 310), (145*sign, 159)),
                             stroke(56, (-145, 23), (145, 23)))
    shapes["≠"] = union(stroke(56, (-143, 330), (143, 330)), stroke(56, (-143, 180), (143, 180)),
                        polygon((-134, 33), (-69, 33), (134, 477), (69, 477)))
    # Use mirrored pairs, with a pointed tip and a consistent shaft thickness.
    length = 238 if mono else 298
    arrow = polygon((-length, 225), (length-120, 225), (length-231, 98),
                    (length-153, 98), (length, 255), (length-153, 412),
                    (length-231, 412), (length-120, 285), (-length, 285))
    shapes["→"], shapes["←"] = arrow, transform(arrow, -1)
    up = polygon((-30, 45), (30, 45), (30, 527), (157, 416), (157, 494),
                 (0, 647), (-157, 494), (-157, 416), (-30, 527))
    shapes["↑"], shapes["↓"] = up, transform(up, 1, -1, 0, 692)
    for char, double, sign in (("‹", False, 1), ("›", False, -1), ("«", True, 1), ("»", True, -1)):
        mark = polygon((-109, 255), (36, 430), (116, 430), (-12, 255), (116, 80), (36, 80))
        shapes[char] = transform(union(mark, transform(mark, dx=178)) if double else mark, sign)
    return shapes


def finish(glyphs, mono=False):
    shapes = designs(mono)
    protected = hand_edited()
    # Mirror the current pen forms rather than the early punctuation drafts.
    source = {chr(glyph.uni): glyph.ink for glyph in glyphs if glyph.uni}
    for inverted, upright in (("¿", "?"), ("¡", "!")):
        if upright in source:
            shapes[inverted] = transform(source[upright], -1, -1, 0, 490)
    # Separate lengths within one cell and keep the thinnest unhinted bars
    # visible when they straddle two pixel rows. Retain the original cuts.
    for char, width in (("-", 248 if mono else 238), ("–", 344), ("—", 532)):
        left, low, right, high = source[char].bounds
        span = width if mono or char == "-" else right-left
        # Keep Mono dashes one pixel above the arithmetic axis at 12 ppem.
        center = 255 if char == "-" or not mono else 339
        height = 90 if high-low > 70 else 80
        scale = height/(high-low)
        # A2 extends the shaft by 60, leaving the round terminal and cut intact.
        extension = 60 if mono and char == "-" else 0
        shape = transform(source[char], (span-extension)/(right-left), scale,
                          dy=center-(low+high)*scale/2)
        if extension:
            middle = sum(shape.bounds[::2])/2
            def extend(point):
                x, y = point
                return (x+extension if x > middle else x, y)
            shape = topology.to_path([[(kind, *map(extend, points)) for kind, *points in contour]
                                      for contour in topology.contours_of(shape)])
        shapes[char] = shape
    # Align superior figures and keep the fraction counters clear of the slash.
    for char in "¹²³":
        if char in source:
            bottom, top = source[char].bounds[1::2]
            scale = 426 / (top-bottom)
            shapes[char] = transform(source[char], scale_y=scale, dy=710-bottom*scale-426)
    for char in "¼½¾":
        if char not in source:
            continue
        parts = []
        for contour in source[char].contours:
            _, bottom, _, top = contour.bounds
            if top-bottom > 600:
                parts.append(transform(contour, dy=-10))
            elif bottom > 250:
                parts.append(transform(contour, scale_y=0.93, dy=31))
            else:
                parts.append(transform(contour, scale_y=0.93, dy=9))
        # Append rather than union: the enclosed contour of 4 is a counter.
        shapes[char] = pathops.Path()
        for part in parts:
            part.draw(shapes[char].getPen())
    for glyph in glyphs:
        if not glyph.uni or glyph.name in protected:
            continue
        char = chr(glyph.uni)
        if char in shapes:
            path = shapes[char]
            left, _, right, _ = path.bounds
            glyph.ink = transform(path, dx=round((glyph.adv - left - right) / 2))
        # Reject refits that change winding, move the boundary or add points.
        if len(glyph.ink.points) < 24 or unicodedata.category(char).startswith("M"):
            continue
        original = topology.contours_of(glyph.ink)
        # Give the hinter explicit cap and baseline extrema without flattening round overshoots.
        if unicodedata.normalize("NFD", char)[0] in ("C", "S"):
            glyph.ink = topology.to_path([
                [piece for segment in contour for piece in topology.extremes_split(segment)]
                for contour in original
            ])
            continue
        merged, _ = denoise.merge_curves(original)
        reduced, _ = denoise.simplify_runs(merged)
        candidate = topology.to_path(reduced)
        if (len(candidate.points) < len(glyph.ink.points)
                and abs(candidate.area - glyph.ink.area) < abs(glyph.ink.area) * 0.003
                and topology.deviation(original, reduced) <= 1.6):
            glyph.ink = candidate


def trim_contour(contour):
    # TrueType infers the midpoint of two controls; keep extrema and sharp corners.
    for index in range(len(contour)-1, -1, -1):
        if len(contour) <= 3:
            break
        left, first = contour[index-1]
        point, flag = contour[index]
        right, last = contour[(index+1) % len(contour)]
        if not first & 1 and not last & 1 and flag & 1:
            if all(abs(2*value-start-end) <= 1 for value, start, end in zip(point, left, right)):
                contour.pop(index)
        elif first & 1 and last & 1:
            horizontal, vertical = right[0]-left[0], right[1]-left[1]
            offset_x, offset_y = point[0]-left[0], point[1]-left[1]
            length_sq = horizontal**2 + vertical**2
            projection = horizontal*offset_x + vertical*offset_y
            cross = horizontal*offset_y - vertical*offset_x
            if 0 < projection < length_sq and 4*cross**2 <= length_sq:
                contour.pop(index)


def align_shoulders(glyph, base):
    # The leading flick already reaches x-height. Raise only the arches and
    # their inside curves, fading the shift into the vertical stems.
    rise, join = {"m": (45, 107), "n": (15, 120), "h": (36, 68)}[base]
    left = min(horizontal for horizontal, vertical in glyph.coordinates if 0 <= vertical <= 490)
    for index, (horizontal, vertical) in enumerate(glyph.coordinates):
        if 230 < vertical < 490:
            blend = min(1, max(0, (horizontal-left-join)/38))
            lift = round(rise * blend * min(1, (vertical-230)/125))
            glyph.coordinates[index] = horizontal, vertical + lift


def soften_a_join(contour):
    # Round the notch between the bowl and stem, retaining both shoulders.
    for index, ((horizontal, height), flag) in enumerate(contour):
        if not flag & 1 or height not in (470, 471) or horizontal < 300:
            continue
        (left, before), prev_flag = contour[index-1]
        (right, after), next_flag = contour[(index+1) % len(contour)]
        if prev_flag & 1 or next_flag & 1 or before <= height or after <= height:
            continue
        # The Bold stem's original handle doubles back across the join.
        contour[index-1:index+2] = [
            ((min(left, horizontal-15), 503), 0),
            ((horizontal-9, 489), 0),
            ((horizontal, 481), 0),
            ((horizontal+8, 490), 0),
        ]
        break


def compact_ttf(path, *, mono=False, bold=False, italic=False, topology_only=False):
    # Integer rounding during cubic-to-quadratic conversion can collapse neighbours.
    font = TTFont(path)
    # After applying a Mono style, clean up rounding without repeating design edits.
    protected = set() if topology_only else hand_edited()
    bases = {name: unicodedata.normalize("NFD", chr(code))[0]
             for code, name in font.getBestCmap().items()}
    for name in font.getGlyphOrder():
        glyph = font["glyf"][name]
        if glyph.numberOfContours <= 0:
            continue
        if not topology_only and bases.get(name) in ("m", "n", "h"):
            align_shoulders(glyph, bases[name])
        elif not topology_only and name == "j":
            # Match the vertical extent of the i dot without changing its width.
            for index, (horizontal, vertical) in enumerate(glyph.coordinates):
                if vertical >= 572:
                    glyph.coordinates[index] = horizontal, round(563 + (vertical-572)*87/81)
        start, points, flags, ends = 0, [], [], []
        for end in glyph.endPtsOfContours:
            contour = list(zip(glyph.coordinates[start:end+1], glyph.flags[start:end+1]))
            start = end + 1
            # The Bold 3 has a hairline speck that rounds down to a zero-area contour.
            if len(contour) <= 3 and len({point for point, flag in contour}) < 3:
                continue
            position = 0
            while position < len(contour) and len(contour) > 3:
                point, flag = contour[position]
                previous, prev_flag = contour[position-1]
                # Remove a collapsed quadratic that doubles back to its start.
                if (position >= 2 and prev_flag & 1 == 0 and flag & 1 and contour[position-2] == (point, flag)
                        and max(abs(first-last) for first,last in zip(point,previous)) <= 1):
                    del contour[position-1:position+1]
                    position = 0
                    continue
                if previous != point:
                    position += 1
                    continue
                # Preserve an implicit quadratic midpoint if its handle is removed.
                if (flag & 1) != (prev_flag & 1):
                    handle = position if not flag & 1 else position-1
                    other, other_flag = contour[(position+1 if not flag & 1 else position-2) % len(contour)]
                    if not other_flag & 1:
                        midpoint = tuple(round((first+second)/2) for first, second in zip(point, other))
                        if midpoint != point:
                            contour[handle] = (midpoint, 1)
                            position = 0
                            continue
                    contour.pop(handle)
                else:
                    contour[position-1] = (point, 1)
                    contour.pop(position)
                position = 0
            # A longer contour can collapse to a zero-area triangle during de-duplication.
            if len(contour) <= 3 and len({point for point, flag in contour}) < 3:
                continue
            if name not in protected:
                trim_contour(contour)
            if not topology_only and bases.get(name) == "a":
                soften_a_join(contour)
            points.extend(point for point, flag in contour)
            flags.extend(flag for point, flag in contour)
            ends.append(len(points)-1)
        glyph.coordinates = GlyphCoordinates(points)
        glyph.flags = bytearray(flags)
        glyph.endPtsOfContours = ends
        glyph.numberOfContours = len(ends)
    if not topology_only:
        from .optical_fit import finish_h
        finish_h(font, mono=mono, bold=bold, italic=italic)
    font.save(path)
