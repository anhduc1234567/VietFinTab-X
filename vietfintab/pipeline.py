"""Baseline from the sample batch script. No LLM call is made."""
import json
from pathlib import Path

from .mapping import build_cells, convert_box_to_bbox, match_text_to_cells
from .serialization import json_to_md_pretty
from .structure import table_structure_rec

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp"}


def extract_batch(input_dir, output_dir, checkpoint, device="cpu", threshold=0.6, limit=None):
    input_dir, output_dir = Path(input_dir), Path(output_dir)
    if not input_dir.is_dir():
        raise NotADirectoryError(input_dir)
    images = sorted(p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)
    if limit is not None:
        images = images[:limit]
    if not images:
        raise ValueError("No supported table images in input directory")
    if len({p.stem for p in images}) != len(images):
        raise ValueError("Duplicate image stems would collide in output")
    if output_dir.exists():
        raise FileExistsError(f"Choose a new output directory: {output_dir}")
    if not Path(checkpoint).is_file():
        raise FileNotFoundError(checkpoint)
    from vncv.ocr import extract_text
    output_dir.mkdir(parents=True)
    report = {"input_dir": str(input_dir.resolve()), "checkpoint": str(Path(checkpoint).resolve()),
              "device": device, "score_threshold": threshold, "llm_enabled": False,
              "succeeded": [], "failed": []}
    for image in images:
        try:
            objects = table_structure_rec(str(image), threshold, checkpoint, device)
            cells = build_cells([o for o in objects if o["label"] == "table row"],
                                [o for o in objects if o["label"] == "table column"],
                                [o for o in objects if o["label"] == "table spanning cell"])
            cells.sort(key=lambda c: (c["position"][0], c["position"][1]))
            folder = output_dir / image.stem
            folder.mkdir()
            def save(name, value):
                (folder / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            save("tatr_cells.json", {"cells": cells})
            items = convert_box_to_bbox(extract_text(str(image), lang="vi", return_dict=True))
            save("ocr.json", {"ocr_items": items})
            mapped = {"cells": match_text_to_cells(cells, items)}
            save("mapped_cells.json", mapped)
            (folder / "raw.md").write_text(json_to_md_pretty(mapped), encoding="utf-8")
            report["succeeded"].append(image.name)
        except Exception as exc:
            report["failed"].append({"image": image.name, "error": str(exc)})
        finally:
            (output_dir / "run.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Succeeded: {len(report['succeeded'])}; failed: {len(report['failed'])}")
    if report["failed"]:
        raise SystemExit(1)
