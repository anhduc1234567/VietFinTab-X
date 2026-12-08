#!/usr/bin/env python
"""Run the pipeline on a random sample of table images and summarize time / tokens.

    python scripts/run_batch.py --n 30 --seed 0 --out-dir artifacts/runs/batch-30 \
        --llm gemini --llm-model gemini-2.5-flash

* Images come from --img-dir (default data/sample/tests_img, a few sample images).
* Models are loaded once; images run one after another, so per-image seconds are real latency.
* Re-running with the same --out-dir resumes: folders that already have run.json are skipped.
* A failed image is recorded in summary.json and the batch continues.
"""
import argparse, json, platform, random, statistics, sys, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vietfintab import ocr
from vietfintab.config import ROOT
from vietfintab.runner import add_common_args, check_args, process

IMG_DIR = ROOT / "data" / "sample" / "tests_img"


def stats(values):
    values = sorted(values)
    if not values:
        return None
    p90 = values[min(len(values) - 1, int(round(0.9 * (len(values) - 1))))]
    return {"n": len(values), "mean": round(statistics.mean(values), 3),
            "median": round(statistics.median(values), 3), "p90": round(p90, 3),
            "min": round(values[0], 3), "max": round(values[-1], 3)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--img-dir", default=str(IMG_DIR))
    ap.add_argument("--out-dir", required=True)
    add_common_args(ap)
    a = ap.parse_args()
    check_args(a)
    names = sorted(p for p in Path(a.img_dir).iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    random.Random(a.seed).shuffle(names)
    sample = names[: a.n]
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    failures, runs = [], []
    t_batch = time.perf_counter()
    for i, img in enumerate(sample, 1):
        d = out / img.stem
        if (d / "run.json").is_file():
            runs.append(json.loads((d / "run.json").read_text()))
            print(f"[{i}/{len(sample)}] skip (done) {img.stem}", flush=True)
            continue
        try:
            r = process(img, d, a)
            runs.append(r)
            print(f"[{i}/{len(sample)}] {img.stem}  {r['seconds']['wall_total']}s", flush=True)
        except Exception as exc:
            failures.append({"image": img.name, "error": f"{type(exc).__name__}: {exc}"})
            traceback.print_exc()
    # the first image of a fresh process also pays one-time model loading; keep it separate
    warm = [r for r in runs if "tatr_load" not in r["seconds"] and "ocr_load_and_inference" not in r["seconds"]]
    stage = lambda k, rs: [r["seconds"][k] for r in rs if k in r["seconds"]]
    keys = ["tatr_inference", "ocr_inference", "mapping_and_markdown", "llm", "wall_total"]
    usage = lambda k: [r["llm_usage"][k] for r in runs if r.get("llm_usage") and r["llm_usage"].get(k) is not None]
    summary = {
        "images_requested": len(sample), "images_ok": len(runs), "failures": failures,
        "seed": a.seed, "llm": a.llm, "llm_model": a.llm_model, "temperature": a.temperature,
        "prompt_sha256": runs[0].get("prompt_sha256") if runs else None,
        "hardware": {"platform": platform.platform(), "machine": platform.machine(),
                     "tatr_device": a.device, "ocr_device": ocr.surya_device()},
        "seconds_per_image_excluding_first_load": {k: stats(stage(k, warm)) for k in keys},
        "llm_tokens_per_image": {k: stats(usage(k)) for k in ("input_tokens", "output_tokens", "thinking_tokens", "total_tokens")},
        "llm_tokens_total": {k: sum(usage(k)) for k in ("input_tokens", "output_tokens", "thinking_tokens", "total_tokens")},
        "llm_retries_total": sum(r.get("llm_retries_used", 0) for r in runs),
        "batch_wall_seconds": round(time.perf_counter() - t_batch, 1),
        "sample": [p.stem for p in sample],
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("images_ok", "seconds_per_image_excluding_first_load", "llm_tokens_per_image", "llm_retries_total", "hardware")}, indent=2))
    if failures:
        print(f"{len(failures)} failed, see summary.json")


if __name__ == "__main__":
    main()
