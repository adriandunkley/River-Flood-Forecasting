#!/usr/bin/env python3
"""Rerun the three analyses from local inputs and check their numeric outputs."""

import argparse
import csv
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
REQUIRED_INPUTS = (
    "melissa/raw/wmu.geojson",
    "reach_matching/wra_stations.csv",
    "rio_grande/rio_grande_alligator_church_daily.csv",
    "reach_matching/grrr_candidate_outlets.csv",
)
EXPECTED = {
    "rio_grande": (
        "rio_grande_metrics.csv",
        "rio_grande_metrics_inclusive.csv",
        "rio_grande_summary.json",
    ),
    "melissa": ("wmu_rainfall.csv", "rainfall_metrics.json"),
    "reach_matching": ("nearest_outlet_results.csv",),
}
FIGURES = {
    "rio_grande": ("rio_grande_benchmark",),
    "melissa": ("melissa_wmu_map", "melissa_wmu_timing"),
}


def read_values(path):
    with path.open(encoding="utf-8", newline="") as stream:
        if path.suffix == ".csv":
            return list(csv.reader(stream))
        return json.load(stream)


def agrees(expected, reproduced):
    if expected == reproduced:
        return True
    if type(expected) is not type(reproduced):
        return False
    if isinstance(expected, dict):
        return expected.keys() == reproduced.keys() and all(
            agrees(value, reproduced[key]) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return len(expected) == len(reproduced) and all(
            agrees(left, right) for left, right in zip(expected, reproduced)
        )
    if isinstance(expected, (float, str)):
        try:
            return math.isclose(float(expected), float(reproduced), rel_tol=1e-9, abs_tol=1e-9)
        except ValueError:
            return False
    return False


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--flow-python", default=sys.executable,
                      help="Python executable with pandas and Matplotlib")
    args.add_argument("--gis-python", default=sys.executable,
                      help="Python executable with GDAL, SciPy and Matplotlib")
    options = args.parse_args()
    missing = [path for path in REQUIRED_INPUTS if not (ROOT / path).is_file()]
    if missing:
        print("Obtain the following source files before reproducing the analysis:", file=sys.stderr)
        for path in missing:
            print(f"  analysis/{path}", file=sys.stderr)
        print("See DATA_SOURCES.md for retrieval and transcription instructions.", file=sys.stderr)
        return 2
    commands = (
        (options.flow_python, "rio_grande/benchmark_rio_grande.py"),
        (options.gis_python, "melissa/analyse.py"),
        (options.gis_python, "melissa/plot.py"),
        (sys.executable, "reach_matching/nearest_outlet.py"),
    )
    environment = dict(os.environ, MPLBACKEND="Agg")
    diffs = []
    with TemporaryDirectory(prefix="jamaica-flood-reproduction-") as tmp:
        work = Path(tmp) / "analysis"
        for folder, names in EXPECTED.items():
            shutil.copytree(ROOT / folder, work / folder,
                            ignore=shutil.ignore_patterns("__pycache__", ".grrr-cache", "source_audit"))
            for name in names:
                (work / folder / name).unlink()
        for folder, names in FIGURES.items():
            for stem in names:
                for suffix in (".pdf", ".png"):
                    (work / folder / (stem + suffix)).unlink()
        for executable, script in commands:
            subprocess.run([executable, script], cwd=work, env=environment, check=True)
        for folder, names in EXPECTED.items():
            for name in names:
                relative = Path(folder) / name
                expected, actual = ROOT / relative, work / relative
                if expected.read_bytes() == actual.read_bytes():
                    print(f"EXACT  {relative}")
                elif agrees(read_values(expected), read_values(actual)):
                    print(f"MATCH  {relative} (numeric tolerance)")
                else:
                    diffs.append(relative)
        for folder, names in FIGURES.items():
            for stem in names:
                for suffix in (".pdf", ".png"):
                    relative = Path(folder) / (stem + suffix)
                    file = work / relative
                    if file.is_file() and file.stat().st_size:
                        print(f"BUILT  {relative}")
                    else:
                        diffs.append(relative)
    if diffs:
        for relative in diffs:
            print(f"FAIL   {relative}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
