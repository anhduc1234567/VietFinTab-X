#!/bin/sh
# Overnight run. From pdf_to_md:
#     caffeinate -dimsu sh scripts/overnight.sh
# Keep the Mac plugged in and the lid open. Safe to re-run: finished images are skipped.
# Override sizes/output for a quick test:  N50=1 N1000=2 N500=1 OUT=artifacts/runs_test sh scripts/overnight.sh
cd "$(dirname "$0")/.." || exit 1
PY=.venv/bin/python
OUT=${OUT:-artifacts/runs}
N50=${N50:-50}; N1000=${N1000:-1000}; N500=${N500:-500}
LLM_MODEL=${LLM_MODEL:-gemini-2.5-flash}
mkdir -p "$OUT" artifacts/scores
LOG="$OUT/overnight.log"
step() { echo "=== $(date '+%F %T') START $1" | tee -a "$LOG"; }
done_() { echo "=== $(date '+%F %T') END   $1 (exit $2)" | tee -a "$LOG"; }

# 1) Gemini + all-CPU, same images as the first N50 of the other runs  -> LLM latency, tokens, pipeline time on CPU
step "1 batch-cpu-llm n=$N50"
TORCH_DEVICE=cpu $PY scripts/run_batch.py --n "$N50" --seed 0 --out-dir "$OUT/batch50-cpu" \
  --llm gemini --llm-model "$LLM_MODEL" >> "$LOG" 2>&1; done_ "1" $?

# 2) No LLM, TATR on CPU + Surya on MPS, the 1,000 evaluation tables -> timing at scale + reproducibility
step "2 batch-mix n=$N1000"
$PY scripts/run_batch.py --n "$N1000" --seed 0 --out-dir "$OUT/b1000-mix" >> "$LOG" 2>&1; done_ "2" $?

# 3) No LLM, everything on CPU, first N500 of the same images -> paired CPU vs MPS timing
step "3 batch-cpu n=$N500"
TORCH_DEVICE=cpu $PY scripts/run_batch.py --n "$N500" --seed 0 --out-dir "$OUT/b500-cpu" >> "$LOG" 2>&1; done_ "3" $?

# 4) Convert Markdown -> HTML and score TEDS for every run above (per-table scores kept)
step "4 score"
for r in b1000-mix b500-cpu batch50-cpu; do
  [ -d "$OUT/$r" ] || continue
  $PY scripts/md_to_html_dir.py --run-dir "$OUT/$r" --out-dir "$OUT/$r-html" >> "$LOG" 2>&1
  $PY scripts/score_teds.py --pred-dir "$OUT/$r-html" --out "artifacts/scores/teds_$r.json" >> "$LOG" 2>&1
done
if [ -d "$OUT/batch50-cpu" ]; then   # Gemini output of the 50 images, scored as well
  $PY scripts/md_to_html_dir.py --run-dir "$OUT/batch50-cpu" --out-dir "$OUT/batch50-cpu-llm-html" --md-name reconstructed.md >> "$LOG" 2>&1
  $PY scripts/score_teds.py --pred-dir "$OUT/batch50-cpu-llm-html" --out "artifacts/scores/teds_batch50-cpu-llm.json" >> "$LOG" 2>&1
fi
done_ "4" $?
echo "ALL DONE $(date '+%F %T')" | tee -a "$LOG"
