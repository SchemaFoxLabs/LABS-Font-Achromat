import math
import pathops
from fontTools.misc.bezierTools import splitCubicAtT
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen

K = 0.5523

def arc_segments(cx, cy, rx, ry, a0, a1):
    """Cubic pieces (at most 90 degrees each) of an elliptical arc; returns the start point and the pieces."""
    pt = lambda t: (cx + rx * math.cos(t), cy + ry * math.sin(t))
    dv = lambda t: (-rx * math.sin(t), ry * math.cos(t))
    t0, t1 = math.radians(a0), math.radians(a1)
    n = max(1, math.ceil(abs(a1 - a0) / 90.0 - 1e-9))
    step = (t1 - t0) / n
    pieces = []
    for i in range(n):
        s0, s1 = t0 + i * step, t0 + (i + 1) * step
        k = 4.0 / 3.0 * math.tan((s1 - s0) / 4.0)
        q0, q3, d0, d3 = pt(s0), pt(s1), dv(s0), dv(s1)
        pieces.append(((q0[0] + k * d0[0], q0[1] + k * d0[1]), (q3[0] - k * d3[0], q3[1] - k * d3[1]), q3))
    return pt(t0), pieces


def ellipse_path(cx, cy, rx, ry):
    p = pathops.Path()
    pen = p.getPen()
    start, pieces = arc_segments(cx, cy, rx, ry, 0, 360)
    pen.moveTo(start)
    for c in pieces:
        pen.curveTo(*c)
    pen.closePath()
    return p


def transform(path, scale_x=1, scale_y=1, dx=0, dy=0):
    result = pathops.Path()
    path.draw(TransformPen(result.getPen(), (scale_x, 0, 0, scale_y, dx, dy)))
    return result


def union(first, *rest):
    for part in rest:
        first = pathops.op(first, part, pathops.PathOp.UNION)
    return first


def polygon(*points):
    path = pathops.Path()
    pen = path.getPen()
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()
    return path


def stroke(width, start, *segments):
    path = pathops.Path()
    pen = path.getPen()
    pen.moveTo(start)
    for segment in segments:
        if len(segment) == 2:
            pen.lineTo(segment)
        else:
            pen.curveTo(*segment)
    path.stroke(width, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    path.convertConicsToQuads(0.5)
    return path


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def mul(a, k):
    return (a[0] * k, a[1] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def norm(a):
    l = math.hypot(*a)
    return (a[0] / l, a[1] / l) if l > 1e-9 else (0.0, 0.0)


def bez(c, t):
    u = 1 - t
    return (u ** 3 * c[0][0] + 3 * u * u * t * c[1][0] + 3 * u * t * t * c[2][0] + t ** 3 * c[3][0],
            u ** 3 * c[0][1] + 3 * u * u * t * c[1][1] + 3 * u * t * t * c[2][1] + t ** 3 * c[3][1])


def bez_d(c, t):
    u = 1 - t
    return (3 * u * u * (c[1][0] - c[0][0]) + 6 * u * t * (c[2][0] - c[1][0]) + 3 * t * t * (c[3][0] - c[2][0]),
            3 * u * u * (c[1][1] - c[0][1]) + 6 * u * t * (c[2][1] - c[1][1]) + 3 * t * t * (c[3][1] - c[2][1]))


def bez_dd(c, t):
    u = 1 - t
    return (6 * u * (c[2][0] - 2 * c[1][0] + c[0][0]) + 6 * t * (c[3][0] - 2 * c[2][0] + c[1][0]),
            6 * u * (c[2][1] - 2 * c[1][1] + c[0][1]) + 6 * t * (c[3][1] - 2 * c[2][1] + c[1][1]))


def seg_tangents(seg):
    """Start and end tangent of a segment ('L', p0, p1) or ('C', p0, c1, c2, p3)."""
    if seg[0] == "L":
        d = norm(sub(seg[2], seg[1]))
        return d, d
    p0, c1, c2, p3 = seg[1:]
    t0 = norm(sub(c1, p0)) if math.dist(c1, p0) > 1e-6 else norm(sub(c2, p0))
    t1 = norm(sub(p3, c2)) if math.dist(p3, c2) > 1e-6 else norm(sub(p3, c1))
    return t0, t1


def extremes_split(seg):
    """A cubic split where its tangent is horizontal or vertical (inside the segment)."""
    if seg[0] == "L":
        return [seg]
    p0, c1, c2, p3 = seg[1:]
    ts = []
    for k in (0, 1):
        a = -p0[k] + 3 * c1[k] - 3 * c2[k] + p3[k]
        b = 2 * (p0[k] - 2 * c1[k] + c2[k])
        c = c1[k] - p0[k]
        roots = []
        if abs(a) < 1e-9:
            if abs(b) > 1e-9:
                roots = [-c / b]
        else:
            disc = b * b - 4 * a * c
            if disc >= 0:
                r = math.sqrt(disc)
                roots = [(-b + r) / (2 * a), (-b - r) / (2 * a)]
        ts += [t for t in roots if 0.02 < t < 0.98]
    if not ts:
        return [seg]
    parts = splitCubicAtT(p0, c1, c2, p3, *sorted(set(round(t, 4) for t in ts)))
    return [("C",) + tuple(p) for p in parts]


# ------------------------------------------------------------------ fitting (Schneider)
def fit(points, t0, t1, tol, depth=0):
    """Fewest cubics through points (first/last are the ends) with end tangents t0 (out of the start) and t1
    (into the end)."""
    if len(points) == 2:
        d = math.dist(*points) / 3
        return [(points[0], add(points[0], mul(t0, d)), sub(points[1], mul(t1, d)), points[1])]
    u = chord_params(points)
    c = generate(points, u, t0, t1)
    err, idx = max_error(points, c, u)
    if err < tol:
        return [c]
    for _ in range(4):
        u = [reparam(c, p, t) for p, t in zip(points, u)]
        c = generate(points, u, t0, t1)
        err, idx = max_error(points, c, u)
        if err < tol:
            return [c]
    if depth > 8 or len(points) < 4:
        return [c]
    idx = max(1, min(len(points) - 2, idx))
    tc = norm(sub(points[idx + 1], points[idx - 1]))
    return fit(points[:idx + 1], t0, tc, tol, depth + 1) + fit(points[idx:], tc, t1, tol, depth + 1)


def chord_params(points):
    d = [0.0]
    for i in range(1, len(points)):
        d.append(d[-1] + math.dist(points[i], points[i - 1]))
    return [x / d[-1] for x in d] if d[-1] else [i / (len(points) - 1) for i in range(len(points))]


def generate(points, u, t0, t1):
    p0, p3 = points[0], points[-1]
    c00 = c01 = c11 = x0 = x1 = 0.0
    for p, t in zip(points, u):
        a0 = mul(t0, 3 * (1 - t) ** 2 * t)
        a1 = mul(t1, -3 * (1 - t) * t * t)          # t1 points into the end, the handle sits behind it
        c00 += dot(a0, a0)
        c01 += dot(a0, a1)
        c11 += dot(a1, a1)
        tmp = sub(p, bez((p0, p0, p3, p3), t))
        x0 += dot(a0, tmp)
        x1 += dot(a1, tmp)
    det = c00 * c11 - c01 * c01
    seg = math.dist(p0, p3)
    if abs(det) > 1e-12:
        al = (x0 * c11 - x1 * c01) / det
        ar = (c00 * x1 - c01 * x0) / det
    else:
        al = ar = seg / 3
    if al < 1e-6 * seg or ar < 1e-6 * seg:
        al = ar = seg / 3
    return (p0, add(p0, mul(t0, al)), sub(p3, mul(t1, ar)), p3)


def max_error(points, c, u):
    worst, idx = 0.0, len(points) // 2
    for i, (p, t) in enumerate(zip(points, u)):
        e = math.dist(bez(c, t), p)
        if e > worst:
            worst, idx = e, i
    return worst, idx


def reparam(c, p, t):
    d = sub(bez(c, t), p)
    d1 = bez_d(c, t)
    d2 = bez_dd(c, t)
    num = dot(d, d1)
    den = dot(d1, d1) + dot(d, d2)
    if abs(den) < 1e-12:
        return t
    return min(1.0, max(0.0, t - num / den))


def sample(seg, n=24):
    if seg[0] == "L":
        return [seg[1], seg[2]]
    c = seg[1:]
    return [bez(c, i / n) for i in range(n + 1)]


# ------------------------------------------------------------------ contours
def contours_of(path):
    rec = RecordingPen()
    path.draw(rec)
    out, cur, start, pos = [], [], None, None
    for op, args in rec.value:
        if op == "moveTo":
            cur, start, pos = [], args[0], args[0]
        elif op == "lineTo":
            if math.dist(pos, args[0]) > 1e-6:
                cur.append(("L", pos, args[0]))
            pos = args[0]
        elif op == "curveTo":
            cur.append(("C", pos) + tuple(args))
            pos = args[-1]
        elif op == "qCurveTo":                              # skia turns some arcs into quadratics: as cubics
            from fontTools.pens.basePen import decomposeQuadraticSegment
            for q, end in decomposeQuadraticSegment(args):
                cur.append(("C", pos, add(pos, mul(sub(q, pos), 2 / 3)), add(end, mul(sub(q, end), 2 / 3)), end))
                pos = end
        elif op in ("closePath", "endPath"):
            if math.dist(pos, start) > 1e-6:
                cur.append(("L", pos, start))
            if cur:
                out.append(cur)
    return out


def seg_len(seg):
    return math.dist(seg[1], seg[-1]) if seg[0] == "L" else sum(math.dist(a, b) for a, b in zip(sample(seg, 8), sample(seg, 8)[1:]))


def draw_contours(contours, pen):
    for segs in contours:
        pen.moveTo(segs[0][1])
        for s in segs:
            if s[0] == "L":
                pen.lineTo(s[2])
            else:
                pen.curveTo(s[2], s[3], s[4])
        pen.closePath()


def to_path(contours):
    p = pathops.Path()
    draw_contours(contours, p.getPen())
    return p


def dense(contours, step=2.0):
    pts = []
    for c in contours:
        for sg in c:
            n = max(2, int(seg_len(sg) / step))
            if sg[0] == "L":
                pts += [(sg[1][0] + (sg[2][0] - sg[1][0]) * i / n, sg[1][1] + (sg[2][1] - sg[1][1]) * i / n) for i in range(n)]
            else:
                pts += [bez(sg[1:], i / n) for i in range(n)]
    return pts


def deviation(a, b, cap=20.0):
    """Largest distance from a point of outline a to outline b, and back (sampled, capped)."""
    def one(pa, pb):
        cell = 4.0
        grid = {}
        for p in pb:
            grid.setdefault((int(p[0] // cell), int(p[1] // cell)), []).append(p)
        r = int(cap // cell) + 1
        worst = 0.0
        for p in pa:
            gx, gy = int(p[0] // cell), int(p[1] // cell)
            best = cap
            for ring in range(r + 1):
                for dx in range(-ring, ring + 1):
                    for dy in (-ring, ring) if abs(dx) != ring else range(-ring, ring + 1):
                        for q in grid.get((gx + dx, gy + dy), ()):
                            d = math.dist(p, q)
                            if d < best:
                                best = d
                if best <= ring * cell:
                    break
            worst = max(worst, best)
        return worst
    pa, pb = dense(a), dense(b)
    return max(one(pa, pb), one(pb, pa))
