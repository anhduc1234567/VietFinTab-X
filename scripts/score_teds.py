#!/usr/bin/env python
"""Per-table TEDS (full and structure-only) for a folder of HTML predictions.

    python scripts/score_teds.py --pred-dir data/validation_workspace/raw_html --out scores_baseline.json

Pairs by file stem with data/sample/labels_html_gt; reports pairs scored and missing files.
"""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vietfintab.evaluation import collect_html_files, read_html, remove_text_from_html
from vietfintab.metrics import evaluate

ap = argparse.ArgumentParser()
ap.add_argument("--gt-dir", default=str(ROOT / "data/sample/labels_html_gt"))
ap.add_argument("--pred-dir", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
gt, pred = collect_html_files(Path(a.gt_dir)), collect_html_files(Path(a.pred_dir))
common = sorted(gt.keys() & pred.keys())
rows = {}
for i, n in enumerate(common, 1):
    g, p = read_html(gt[n]), read_html(pred[n])
    rows[n] = {"teds": evaluate(g, p), "teds_struct": evaluate(remove_text_from_html(g), remove_text_from_html(p))}
    if i % 200 == 0: print(i, "/", len(common), flush=True)
mean = lambda k: sum(r[k] for r in rows.values()) / len(rows)
summary = {"pred_dir": a.pred_dir, "pairs": len(common), "missing": len(gt.keys() - pred.keys()),
           "teds_mean": mean("teds"), "teds_struct_mean": mean("teds_struct")}
Path(a.out).write_text(json.dumps({"summary": summary, "per_table": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(summary, indent=1))
