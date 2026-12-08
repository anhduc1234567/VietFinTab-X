"""Single-image pipeline: image -> TATR -> Surya OCR -> cell mapping -> raw.md -> [LLM] -> reconstructed.md.

`process()` is the one function every entry point (single image, batch) calls.
"""
import argparse
import hashlib
import json
import os
import time
from pathlib import Path

from . import config, llm, ocr
from .tatr import load_tatr

config.load_dotenv()

_TATR = {}


def process(image, out, a, tatr_pipe=None):
    """Run the pipeline on one image into an existing-or-new directory `out`; return the run dict."""
    from vietfintab import structure
    from vietfintab.mapping import build_cells, match_text_to_cells
    from vietfintab.serialization import json_to_md_pretty

    out.mkdir(parents=True, exist_ok=True)

    def save(name, value):
        (out / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    run = {"image": str(Path(image).resolve()), "checkpoint": str(Path(a.checkpoint).resolve()),
           "tatr_device": a.device, "ocr_device": ocr.surya_device(), "score_threshold": a.score_threshold,
           "ocr": "surya-ocr 0.17.0", "llm": a.llm, "llm_model": a.llm_model,
           "temperature": a.temperature, "seconds": {}}
    t0 = t = time.perf_counter()

    def tick(name, since):
        run["seconds"][name] = round(time.perf_counter() - since, 3)
        return time.perf_counter()

    if tatr_pipe is None:
        if "p" not in _TATR:
            _TATR["p"] = load_tatr(a.checkpoint, a.device)
            t = tick("tatr_load", t)
        tatr_pipe = _TATR["p"]
    structure.get_model = lambda ckpt, device="cpu": tatr_pipe
    t = time.perf_counter()
    objects = structure.table_structure_rec(str(image), a.score_threshold, a.checkpoint, a.device)
    t = tick("tatr_inference", t)
    cells = build_cells([o for o in objects if o["label"] == "table row"],
                        [o for o in objects if o["label"] == "table column"],
                        [o for o in objects if o["label"] == "table spanning cell"])
    cells.sort(key=lambda c: (c["position"][0], c["position"][1]))
    save("tatr_cells.json", {"cells": cells})

    first_ocr = not ocr.is_loaded()
    items = ocr.run_surya(str(image))
    t = tick("ocr_load_and_inference" if first_ocr else "ocr_inference", t)
    save("ocr.json", {"ocr_items": items})

    mapped = {"cells": match_text_to_cells(cells, items)}
    save("mapped_cells.json", mapped)
    raw_md = json_to_md_pretty(mapped)
    (out / "raw.md").write_text(raw_md, encoding="utf-8")
    t = tick("mapping_and_markdown", t)

    if a.llm != "none":
        system = Path(a.prompt_file).read_text(encoding="utf-8")
        run["prompt_file"] = str(Path(a.prompt_file).resolve())
        run["prompt_sha256"] = hashlib.sha256(system.encode()).hexdigest()
        call = llm.call_gemini if a.llm == "gemini" else llm.call_ollama
        text, usage, attempt = llm.with_retries(
            lambda: call(a.llm_model, system, config.USER_PREFIX + raw_md, a.temperature), a.retries)
        (out / "reconstructed.md").write_text(text, encoding="utf-8")
        run["llm_usage"], run["llm_retries_used"] = usage, attempt
        t = tick("llm", t)

    run["seconds"]["wall_total"] = round(time.perf_counter() - t0, 3)
    save("run.json", run)
    return run


def add_common_args(ap):
    ap.add_argument("--checkpoint", default=str(config.DEFAULT_CKPT))
    ap.add_argument("--device", default="cpu", help="device for TATR (cpu | cuda | mps)")
    ap.add_argument("--score-threshold", type=float, default=0.6)
    ap.add_argument("--llm", choices=["none", "gemini", "ollama"], default="none")
    ap.add_argument("--llm-model", default=None, help="e.g. gemini-2.5-flash or gpt-oss:120b-cloud")
    ap.add_argument("--temperature", type=float, default=None)
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--prompt-file", default=str(config.PROMPT_SYSTEM))


def check_args(a):
    if not Path(a.checkpoint).is_file():
        raise SystemExit(f"Checkpoint not found: {a.checkpoint}")
    if a.llm != "none" and not a.llm_model:
        raise SystemExit("--llm-model is required with --llm")
    if a.llm == "gemini" and not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        raise SystemExit("Set GEMINI_API_KEY or GOOGLE_API_KEY in pdf_to_md/.env (nothing was run).")
    if a.llm == "ollama" and not os.environ.get("OLLAMA_API_KEY"):
        raise SystemExit("Set OLLAMA_API_KEY in the environment (nothing was run).")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", required=True)
    ap.add_argument("--out-dir", required=True)
    add_common_args(ap)
    a = ap.parse_args(argv)
    image, out = Path(a.image), Path(a.out_dir)
    if not image.is_file():
        raise SystemExit(f"Image not found: {image}")
    if out.exists():
        raise SystemExit(f"Choose a new output directory: {out}")
    check_args(a)
    run = process(image, out, a)
    print(f"raw.md      -> {out / 'raw.md'}")
    if a.llm != "none":
        print(f"reconstructed.md -> {out / 'reconstructed.md'}")
    print(json.dumps(run["seconds"], indent=2))

