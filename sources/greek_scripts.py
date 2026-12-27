"""Modern Greek and Unicode script forms for the static Achromat family."""
import unicodedata as ud

import pathops
from tools.ufo import Glyph
from tools.geometry import ellipse_path
from .symbol_finish import stroke, transform, union
from .letter_extensions import fit, cut


SUPER = dict(zip("0123456789+-=()","⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾"))
SUB = dict(zip("0123456789+-=()","₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎"))
SUPER.update(zip("abcdefghijklmnoprstuvwxyz","ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ"))
SUB.update(zip("aehijklmnoprstuvxβγρφχ","ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓᵦᵧᵨᵩᵪ"))


def add_forms(glyphs, mono, bold):
    source = {chr(item.uni): item for item in glyphs if item.uni}
    weight = 83 if bold else 64

    def add(char, path, advance=None):
        if char in source:
            source[char].ink, source[char].adv = path, advance
            return
        item = Glyph(f"uni{ord(char):04X}", ord(char), advance)
        item.ink = path
        source[char] = item
        glyphs.append(item)

    def line(*points):
        return stroke(weight, *points)

    def ring(cx, cy, radius, height):
        return cut(ellipse_path(cx, cy, radius, height),
                   ellipse_path(cx, cy, radius-weight, height-weight))

    def draw(char, path, bottom=-12, top=502):
        path = pathops.op(path, pathops.Path(), pathops.PathOp.UNION)
        left, _, right, _ = path.bounds
        width = round(right-left)
        span = min(484, width) if mono else width
        advance = 560 if mono else span+114
        add(char, fit(path, (advance-span)/2, bottom, span, top-bottom), advance)

    # Reuse shared forms but keep distinct Unicode character and glyph identities.
    for char, original in zip("ΑΒΕΖΗΙΚΜΝΟΡΤΥΧομ", "ABEZHIKMNOPTYXoµ"):
        add(char, source[original].ink, source[original].adv)
    for char, path in {
        "Γ": line((0, 0), (0, 670), (393, 670)),
        "Δ": line((0, 0), (290, 660), (580, 0), (0, 0)),
        "Θ": union(ring(270,350,270,362), line((144,350),(396,350))),
        "Λ": line((0,0),(260,660),(520,0)),
        "Ξ": union(*(line((pad,level),(458-pad,level)) for pad,level in ((0,0),(52,320),(0,640)))),
        "Π": line((0,0),(0,640),(453,640),(453,0)),
        "Σ": line((440,640),(0,640),(229,321),(0,0),(450,0)),
        "Φ": union(ring(270,350,270,259),line((270,0),(270,700))),
        "Ψ": union(line((0,647),(0,435),((0,160),(480,160),(480,435)),(480,647)),line((240,0),(240,662))),
        "Ω": line((0,0),(152,0),((-100,160),(-21,659),(259,659)),
                  ((539,659),(619,160),(366,0)),(518,0)),
    }.items():
        draw(char,path,-12 if char=="Θ" else 0,712 if char in "ΘΔΛΩ" else 700)

    # Open counters, rounded returns and distinct descenders are retained in Mono.
    draw("α",union(ring(174,245,174,257),line((392,451),((304,240),(304,41),(405,28)))))
    draw("β",union(line((0,-188),(0,502),((0,800),(347,782),(347,569)),
                        ((347,453),(245,373),(128,373))),
                   line((128,373),((458,403),(443,-99),(32,61)))),-220,760)
    draw("γ",line((0,454),((127,496),(204,52),(204,-172)),
                  ((123,-150),(316,279),(395,465))),-220,490)
    draw("δ",union(ring(193,229,193,239),line((292,400),((208,510),(-7,617),(115,699)),
                                                  ((163,730),(258,717),(318,672)))),-12,760)
    draw("ε",union(line((311,410),((167,545),(-89,347),(137,248)),(213,248)),
                   line((137,248),((-114,189),(52,-98),(337,65)))))
    draw("ζ",line((14,687),(356,687),((-4,433),(-122,72),(168,37)),
                  ((340,15),(363,-45),(249,-174))),-220,760)
    draw("η",union(line((0,419),((72,502),(77,404),(77,314)),(77,30)),
                   line((77,289),((77,540),(391,547),(391,294)),(391,-190))),-220,502)
    draw("θ",union(ring(197,362,197,383),line((40,362),(354,362))),-12,760)
    draw("ι",line((0,460),(0,157),((0,22),(56,17),(116,48))),-12,490)
    draw("κ",union(line((0,26),(0,464)),line((327,462),(5,189)),line((130,302),(333,26))),0,490)
    draw("λ",union(line((25,713),((112,740),(140,630),(176,516)),(375,16)),
                   line((182,465),(0,16))),0,760)
    draw("ν",line((0,453),((87,444),(124,116),(181,22)),((266,126),(373,310),(348,456))),0,490)
    draw("ξ",union(line((291,690),((26,834),(-44,478),(161,452)),(260,452)),
                   line((161,452),((-31,414),(-38,111),(162,76)),((350,46),(374,-37),(239,-151)))),-220,760)
    draw("π",union(line((0,457),(446,457)),line((104,454),(82,27)),
                   line((333,452),(333,126),((333,46),(360,24),(412,32)))),0,490)
    draw("ρ",union(ring(184,245,184,257),line((weight/2,245),(weight/2,-184))),-220,502)
    draw("ς",line((342,416),((68,647),(-145,111),(118,35)),
                  ((277,-9),(380,12),(259,-173))),-220,502)
    draw("σ",union(ring(183,234,183,244),line((179,444),(447,444))))
    draw("τ",union(line((0,458),(366,458)),line((166,446),(166,152),((166,35),(217,22),(303,38)))))
    draw("υ",line((0,456),(0,197),((0,-66),(364,-30),(364,221)),((365,313),(356,382),(325,456))))
    draw("φ",line((88,451),((-153,99),(230,-109),(386,118)),((561,368),(231,623),(218,353)),
                  (218,-187)),-220,502)
    draw("χ",union(line((0,462),(438,-181)),line((416,462),(14,-181))),-220,490)
    draw("ψ",union(line((0,455),(0,260),((0,-47),(438,-47),(438,260)),(438,455)),
                   line((219,454),(219,-186))),-220,490)
    draw("ω",line((78,447),((-99,78),(217,-185),(245,228)),
                  ((273,-185),(589,78),(412,447))))
    draw("ϕ",union(ring(219,245,219,247),line((219,714),(219,-186))),-220,760)
    draw("ϵ",union(line((330,438),((-90,615),(-90,-117),(330,52))),line((20,253),(298,253))))
    draw("ϱ",union(ring(185,245,185,257),line((weight/2,245),(weight/2,-28),
                  ((32,-181),(120,-211),(203,-141)))),-220,502)
    draw("ϑ",line((15,373),((173,70),(456,381),(317,628)),((161,899),(-116,471),(352,376)),
                  ((501,337),(421,-28),(131,48))),-12,760)
    omega=source["ω"]
    add("ϖ",union(omega.ink,line((45,465),(omega.adv-45,465))),omega.adv)

    # Monotonic Greek: attach capital tonos to the left, not on the cap apex.
    for char in "ΆΈΉΊΌΎΏΪΫάέήίόύώϊϋΐΰ":
        letter, *marks = ud.normalize("NFD",char)
        original = source[letter]
        path = original.ink
        advance = original.adv
        for accent in marks:
            mark = source[accent].ink
            left, _, right, top = path.bounds
            if letter.isupper() and accent == "\u0301":
                path = fit(path,156,0,365,700) if mono else transform(path,dx=112)
                if not mono:
                    advance += 112
                mark = fit(mark,24,590,108,134)
            else:
                width = min(226,advance-24) if accent=="\u0308" else 108
                mark = fit(mark,(left+right-width)/2,top+48,width,76 if accent=="\u0308" else 127)
            path = union(path,mark)
        add(char,path,advance)
    for char, original in ((";",";"),("·","·"),("΄","\u0301")):
        draw(char,source[original].ink,source[original].ink.bounds[1],source[original].ink.bounds[3])
    draw("΅",union(source["\u0308"].ink,transform(source["\u0301"].ink,dy=176)),560,912)

    # Breathing and pitch share a row; a diaeresis sits below the pitch mark.
    # Leave an open mouth and a long return: a narrow mirrored comma collapses
    # to the same pixel column in both directions at text sizes.
    smooth = stroke(69 if bold else 61, (0, 152), ((87, 152), (106, 120), (106, 80)),
                    ((106, 36), (72, 6), (8, 0)))
    add("\u0313", fit(smooth, -90, 548, 180, 218), 0)
    add("\u0314", fit(transform(smooth, -1), -90, 548, 180, 218), 0)
    add("\u0342", fit(source["\u0303"].ink, -128, 548, 256, 110), 0)
    for code in range(0x1F00, 0x2000):
        char = chr(code)
        base, *accents = ud.normalize("NFD", char)
        if (base not in "αεηιουωΑΕΗΙΟΥΩ" or not accents or char in source
                or any(mark not in "\u0313\u0314\u0300\u0301\u0342\u0308" for mark in accents)):
            continue
        item = source[base]
        path = item.ink
        left, _, right, high = path.bounds
        paired = len(accents) == 2 and accents[0] != "\u0308" and accents[1] != "\u0342"
        sizes = {"\u0313": (180, 218), "\u0314": (180, 218),
                 "\u0308": (222, 83), "\u0342": (256, 110)}
        dimensions = [sizes.get(accent, (126, 161)) for accent in accents]
        if mono and base.isupper() and accents[-1] == "\u0342":
            # Above the pointed alpha, leave enough pixels for the breathing
            # to stay directional even when the apex and the mark grid-fit.
            breathing = (200, 198) if base == "Α" else (171, 166)
            dimensions = [breathing, (244, 86)]
        span = sum(w for w, _ in dimensions)+64 if paired else max(w for w, _ in dimensions)
        advance = item.adv
        if base.isupper() and not mono:
            # Use the negative space beside the apex of alpha instead of
            # putting the breathing a full extra letter-width to its left.
            inset = 136 if base == "Α" else 0
            shift = max(0, span+84-left-inset)
            path = transform(path, dx=shift)
            advance += round(shift)
            start = 26
            level = 546 if accents[-1] != "\u0342" else 493
        else:
            # A fixed cell cannot absorb a side cluster without distorting its
            # capital. Keep the original stem weight and lift the cluster instead.
            if not mono and span+54 > advance:
                path = transform(path, dx=(span+54-advance)/2)
                advance = span+54
            center = (path.bounds[0]+path.bounds[2])/2
            start = 38 if base.isupper() else max(20, min(advance-span-20, center-span/2))
            level = high+65
            if base == "Α" and span <= 180:
                start, level = 18, 627
        for index, accent in enumerate(accents):
            width, height = dimensions[index]
            offset = 0 if paired else (span-width)/2
            mark = fit(source[accent].ink, start+offset, level, width, height)
            path = union(path, mark)
            if paired:
                start += width+64
            else:
                level += height+52
        add(char, path, advance)

    # Scale around a common script baseline, with a small stroke recovery for small sizes.
    for mapping, baseline in ((SUPER,294),(SUB,-142)):
        for original, char in mapping.items():
            item = source[original]
            advance = 560 if mono else round(item.adv*.58)+42
            offset = (advance-item.adv*.58)/2
            shape = transform(item.ink,.58,.58,offset,baseline)
            outline = transform(shape)
            outline.stroke(11,pathops.LineCap.ROUND_CAP,pathops.LineJoin.ROUND_JOIN,4)
            outline.convertConicsToQuads()
            add(char,union(shape,outline),advance)


def script_features(cmap):
    rules = []
    for tag, mapping in (("sups",SUPER),("subs",SUB)):
        rules.append(f"feature {tag} {{")
        for original, char in mapping.items():
            rules.append(f"sub {cmap[ord(original)]} by {cmap[ord(char)]};")
        rules.append(f"}} {tag};")
    return "\n".join(rules)+"\n"
