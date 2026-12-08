#!/usr/bin/env python
"""Metric 1 for the content-mapping question: how often does the mapping step have to guess?

Reads, for every table folder, the OCR lines (ocr.json) and the TATR cells (tatr_cells.json) of an
existing run (default: the original stored outputs) and classifies every OCR line the way
`vietfintab.mapping.match_text_to_cells` sees it. No models, no labels, no API.

Per line:
  clean        centre falls in exactly one cell                      (rule 1, unambiguous)
  multi        centre falls in two or more cells (spanning overlap)  (rule 1, first cell wins)
  outside      centre falls in no cell, best IoU > 0                 (rule 2 decides)
  outside_zero centre falls in no cell and IoU = 0 for every cell    (first cell is taken)
Extra flags (independent of the class above):
  straddle     the line box overlaps >= 2 cells with >= --min-share of its area in each
  multi_number the line text contains >= 2 numeric tokens (candidate OCR merge of two cells)

    python scripts/mapping_ambiguity.py --out artifacts/scores/mapping_ambiguity.json
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vietfintab.mapping import compute_iou, get_center, point_in_bbox  # noqa: E402

NUM = re.compile(r"\(?-?\d[\d.,]*\)?%?")


def overlap_area(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return max(w, 0) * max(h, 0)


def classify(line_bbox, cells, min_share):
    center = get_center(line_bbox)
    inside = sum(1 for c in cells if point_in_bbox(center, c["bbox"]))
    if inside == 1:
        cls = "clean"
    elif inside > 1:
        cls = "multi"
    else:
        cls = "outside" if any(compute_iou(line_bbox, c["bbox"]) > 0 for c in cells) else "outside_zero"
    area = max((line_bbox[2] - line_bbox[0]) * (line_bbox[3] - line_bbox[1]), 1e-9)
    shares = sum(1 for c in cells if overlap_area(line_bbox, c["bbox"]) / area >= min_share)
    return cls, shares >= 2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", default=str(ROOT / "data/validation_workspace/validated"),
                    help="folder with <table>/ocr.json and <table>/tatr_cells.json (default: original stored outputs)")
    ap.add_argument("--min-share", type=float, default=0.2, help="area share per cell for 'straddle'")
    ap.add_argument("--out", required=True, help="summary JSON path (must not exist)")
    ap.add_argument("--examples-csv", default=None, help="optional CSV of flagged lines")
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        raise SystemExit(f"Choose a new output path: {out}")

    total, classes, flags = 0, Counter(), Counter()
    per_table, examples = {}, []
    for d in sorted(p for p in Path(a.run_dir).iterdir() if (p / "ocr.json").is_file()):
        cells = json.loads((d / "tatr_cells.json").read_text(encoding="utf-8"))["cells"]
        lines = json.loads((d / "ocr.json").read_text(encoding="utf-8"))["ocr_items"]
        if not cells:
            continue
        t = Counter()
        for ln in lines:
            cls, straddle = classify(ln["bbox"], cells, a.min_share)
            multi_num = len(NUM.findall(ln["text"])) >= 2
            t[cls] += 1
            t["straddle"] += straddle
            t["multi_number"] += multi_num
            if straddle or multi_num or cls == "outside_zero":
                examples.append([d.name, cls, int(straddle), int(multi_num), ln["text"], ln["bbox"]])
        n = len(lines)
        per_table[d.name] = {"lines": n, **t}
        total += n
        classes.update({k: t[k] for k in ("clean", "multi", "outside", "outside_zero")})
        flags.update({k: t[k] for k in ("straddle", "multi_number")})

    pct = lambda v: round(100 * v / total, 2) if total else None
    summary = {
        "run_dir": str(Path(a.run_dir).resolve()), "tables": len(per_table), "lines": total,
        "min_share": a.min_share,
        "class_counts": dict(classes), "class_percent": {k: pct(v) for k, v in classes.items()},
        "flag_counts": dict(flags), "flag_percent": {k: pct(v) for k, v in flags.items()},
        "ambiguous_percent_rule2_or_multi": pct(classes["multi"] + classes["outside"] + classes["outside_zero"]),
        "tables_with_any_straddle": sum(1 for v in per_table.values() if v["straddle"]),
        "tables_with_any_multi_number": sum(1 for v in per_table.values() if v["multi_number"]),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "per_table": per_table}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    if a.examples_csv:
        with open(a.examples_csv, "x", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["table", "class", "straddle", "multi_number", "text", "bbox"])
            w.writerows(examples)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
