# Building Achromat

Use 64-bit CPython 3.11.9 in a clean virtual environment. Run from the
repository root or the extracted source archive. The lock file covers
Windows x64 and manylinux x86-64.

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux: source .venv/bin/activate
python -m pip install --only-binary=:all: --require-hashes -r tools/requirements.lock
python -m tools.build
python -m tools.check
```

The build writes six TTFs and six WOFF2s to `build/`. Only `sources/`,
`tools/` and the root `OFL.txt` are needed after dependency installation.
The compiler does not read the reference font binaries, use system fonts
or require a network connection. The check tests the rebuilt files.
Only in the full repository, add `--reference` to compare with the
checked-in binaries. The source archive omits binaries and artwork.

## Sources

- Edit the four UFOs in `sources/`. Regular and Bold are separate masters.
  Italic is an upright input with its own m and zero, slanted during the
  build. Mono is shared by all three fixed-cell faces.
- The UFOs alone are not the final designs. The modules alongside them
  supply Greek and scientific forms, symbol coordinates, optical fitting,
  anchors, kerning and hint controls. The output x-height is measured
  after fitting, not copied from the master guidelines.
- `sources/family.py` declares the version, release epoch and family matrix.
  Update them together for a new release. The default date is fixed per
  release. Setting `SOURCE_DATE_EPOCH` overrides it and changes the output.
- `tools/` contains the independent compiler, geometry utilities, packaging
  and tests. See [licensing by component](LICENSES.md).

## Distribution (full repository only)

```sh
python -m tools.build --package
python -m tools.check --reference --package
```

Packaging additionally reads the README, stylesheet, specimen transcript
and twelve PNG specimens. It does not regenerate artwork or include the logo. Keep
the original line endings of these inputs. Changing a document changes
the archive checksum but not the fonts.

README images use jsDelivr URLs pinned to the commit containing the PNGs.
When changing artwork, commit the files first, then update the image URLs
to that full commit ID. Keep the enclosing links relative to the repository.
The packager converts those embeds to local images for offline reading.

CI uses hosted runners with read-only repository permissions. Windows is
the binary reference; Linux runs the functional checks. Compare the printed
hashes before claiming cross-platform byte identity. Workflow artifacts
do not create a GitHub Release or change repository visibility.

## Symbol regression tests

`python -m tools.check` tests the built TTFs in FreeType with and without
hinting. It compares ink at 16 horizontal origins per size, including the
distinction between ASCII hyphen-minus and the mathematical minus sign.

Run `python -m tools.check_web` with Chrome installed, or pass
`--browser /path/to/chrome`. This optional local check is required in CI.
It loads all six WOFF2 files in a temporary browser profile and compares
isolated punctuation and complete strings at 12, 13, 14, 16, 18 and 24 CSS pixels. See
`build/reports/web.json` for the browser version and failures. Distinct
rasters are a regression check, not a guarantee of human recognition.

Pushes, pull requests and manual runs build the sources from scratch. Each
runner retains its reports and successful build archive for 14 days.

## Google Fonts QA

After building, run `python -m tools.inspect_fonts /path/to/fontspector`
with Fontspector 1.9.3. It checks copies of the two families in separate
`ofl/achromat` and `ofl/achromatmono` directories. The offline Google Fonts
reports and a list of characters to discuss with the subset maintainers are
under `build/reports/`. The Windows CI job runs the same checks.

Only the reported minimum-version failure for **Version 0.120** is expected
in this EA. Other failures, fatal errors and incomplete runs fail the job.
Do not infer Google Fonts acceptance from a passing CI job. Review vendor
registration and subset routing separately. Mono has intentionally distinct
advances for the ideographic comma, thin spaces, separators and combining marks.
