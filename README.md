# VietFinTab-X: table image → structured Markdown

Reference code for the VietFinTab-X paper. It turns **one cropped table image** into Markdown that keeps the table structure (merged cells included), with an optional LLM post-processing step.

```
table image ─► TATR (rows / columns / spanning cells)
            ─► Surya OCR (text lines + boxes)
            ─► content mapping (text → cell)      ─► raw.md           (baseline, no LLM)
                                                   ─► LLM reconstruction ─► reconstructed.md   (optional)
```

Everything is a small, separate module, so each stage can be swapped, inspected or timed on its own.

## Repository layout

```
vietfintab/
  config.py          paths, defaults, .env reader
  tatr.py            TATR structure model loader (cpu / cuda / mps)
  ocr.py             Surya OCR wrapper
  mapping.py         build cells from TATR output; map OCR text into cells
  serialization.py   cells → Markdown with {span=ID rs cs} / {ref=ID} markers
  html_export.py     cells → HTML (rowspan / colspan)
  llm.py             Gemini and Ollama back ends, retries
  runner.py          process(): the single-image pipeline used by every entry point
  structure.py, pipeline.py, evaluation.py, metrics.py   original baseline / TEDS code
scripts/
  run_one.py         one image  (same as: python -m vietfintab run)
  run_batch.py       random sample of images, resumable, timing + token summary
  md_to_html_dir.py  Markdown outputs → HTML (for scoring)
  score_teds.py      per-table TEDS and structure-only TEDS
  overnight.sh       the timing / scoring batch we ran (adjust sizes with env vars)
prompts/             system prompt for the LLM reconstruction step
configs/             TATR training config (see caveats)
tests/               unit tests for mapping and serialization
docs/                background notes (some in Vietnamese)
```

Only the small evaluation sample in `data/sample/` is stored in Git. `models/`, `artifacts/`, `legacy/`, `vendor/` and the rest of `data/` are **not** part of the repository (see *Data and checkpoint*).

## Quick start

Requires Python 3.11 (Surya does not run on 3.9) and [`uv`](https://docs.astral.sh/uv/) (plain `pip` also works).

```bash
git clone <this repo> && cd pdf_to_md
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements-run.txt
# table-transformer pins an old Pillow that conflicts with Surya, so install it without dependencies:
uv pip install --python .venv/bin/python --no-deps table-transformer==1.0.6
```

Put the TATR checkpoint at `models/model_39_VietFinTab.pth` (see *Data and checkpoint*). The first run downloads the Surya models from Hugging Face (about 1.3 GB, cached afterwards).

### One image, no LLM

```bash
.venv/bin/python -m vietfintab run --image path/to/table.jpg --out-dir out/demo
```

### One image, with LLM reconstruction

```bash
cp .env.example .env            # then add GEMINI_API_KEY
.venv/bin/python -m vietfintab run --image path/to/table.jpg --out-dir out/demo-llm \
  --llm gemini --llm-model gemini-2.5-flash
```

The script refuses to overwrite an existing `--out-dir`. Keys are read from the environment or `.env`, never from code.

### Many images, with timing

```bash
.venv/bin/python scripts/run_batch.py --n 50 --seed 0 --out-dir out/batch50 \
  --img-dir path/to/images [--llm gemini --llm-model gemini-2.5-flash]
```

Models load once, images run sequentially, and a failed image is recorded without stopping the batch. Re-running with the same `--out-dir` resumes. Set `TORCH_DEVICE=cpu` to force Surya onto the CPU (otherwise it picks CUDA / MPS if available); `--device` selects the TATR device.

### Score against ground truth

```bash
.venv/bin/python scripts/md_to_html_dir.py --run-dir out/batch50 --out-dir out/batch50-html
.venv/bin/python scripts/score_teds.py --pred-dir out/batch50-html --out out/teds.json
```

Ground-truth HTML is expected in `data/sample/labels_html_gt` (see `scripts/score_teds.py --help`).

## Output files

Each image gets a folder containing:

| File | Content |
|---|---|
| `tatr_cells.json` | cells from TATR (position, spans, boxes), no text |
| `ocr.json` | OCR lines: text, confidence, box |
| `mapped_cells.json` | cells with text assigned |
| `raw.md` | baseline Markdown (no LLM) |
| `reconstructed.md` | LLM output, only with `--llm` |
| `run.json` | settings, **seconds per stage**, LLM token usage, retries, prompt hash |

## Merged-cell notation

Merged cells are written once and referenced elsewhere: `{span=ID rs cs}` on the anchor cell (row/column span) and `{ref=ID}` on the cells it covers. The notation differs slightly from the symbols used in the paper's text (`{id=…}`, `@ID`) but encodes the same idea.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests
```

## Data and checkpoint

- The VietFinTab dataset, the fine-tuned TATR checkpoint (`model_39_VietFinTab.pth`, about 110 MB) and the Surya models are large and are **not stored in Git**. The release location of the dataset and checkpoint is: *[to be added at publication]*.
- `data/sample/` holds the ground-truth labels (`labels`), ground-truth HTML (`labels_html_gt`) and Markdown (`labels_md_gt`) used by the scoring scripts, plus a few test images (`tests_img`). Table images for batch runs are passed with `--img-dir`.

## Scope and known limitations

What this repository **does** reproduce: the Markdown/HTML pipeline from a cropped table image (TATR, OCR, content mapping, serialization) and the Markdown-direct LLM reconstruction, with per-stage timing and token counts.

What it **does not** contain:

- **Table detection on full pages** (PP-DocLayout) and PDF handling. Inputs are already cropped table images.
- **The operation-based LLM mode** (LLM returns edit operations that are applied to the table) reported in the paper; its code and outputs are not part of this package.
- **Paper-table scoring runs** (TEDS / GTRM aggregation for each reported row). Only the per-table TEDS scripts are provided.
- **TATR training** (`configs/tatr_training.py` is an available config, not a verified record of the final checkpoint's settings).

Things to keep in mind when comparing outputs:

- **OCR version.** `requirements-run.txt` pins `surya-ocr==0.17.0` (newer releases need a separate inference server). Its OCR output is close to, but not line-for-line identical with, the OCR files shipped with the original experiments.
- **LLM variability.** Hosted models change over time and are not deterministic; the script does not set a temperature unless `--temperature` is given, and its retry count (default 2) is a script choice.
- **Mapping is heuristic.** Text is assigned to cells by box center, then IoU, then nearest cell. It depends on OCR boxes, so split or merged OCR boxes (common in scans) lead to wrong assignments that an LLM, which sees only text and not positions, cannot recover.
- **Timing is hardware-specific.** `run.json` records the devices used; compare only runs on the same machine and devices.
- **Licenses.** Check the licenses of Surya (code and weights), TATR and the dataset before redistributing.
- The `legacy/` folder (not published) contains early experiments, some with hard-coded credentials; do not publish it as is.

Background and paper-to-code notes (partly in Vietnamese): `docs/legacy-overview-vi.md`, `docs/paper-code-map.md`.

## Citation

*[to be added]*
