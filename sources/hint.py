from ttfautohint import ttfautohint

def finish_reading_i(font):
    """Balance the i stem and dot without changing advance or hint point indices."""
    glyph = font["glyf"]["i"]
    if glyph.numberOfContours != 2:
        raise ValueError("Unexpected Regular i outline")
    start = glyph.endPtsOfContours[0] + 1
    dot = glyph.coordinates[start:]
    left, bottom = map(min, zip(*dot))
    right, top = map(max, zip(*dot))
    width, height, baseline, gain = 112, 116, 575, 2
    if right-left == width and top-bottom == height and bottom == baseline:
        return
    if bottom <= 530:
        raise ValueError("Unexpected Regular i outline")
    advance, _ = font["hmtx"]["i"]
    stem = glyph.coordinates[:start]
    first = min(point[0] for point in stem)
    last = max(point[0] for point in stem)
    middle = (first + last)/2
    scale = (last-first+gain)/(last-first)
    for index, (horizontal, vertical) in enumerate(stem):
        glyph.coordinates[index] = round(advance/2 + (horizontal-middle)*scale), vertical
    center = (left + right) / 2
    for index, (horizontal, vertical) in enumerate(dot, start):
        glyph.coordinates[index] = (
            round(advance/2 + (center-middle) + (horizontal-center)*width/(right-left)),
            round(baseline + (vertical-bottom)*height/(top-bottom)),
        )
    glyph.recalcBounds(font["glyf"])
    font["hmtx"]["i"] = advance, glyph.xMin


def alignment_controls(path, *, bold=False):
    from fontTools.ttLib import TTFont
    import unicodedata

    # Only anchor the unreliable edge. Opposite curves (e.g. 6 and 9) need their overshoot.
    rules = []
    with TTFont(path) as font:
        for code, name in font.getBestCmap().items():
            if font["glyf"][name].isComposite():
                continue
            char = chr(code)
            base = unicodedata.normalize("NFD", char)[0]
            if base == "m" and font["post"].isFixedPitch and not bold:
                # Bind both rounded feet and the cut foot to the same baseline.
                # The lowest handles sit slightly below the on-curve cut.
                for index, (_, height) in enumerate(font["glyf"][name].coordinates):
                    if -10 < height <= 3:
                        rules.append(f"{name} l {index} (45,45)")
            if char in "ij":
                # Interpolate the dot as one contour rather than snapping its edges independently.
                glyph = font["glyf"][name]
                start = 0
                for end in glyph.endPtsOfContours:
                    if min(point[1] for point in glyph.coordinates[start:end+1]) > 500:
                        rules.append(f"{name} n {start}-{end}")
                    start = end+1
            for direction, letters, extreme in (("r", "AVWXY246rxvwyl", max),
                                                ("l", "AVWXY349xvwyp", min)):
                if base not in letters:
                    continue
                points = font["glyf"][name].coordinates
                # Accents above and below a base are not alignment targets.
                limit = 770 if base == "l" else 720 if base.isupper() or base.isdigit() else 510
                lower = -240 if base in "py" else -25
                candidates = [(index, point[1]) for index, point in enumerate(points)
                              if lower <= point[1] <= limit]
                if not candidates:
                    continue
                height = extreme(value for index, value in candidates)
                for index, value in candidates:
                    if abs(value-height) <= 2:
                        rules.append(f"{name} {direction} {index} (45,45)")
    return "\n".join(rules) + "\n"


def hint(path, align=False, *, bold=False):
    ttfautohint(in_file=path, out_file=path,
                control_buffer=alignment_controls(path, bold=bold) if align else None,
                hinting_range_min=8, hinting_range_max=50,
                hinting_limit=200,               # above this size the outlines are left alone
                increase_x_height=14,             # round the x-height up at small sizes: lowercase stays open
                windows_compatibility=True,       # widen usWin metrics to the hinted bounds: no clipped tops
                default_script="latn", fallback_script="latn",
                # Components already carry instructions. Avoid a synthetic helper glyph.
                hint_composites=False,
                adjust_subglyphs=False,
                symbol=False)
