import math
from . import geometry as ct

MERGE_TOL = 1.2          # units: two smooth curves become one if a single cubic stays this close to both
MERGE_TURN = 12.0        # degrees: the joint must be this smooth


def merge_curves(contours):
    """Two curves in a row that join smoothly, at a point that is not an extreme (horizontal / vertical tangent,
    kept for hinting), become one curve when one cubic fits both within MERGE_TOL (a round pen end: one curve per
    corner, not two with a node at 45 degrees)."""
    merged = 0
    out = []
    for segs in contours:
        segs = list(segs)
        changed = True
        while changed and len(segs) > 2:
            changed = False
            n = len(segs)
            for i in range(n):
                a, b_ = segs[i], segs[(i + 1) % n]
                if a[0] != "C" or b_[0] != "C":
                    continue
                _, ta = ct.seg_tangents(a)
                tb, _ = ct.seg_tangents(b_)
                if abs(ta[0]) < 0.02 or abs(ta[1]) < 0.02:
                    continue                                   # an extreme: keep the node
                turn = math.degrees(math.acos(max(-1, min(1, ta[0] * tb[0] + ta[1] * tb[1]))))
                if turn > MERGE_TURN:
                    continue
                pts = ct.sample(a) + ct.sample(b_)[1:]
                t0, _ = ct.seg_tangents(a)
                _, t1 = ct.seg_tangents(b_)
                fitted = ct.fit(pts, t0, t1, MERGE_TOL, depth=99)  # depth 99: no splitting, one cubic or nothing
                if len(fitted) != 1:
                    continue
                c = fitted[0]
                u = ct.chord_params(pts)
                err, _ = ct.max_error(pts, c, u)
                for _ in range(4):
                    u = [ct.reparam(c, q, t) for q, t in zip(pts, u)]
                    err, _ = ct.max_error(pts, c, u)
                if err > MERGE_TOL:
                    continue
                new = ("C",) + tuple(c)
                if i + 1 < n:
                    segs[i:i + 2] = [new]
                else:                                          # wraps: the last and the first
                    segs = [new] + segs[1:-1]
                merged += 1
                changed = True
                break
        out.append(segs)
    return out, merged


LONG = 40                # a line at least this long is an edge; everything between two edges is one rounded run
RUN_TOL = 1.5


def simplify_runs(contours):
    """A pen end, or any rounded stretch between two long straight edges, is drawn in this font as curves with short
    flats and nodes between them. The whole run is refitted as the fewest cubics that stay within RUN_TOL of it,
    keeping its end directions; the short flats disappear into the curve."""
    out, saved = [], 0
    for segs in contours:
        n = len(segs)
        long_ = [s_[0] == "L" and ct.seg_len(s_) >= LONG for s_ in segs]
        if not any(long_) or all(long_):
            out.append(segs)
            continue
        start = long_.index(True)
        order = segs[start:] + segs[:start]                  # begins with a long edge
        flags = long_[start:] + long_[:start]
        new, run = [], []

        def flush():
            nonlocal saved
            if len(run) >= 2 and any(r[0] == "C" for r in run):
                pts = []
                for r in run:
                    sp = ct.sample(r)
                    pts += sp if not pts else sp[1:]
                t0, _ = ct.seg_tangents(run[0])
                _, t1 = ct.seg_tangents(run[-1])
                fitted = ct.fit(pts, t0, t1, RUN_TOL)
                if len(fitted) < len(run):
                    new.extend(("C",) + tuple(c) for c in fitted)
                    saved += len(run) - len(fitted)
                    run.clear()
                    return
            new.extend(run)
            run.clear()
        for s_, is_long in zip(order, flags):
            if is_long:
                flush()
                new.append(s_)
            else:
                run.append(s_)
        flush()
        out.append(new)
    return out, saved
