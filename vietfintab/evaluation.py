"""Evaluate paired HTML-table predictions with TEDS.

The default folders are the ground truth and prediction sets currently kept in
this repository. Files are paired by filename stem, so directory order does
not affect the result.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path




ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GT_DIR = ROOT / "data" / "sample" / "labels_html_gt"
DEFAULT_PRED_DIR = ROOT / "artifacts" / "vlm_html" / "dat_xu_ly_output"
HTML_SUFFIXES = {".md", ".html", ".htm"}


def remove_text_from_html(html: str) -> str:
    """Keep table structure while removing cell text for Structure-TEDS."""
    return re.sub(
        r"(<(td|th)\b[^>]*>).*?(</\2>)",
        r"\1\3",
        html,
        flags=re.IGNORECASE | re.DOTALL,
    )


def collect_html_files(folder: Path) -> dict[str, Path]:
    """Return HTML-like files indexed by stem, rejecting ambiguous pairs."""
    if not folder.is_dir():
        raise FileNotFoundError(f"Folder does not exist: {folder}")

    files: dict[str, Path] = {}
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.suffix.lower() not in HTML_SUFFIXES:
            continue
        if path.stem in files:
            raise ValueError(
                f"Duplicate filename stem '{path.stem}' in {folder}: "
                f"{files[path.stem].name}, {path.name}"
            )
        files[path.stem] = path
    return files


def read_html(path: Path) -> str:
    content = path.read_text(encoding="utf-8").strip()
    # table_recognition_metric's TEDS implementation selects ``body/table``.
    # The dataset stores valid table fragments, so make that required wrapper
    # explicit without altering the table itself.
    if not re.search(r"<html\b", content, flags=re.IGNORECASE):
        content = f"<html><body>{content}</body></html>"
    return content


def print_metrics(label: str, metrics: dict[str, float]) -> None:
    print(f"\n--- {label} ---")
    for key in (
        "mean",
        "median",
        "min",
        "max",
        "perfect_ratio",
        "low_score_ratio",
        "num_samples",
    ):
        value = metrics[key]
        print(f"{key:16}: {value:.6f}" if isinstance(value, float) else f"{key:16}: {value}")


def evaluate_two_sets(gt_dir: Path, pred_dir: Path) -> dict[str, object]:
    """Evaluate the intersection of a GT folder and a prediction folder."""
    gt_files = collect_html_files(gt_dir)
    pred_files = collect_html_files(pred_dir)
    common = sorted(gt_files.keys() & pred_files.keys())
    missing_predictions = sorted(gt_files.keys() - pred_files.keys())
    extra_predictions = sorted(pred_files.keys() - gt_files.keys())

    print(f"Ground-truth files : {len(gt_files)}")
    print(f"Prediction files   : {len(pred_files)}")
    print(f"Matched pairs      : {len(common)}")
    print(f"Missing predictions: {len(missing_predictions)}")
    print(f"Extra predictions  : {len(extra_predictions)}")

    if not common:
        raise ValueError("No filename stems are shared by the GT and prediction folders.")

    gt_html = [read_html(gt_files[name]) for name in common]
    pred_html = [read_html(pred_files[name]) for name in common]

    from .metrics import evaluate_all

    full_metrics = evaluate_all(gt_html, pred_html)
    structure_metrics = evaluate_all(
        [remove_text_from_html(html) for html in gt_html],
        [remove_text_from_html(html) for html in pred_html],
    )

    print_metrics("FULL TEDS", full_metrics)
    print_metrics("STRUCTURE-ONLY TEDS", structure_metrics)

    if missing_predictions:
        print("\nFirst missing prediction stems:", ", ".join(missing_predictions[:10]))
    if extra_predictions:
        print("First extra prediction stems:", ", ".join(extra_predictions[:10]))

    return {
        "full": full_metrics,
        "structure_only": structure_metrics,
        "matched_stems": common,
        "missing_prediction_stems": missing_predictions,
        "extra_prediction_stems": extra_predictions,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate two HTML-table folders with TEDS.")
    parser.add_argument("--gt-dir", type=Path, default=DEFAULT_GT_DIR, help="Ground-truth folder")
    parser.add_argument("--pred-dir", type=Path, default=DEFAULT_PRED_DIR, help="Prediction folder")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    evaluate_two_sets(args.gt_dir, args.pred_dir)
