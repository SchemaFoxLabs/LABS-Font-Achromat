# Achromat

[![Achromat on drafting guides. Pass through the views to find the feelings in life.](https://cdn.jsdelivr.net/gh/SchemaFoxLabs/LABS-Font-Achromat@1a594fee3e1046d43480820a12b01d2e461200a6a17d4d87309f962d6fc8fe8d/Achromat.png)](Achromat.png)

**Early Access · 0.120** — Achromat and Achromat Mono each include Regular,
Bold and Italic for desktop and web. The fonts cover Latin and Greek text.

Spacing and outlines may change before the stable release. If you use Achromat
in a layout where line breaks matter, keep a copy of the version you tested.
Replace earlier studies before comparing the fonts. The default line height
has changed from 1.65 to 1.50 em. For stacked accents, keep 1.65 or more.

[![Regular, Bold and Italic: Light at noon in Achromat and readFile(01) in Achromat Mono.](https://cdn.jsdelivr.net/gh/SchemaFoxLabs/LABS-Font-Achromat@1a594fee3e1046d43480820a12b01d2e461200a6a17d4d87309f962d6fc8fe8d/Styles.png)](Styles.png)

## Reading specimen

[![A line of light, the word parallel and three similar filenames. The paragraphs use Regular, Italic and Mono Regular.](https://cdn.jsdelivr.net/gh/SchemaFoxLabs/LABS-Font-Achromat@1a594fee3e1046d43480820a12b01d2e461200a6a17d4d87309f962d6fc8fe8d/Specimen.png)](Specimen.png)

[Read as plain text](Specimen.txt) · [Open the specimen files](#specimen-files)

## Reading and accessibility

These examples describe how the fonts lay out text. They measure spacing,
not reading speed or comfort.

- **Changing numbers.** In Regular, `11` and `88` both occupy 1.16 em.
  We checked every pair from `00` to `99` with default HarfBuzz shaping.
  Within each of the six faces, all 100 pairs have the same width.
- **Stacked accents.** In Mono, `n` and `ń̇` each occupy one 560-unit cell.
  The second sample is an n followed by an acute accent (U+0301) and a dot
  above (U+0307). OpenType anchors position the marks without adding width.
  They still need vertical space. Start with a line height of 1.65 and
  check adjacent lines at your intended text size and zoom.
- **Mixed-case names.** The optional `ss01` setting in the proportional faces
  changes the spacing in `readFile`: 25 units more before the F and 8 fewer
  after it. The spelling stays the same.

[![Advance guides around 11 and 88, plain and accented n, and readFile with ss01 off and on.](https://cdn.jsdelivr.net/gh/SchemaFoxLabs/LABS-Font-Achromat@1a594fee3e1046d43480820a12b01d2e461200a6a17d4d87309f962d6fc8fe8d/Reading.png)](Reading.png)

## When to use another face

- **Small labels:** Regular’s x-height is 0.49 em. Check `i`, `n` and `m` at
  the smallest size you support. If their strokes fade or run together
  and the text cannot grow, try a face with a larger x-height.
- **Code editors:** Mono keeps the same 560-unit cell across all three styles.
  Neither family includes a combined Bold Italic face yet. If your editor
  requests both at once, it may synthesize the result.
- **Equations:** The fonts cover labels such as `Δt`, `H₂O` and `10⁻³`.
  For equation layout, use a math font with an OpenType MATH table.
- **Multilingual text:** Each face maps 748 Unicode code points, including
  Latin Extended-A. Provide fallback fonts for Arabic, Cyrillic and CJK.

## Build and install · 0.120

### Environment requirements

The desktop fonts need an app that supports TrueType. The web fonts need
a browser that supports WOFF2. Python is only needed to rebuild the web files.

### Application scenarios

**Desktop.** Download the TTF files you want, open each in your system’s font viewer and choose **Install**. Reopen your app and select the family by name.

| Family | Desktop fonts |
| --- | --- |
| Achromat | [Regular](Achromat-Regular.ttf) · [Bold](Achromat-Bold.ttf) · [Italic](Achromat-Italic.ttf) |
| Achromat Mono | [Regular](AchromatMono-Regular.ttf) · [Bold](AchromatMono-Bold.ttf) · [Italic](AchromatMono-Italic.ttf) |

**Web.** Copy [achromat.css](achromat.css) and all six WOFF2 files into a `fonts/` folder beside your HTML file. Keep the filenames unchanged.

```html
<link rel="stylesheet" href="./fonts/achromat.css">
```

```css
body {
  font-family: "Achromat", sans-serif;
  line-height: 1.65;
}

code, pre {
  font-family: "Achromat Mono", monospace;
}

/* Optional: use on proportional labels such as readFile. */
.identifier {
  font-family: "Achromat", sans-serif;
  font-feature-settings: "ss01" 1;
}
```

**Build from source.** See the [build guide](https://github.com/SchemaFoxLabs/LABS-Font-Achromat/blob/main/BUILDING.md) and [component licenses](https://github.com/SchemaFoxLabs/LABS-Font-Achromat/blob/main/LICENSES.md) in the repository.

**Rebuild WOFF2 (optional).** The release archive contains ready-to-use fonts. To regenerate the web files from the shipped TTFs, run these commands in the release directory using a Python virtual environment. The output goes to a separate folder.

```sh
python -m pip install "fonttools[woff]"
python -c "from pathlib import Path; Path('web').mkdir(exist_ok=True)"
python -m fontTools.ttLib.woff2 compress Achromat-Regular.ttf -o web/Achromat-Regular.woff2
python -m fontTools.ttLib.woff2 compress Achromat-Bold.ttf -o web/Achromat-Bold.woff2
python -m fontTools.ttLib.woff2 compress Achromat-Italic.ttf -o web/Achromat-Italic.woff2
python -m fontTools.ttLib.woff2 compress AchromatMono-Regular.ttf -o web/AchromatMono-Regular.woff2
python -m fontTools.ttLib.woff2 compress AchromatMono-Bold.ttf -o web/AchromatMono-Bold.woff2
python -m fontTools.ttLib.woff2 compress AchromatMono-Italic.ttf -o web/AchromatMono-Italic.woff2
```

## Report an issue

- [Font quality](https://github.com/SchemaFoxLabs/LABS-Font-Achromat/issues/new?template=01-font-quality.yml) — letterforms, spacing, accents, missing characters or faint strokes.
- [Compatibility](https://github.com/SchemaFoxLabs/LABS-Font-Achromat/issues/new?template=02-compatibility.yml) — installation, style selection, browser loading, printing or export.

## Design trade-offs

### A steady line without identical strokes

Regular aligns the lowercase bodies to a common x-height while keeping
the different endings of a handwritten stroke. The left foot of `A` is
round and the right foot ends in an angled cut. The tail of `a` echoes
the longer stroke of `Q`. The handwritten master survives in the motto
above the wordmark; it is not part of the six-face release.

[![Regular: the feet of A, the tails of a and Q, and the distinction between zero and O.](https://cdn.jsdelivr.net/gh/SchemaFoxLabs/LABS-Font-Achromat@1a594fee3e1046d43480820a12b01d2e461200a6a17d4d87309f962d6fc8fe8d/Letterforms.png)](Letterforms.png)

A short diagonal inside `0` distinguishes it from `O` without crossing the
whole counter. At small sizes that mark has fewer pixels to work with.
Check `0O` at your usual zoom if you read identifiers or serial numbers.

### Column alignment versus even spacing

In `parallel`, the two narrow stems of `ll` leave more white space than
the arches of `m` in `minimum`. Regular can vary the width of each letter.
Mono keeps each letter in a 560-unit cell so changing weight or slant
doesn't move the next column. The curved foot of `l` fills some of the
gap without turning it into the flat base of `1`.

### One pair, two decisions

The last two letters of *Achromat* show the difference. In Regular the
crossbar of `t` came close to the bowl of `a`, so the pair gained space.
In Mono the gap was wide, so the crossbar grew toward the `a` while
both cells stayed fixed.

[![Regular and Mono at in versions 0.117, 0.118 and 0.119. The guides mark the full advance.](https://cdn.jsdelivr.net/gh/SchemaFoxLabs/LABS-Font-Achromat@1a594fee3e1046d43480820a12b01d2e461200a6a17d4d87309f962d6fc8fe8d/Spacing.png)](Spacing.png)

Nearest horizontal ink gap in `at`, in font units (1,000 per em):

```text
                0.117    0.118    0.119
Regular            86      100      100
Mono              247      223      216
```

These measurements use HarfBuzz shaping and unhinted outlines rendered
at 1,000 pixels per em. Each value is the smallest gap on a row containing
both letters.
The vertical guides show the full advance, not the gap. Pixel rounding on
your screen can change how that gap looks.

## Specimen files

Light: [Wordmark](Achromat.png) · [Styles](Styles.png) · [Text](Specimen.png) · [Reading guides](Reading.png) · [Letterforms](Letterforms.png) · [Spacing](Spacing.png)

Dark: [Wordmark](Achromat-dark.png) · [Styles](Styles-dark.png) · [Text](Specimen-dark.png) · [Reading guides](Reading-dark.png) · [Letterforms](Letterforms-dark.png) · [Spacing](Spacing-dark.png)

## Credits and license

Designed by AliceTuna at Schema'Fox Labs.

Copyright 2026 The Achromat Project Authors (https://github.com/SchemaFoxLabs/LABS-Font-Achromat) - AliceTuna

The fonts are licensed under the [SIL Open Font License 1.1](OFL.txt). You can use and embed them in commercial work. When redistributing the fonts, keep the copyright notice and license with them. The fonts may not be sold on their own. Documents you create with them do not have to use the OFL.

**Logo.** The lens artwork in the repository root is separate from the fonts
and is not licensed under the OFL. Noncommercial educational and editorial
uses are permitted with attribution. See the [logo usage terms](https://github.com/SchemaFoxLabs/LABS-Font-Achromat/blob/main/LOGO-LICENSE.md).
