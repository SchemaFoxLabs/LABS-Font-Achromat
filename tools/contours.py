"""Bounded repairs on integer quadratic outlines, before hinting."""
from math import hypot


def clean(points):
    # Trimming a cusp can expose a collinear join at its neighbour.
    for _ in range(3):
        previous = points.copy()
        _simplify(points)
        if points == previous:
            break


def _simplify(points):
    # Snap a near-axis line about its midpoint. The long edge of a true italic
    # has a substantially larger slope and is left alone.
    for index, ((x, y), flag) in enumerate(points):
        (px, py), previous = points[index-1]
        if not (flag & previous & 1):
            continue
        dx, dy = abs(x-px), abs(y-py)
        if 0 < dx < dy*.009:
            x = px = round((x+px)/2)
        elif 0 < dy < dx*.009:
            y = py = round((y+py)/2)
        else:
            continue
        points[index-1], points[index] = ((px, py), previous), ((x, y), flag)

    for index in reversed(range(len(points))):
        if len(points) <= 3:
            break
        (x, y), flag = points[index]
        if not flag & 1:
            continue
        (px, py), previous = points[index-1]
        (nx, ny), following = points[(index+1) % len(points)]
        incoming = (px-x, py-y)
        outgoing = (nx-x, ny-y)
        before, after = hypot(*incoming), hypot(*outgoing)
        if min(before, after) == 0:
            if previous & following & 1:
                points.pop(index)
            continue
        cosine = (incoming[0]*outgoing[0]+incoming[1]*outgoing[1])/(before*after)
        if cosine < -.995 and previous & following & 1:
            # Keep a long shallow change of direction as a curve, not a kink.
            distance = abs((x-px)*(ny-py)-(y-py)*(nx-px))/hypot(nx-px, ny-py)
            if distance <= 3:
                points.pop(index)
            else:
                points[index] = ((x, y), 0)
        elif cosine > .968:
            if (before <= 3 and previous & 1) or (after <= 3 and following & 1):
                points.pop(index)
            else:
                # Trim just the tip of a hairpin, preserving the two tangents.
                def trim(vector, length):
                    scale = min(.55, 10/length)
                    return (round(x+vector[0]*scale), round(y+vector[1]*scale))
                first, last = trim(incoming, before), trim(outgoing, after)
                if first != last:
                    points[index:index+1] = [(first, 1), (last, 1)]
