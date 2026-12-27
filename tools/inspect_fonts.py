"""Stage Google Fonts family directories and gate the raw Fontspector results."""
import argparse
import json
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

from sources.family import FACES, VERSION

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build"


def inspect(executable):
    reports = OUTPUT / "reports"
    reports.mkdir(exist_ok=True)
    failures = []
    uncovered = {}
    with tempfile.TemporaryDirectory(dir=OUTPUT) as workspace:
        for family in sorted({name for name, _ in FACES}):
            prefix = family.replace(" ", "")
            directory = Path(workspace) / "ofl" / prefix.lower()
            directory.mkdir(parents=True)
            shutil.copyfile(ROOT / "OFL.txt", directory / "OFL.txt")
            names = [prefix + "-" + style + ".ttf" for name, style in FACES if name == family]
            for name in names:
                shutil.copyfile(OUTPUT / name, directory / name)
            report = reports / prefix
            # Parse only fresh reports. A failed process must not reuse a prior pass.
            temporary = directory / prefix
            args = [executable, "-p", "googlefonts", "--skip-network", "--full-lists", "-q"]
            for option, suffix in (("--json", ".json"), ("--html", ".html"), ("--ghmarkdown", ".md")):
                args.extend([option, str(temporary.with_suffix(suffix))])
            result = subprocess.run([*args, *names], cwd=directory)
            for suffix in (".json", ".html", ".md"):
                temporary.with_suffix(suffix).replace(report.with_suffix(suffix))
            data = json.loads(report.with_suffix(".json").read_bytes())
            summary = data["summary"]
            print(prefix, summary)
            if result.returncode not in (0, 1) or not summary.get("PASS") or not set(names) <= data["results"].keys():
                raise RuntimeError(f"Incomplete Fontspector run for {family}")
            expected = 0
            for filename, sections in data["results"].items():
                for checks in sections.values():
                    for check in checks:
                        for item in check["subresults"]:
                            if item.get("code") == "unreachable-subsetting":
                                uncovered[family] = sorted(set(uncovered.get(family, [])) |
                                                           set(re.findall(r"U\+[0-9A-F]{4,6}", item["message"])))
                            if item["severity"] not in {"FAIL", "FATAL", "ERROR"}:
                                continue
                            # Keep the reported failure visible; only this EA build is exempt.
                            if (VERSION == "0.120" and filename in names
                                    and check["check_id"] == "googlefonts/name/version_format"
                                    and item["severity"] == "FAIL" and item["code"] == "bad-version-strings"
                                    and '"Version 0.120"' in item["message"]):
                                expected += 1
                                print(filename, "EA version below 1.000 (expected FAIL)")
                            else:
                                failures.append((filename, check["check_id"], item["message"]))
            if (summary.get("FAIL", 0) != expected or summary.get("ERROR") or summary.get("FATAL")
                    or (result.returncode and not expected)):
                failures.append((family, "unexpected report status", summary))
    (reports / "subset-review.json").write_text(json.dumps(uncovered, indent=2), encoding="utf-8")
    if failures:
        raise SystemExit(str(failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    inspect(parser.parse_args().executable.resolve(strict=True))
