#!/usr/bin/env python
"""Metric 2 for the content-mapping question: does the text that ends up in each cell match the ground truth?

The cell structure is the GROUND TRUTH structure (labels/*.json), so TATR errors are removed. The stored OCR
lines (ocr.json) are assigned to those cells with the unchanged `match_text_to_cells`, and the resulting
cell text is compared with the ground-truth cell text. What is measured is therefore OCR errors + mapping
errors together; they are not separated (there is no ground truth for "which OCR line belongs to which cell").

Per cell:
  exact       normalized text identical
  similarity  1 - Levenshtein(pred, gt) / max(len(pred), len(gt))   (1.0 when both empty)
Reported overall and by cell group: non-empty / empty (ground truth), merged (rowspan or colspan > 1) / single,
numeric (ground truth looks like a number) / other. Two normalizations: "strict" (strip only) and "light"
(Unicode NFC, collapse whitespace, case-fold).

    python scripts/mapping_text_accuracy.py --out artifacts/scores/mapping_text_accuracy.json
"""
import argparse
import copy
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import Levenshtein

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vietfintab.mapping import match_text_to_cells  # noqa: E402

NUMERIC = re.compile(r"^\(?-?[\d.,\s]+\)?%?$")


def strict(s):
    return s.strip()


def light(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip().casefold()


def similarity(a, b):
    if not a and not b:
        return 1.0
    return 1 - Levenshtein.distance(a, b) / max(len(a), len(b))


def groups(position, gt_text):
    rs, cs = position[2], position[3]
    g = ["all", "empty_gt" if not gt_text.strip() else "nonempty_gt", "merged" if rs > 1 or cs > 1 else "single"]
    if gt_text.strip():
        g.append("numeric" if NUMERIC.match(gt_text.strip()) and re.search(r"\d", gt_text) else "text")
    return g


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labels-dir", default=str(ROOT / "data/sample/labels"))
    ap.add_argument("--run-dir", default=str(ROOT / "data/validation_workspace/validated"),
                    help="folder with <table>/ocr.json (default: original stored outputs)")
    ap.add_argument("--out", required=True, help="summary JSON path (must not exist)")
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        raise SystemExit(f"Choose a new output path: {out}")

    acc = {n: defaultdict(lambda: [0, 0, 0.0]) for n in ("strict", "light")}   # group -> [cells, exact, sim sum]
    per_table = {}
    for lab in sorted(Path(a.labels_dir).glob("*.json")):
        ocr_path = Path(a.run_dir) / lab.stem / "ocr.json"
        if not ocr_path.is_file():
            continue
        gt_cells = json.loads(lab.read_text(encoding="utf-8"))["cells"]
        items = json.loads(ocr_path.read_text(encoding="utf-8"))["ocr_items"]
        cells = [{k: v for k, v in c.items() if k != "text"} for c in copy.deepcopy(gt_cells)]
        pred = match_text_to_cells(cells, items)
        t = {n: [0, 0.0] for n in ("strict", "light")}
        for gt, pr in zip(gt_cells, pred):
            for name, norm in (("strict", strict), ("light", light)):
                p, g = norm(pr["text"]), norm(gt["text"])
                ex, sim = int(p == g), similarity(p, g)
                for grp in groups(gt["position"], gt["text"]):
                    row = acc[name][grp]
                    row[0] += 1
                    row[1] += ex
                    row[2] += sim
                t[name][0] += ex
                t[name][1] += sim
        n = len(gt_cells)
        per_table[lab.stem] = {"cells": n, **{f"{k}_exact": round(v[0] / n, 4) for k, v in t.items()},
                               **{f"{k}_similarity": round(v[1] / n, 4) for k, v in t.items()}}

    summary = {"labels_dir": str(Path(a.labels_dir).resolve()), "run_dir": str(Path(a.run_dir).resolve()),
               "tables": len(per_table)}
    for name, table in acc.items():
        summary[name] = {g: {"cells": v[0], "exact_match": round(v[1] / v[0], 4),
                             "mean_similarity": round(v[2] / v[0], 4)} for g, v in sorted(table.items())}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "per_table": per_table}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
