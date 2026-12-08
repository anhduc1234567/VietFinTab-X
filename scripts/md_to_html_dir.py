#!/usr/bin/env python
"""Convert <run>/<stem>/<md-name> (default raw.md) to <out>/<stem>.md HTML tables.

Uses vietfintab.markdown_html.markdown_to_html (the converter used for the stored baseline HTML).
"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vietfintab import markdown_html as cv

ap = argparse.ArgumentParser()
ap.add_argument("--run-dir", required=True)
ap.add_argument("--out-dir", required=True)
ap.add_argument("--md-name", default="raw.md")
a = ap.parse_args()
out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
n = bad = 0
for d in sorted(p for p in Path(a.run_dir).iterdir() if p.is_dir()):
    f = d / a.md_name
    if not f.is_file():
        bad += 1; continue
    (out / f"{d.name}.md").write_text(cv.markdown_to_html(f.read_text(encoding="utf-8")), encoding="utf-8")
    n += 1
print(f"converted {n}, missing {bad} -> {out}")
