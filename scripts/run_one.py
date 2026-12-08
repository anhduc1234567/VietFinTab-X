#!/usr/bin/env python
"""Run the table pipeline on ONE table image (thin wrapper; same as `python -m vietfintab run`).

    image -> TATR structure -> Surya OCR -> map text into cells -> raw.md -> [optional LLM] -> reconstructed.md

See README.md for setup and for the files written to --out-dir.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vietfintab.runner import main  # noqa: E402

if __name__ == "__main__":
    main()
