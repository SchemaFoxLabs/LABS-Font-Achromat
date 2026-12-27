"""Check the built WOFF2s with the runner's Chrome, without a web server."""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from sources.family import FACES
from tools.check import BUILD


def check(browser):
    # Load font bytes directly. The only HTML executed is this repository's test.
    fonts = {}
    for family, style in FACES:
        name = family.replace(" ", "") + "-" + style
        data = (BUILD / (name + ".woff2")).read_bytes()
        fonts[name] = base64.b64encode(data).decode("ascii")
    template = Path(__file__).with_name("symbols.html").read_text(encoding="utf-8")
    with TemporaryDirectory() as directory:
        page = Path(directory) / "proof.html"
        page.write_text(template.replace("/*FONTS*/ {}", json.dumps(fonts)), encoding="utf-8")
        result = subprocess.run([
            browser, "--headless", "--no-first-run", "--disable-background-networking",
            "--user-data-dir=" + str(page.parent / "profile"), "--dump-dom",
            "--virtual-time-budget=15000", page.as_uri()
        ], stdout=subprocess.PIPE, check=True, timeout=90)
    match = re.search(rb'<pre id="result">([^<]+)</pre>', result.stdout)
    if not match:
        raise RuntimeError("Chrome did not finish the symbol test")
    report = json.loads(match.group(1))
    reports = BUILD / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "web.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if set(report["loaded"]) != set(fonts) or not report["comparisons"] or report["errors"]:
        raise RuntimeError(report)
    print(report["browser"], report["comparisons"], "symbol comparisons passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", default=shutil.which("google-chrome") or
                        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"))
    check(parser.parse_args().browser)
