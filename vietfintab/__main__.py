"""Explicit local entry points; importing this module does not load models."""
import argparse
import json
from pathlib import Path


def write_new(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(content)


def main():
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "run":   # image -> raw.md [-> reconstructed.md]; own argparse
        from .runner import main as run_main
        return run_main(sys.argv[2:])
    parser = argparse.ArgumentParser(description="VietFinTab extraction and conversion")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run", help="Full pipeline on one table image (see `python -m vietfintab run --help`)")
    convert = commands.add_parser("convert", help="Convert cell JSON to Markdown or HTML")
    convert.add_argument("--input", type=Path, required=True)
    convert.add_argument("--output", type=Path, required=True)
    convert.add_argument("--format", choices=["markdown", "html"], required=True)
    batch = commands.add_parser("extract", help="TATR + vncv OCR baseline on table crops")
    batch.add_argument("--input-dir", type=Path, required=True)
    batch.add_argument("--output-dir", type=Path, required=True)
    batch.add_argument("--checkpoint", type=Path, default=Path(__file__).resolve().parents[1] / "models/model_39_VietFinTab.pth")
    batch.add_argument("--device", default="cpu")
    batch.add_argument("--score-threshold", type=float, default=0.6)
    batch.add_argument("--limit", type=int)
    evaluate = commands.add_parser("evaluate", help="Paired HTML Full/Structure TEDS")
    evaluate.add_argument("--gt-dir", type=Path, required=True)
    evaluate.add_argument("--pred-dir", type=Path, required=True)
    evaluate.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "convert":
        from .serialization import json_to_md_pretty
        from .html_export import json_to_html
        data = json.loads(args.input.read_text(encoding="utf-8"))
        if not data.get("cells"):
            parser.error("Input must contain a nonempty cells list")
        result = json_to_md_pretty(data) if args.format == "markdown" else json_to_html(data)
        write_new(args.output, result)
    elif args.command == "extract":
        if args.limit is not None and args.limit <= 0:
            parser.error("--limit must be positive")
        from .pipeline import extract_batch
        extract_batch(args.input_dir, args.output_dir, args.checkpoint,
                      args.device, args.score_threshold, args.limit)
    else:
        if args.report.exists():
            parser.error("Report already exists; choose a new output path")
        from .evaluation import evaluate_two_sets
        result = evaluate_two_sets(args.gt_dir, args.pred_dir)
        result.update(gt_dir=str(args.gt_dir.resolve()), pred_dir=str(args.pred_dir.resolve()))
        write_new(args.report, json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
