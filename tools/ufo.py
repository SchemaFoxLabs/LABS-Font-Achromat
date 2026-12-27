import pathops
from fontTools.pens.pointPen import PointToSegmentPen
from fontTools.ufoLib import UFOReader

from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.pens.transformPen import TransformPointPen


class _Glyph:
    pass


def draw_points(gs, name, pen, depth=0):
    """Draw glyph `name` into point pen `pen`, components decomposed. Returns the glyph object (width, unicodes)."""
    o = _Glyph()
    rec = RecordingPointPen()
    gs.readGlyph(name, o, rec)
    if not hasattr(o, "width"):
        o.width = 0                     # a zero-width glyph (combining mark): the GLIF has no advance
    for op, args, kw in rec.value:
        if op == "addComponent":
            base, matrix = args[0], args[1]
            if depth >= 8 or base not in gs:
                raise ValueError(f"Invalid component {base} in {name}")
            draw_points(gs, base, TransformPointPen(pen, matrix), depth + 1)
        else:
            getattr(pen, op)(*args, **kw)
    return o


class Glyph:
    def __init__(self, name, uni, adv, cx=None):
        self.name, self.uni, self.adv = name, uni, adv
        self.cx = adv / 2.0 if cx is None else cx
        self.ink = pathops.Path()


def load(source):
    r = UFOReader(source)
    gs = r.getGlyphSet()
    order = r.readLib().get("public.glyphOrder") or sorted(gs.keys())
    glyphs = []
    for name in order:
        if name not in gs:
            raise ValueError(f"Missing outline for {name} in {source}")
        p = pathops.Path()
        o = draw_points(gs, name, PointToSegmentPen(p.getPen()))   # components resolved
        g = Glyph(name, (o.unicodes or [None])[0] if hasattr(o, "unicodes") else None, int(getattr(o, "width", 500)))
        g.ink = pathops.op(p, pathops.Path(), pathops.PathOp.UNION)
        if g.ink.area == 0 and not (g.uni and chr(g.uni).isspace()):
            continue                                  # an empty slot waiting to be drawn: not in the font
        glyphs.append(g)
    return glyphs


def flat_kerning(reader):
    """UFO class kerning expanded to glyph pairs, with UFO precedence: glyph-glyph over glyph-group over
    group-glyph over group-group."""
    groups = reader.readGroups()
    members = lambda n: groups.get(n, [n]) if n.startswith("public.kern") else [n]
    rank = lambda a, b: (a.startswith("public.kern")) * 2 + (b.startswith("public.kern"))
    out = {}
    for (a, b), v in sorted(reader.readKerning().items(), key=lambda kv: -rank(*kv[0])):
        for x in members(a):
            for y in members(b):
                out[(x, y)] = v
    return out
