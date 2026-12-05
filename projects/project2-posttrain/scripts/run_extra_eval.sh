#!/usr/bin/env bash
# Post-full secondary diagnostics:
#   1) B_band held-out filter + eval (SFT/GRPO/DAPO)
#   2) pass@k on E_math500 (SFT/GRPO/DAPO, n=8)
# Runs only after LOO + abstention chain finishes.
set -euo pipefail
PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
MODEL=${MODEL:-/workspace/models/Qwen3-0.6B-Base-ms}
OUT=${EXTRA_OUT:-/workspace/logs/rl_extra_eval}
DATA=$ROOT/data/processed
SFT=/workspace/outputs/a2_lora_r64
GRPO42=/workspace/outputs/rl_full/grpo_06b_full_s42
GRPO43=/workspace/outputs/rl_full/grpo_06b_full_s43
DAPO42=/workspace/outputs/rl_full/dapo_06b_full_s42
DAPO43=/workspace/outputs/rl_full/dapo_06b_full_s43
mkdir -p "$OUT"
cd "$ROOT"

echo "=== [1/2] build held-out B_band-like set ==="
$PY scripts/build_grpo_band.py \
  --model "$MODEL" --adapter "$SFT" \
  --data "$DATA/B_holdout_candidates.jsonl" \
  --out "$DATA/B_band_holdout.jsonl" \
  --stats "$OUT/band_holdout_stats.json" \
  --n1 8 --lo 0.2 --hi 0.8 --limit 800 \
  --batch-prompts 4 --max-new-tokens 512

echo "=== [1/2] eval held-out B_band ==="
for spec in "sft|$SFT" "grpo42|$GRPO42" "grpo43|$GRPO43" "dapo42|$DAPO42" "dapo43|$DAPO43"; do
  name=${spec%%|*}; adapter=${spec#*|}
  $PY src/eval_bench.py --model "$MODEL" --adapter "$adapter" \
    --data "$DATA/B_band_holdout.jsonl" \
    --out "$OUT/band_holdout_${name}.json" \
    --batch-size 8 --max-new-tokens 512
done

echo "=== [2/2] pass@k on E_math500 ==="
for spec in "sft|$SFT" "grpo42|$GRPO42" "grpo43|$GRPO43" "dapo42|$DAPO42" "dapo43|$DAPO43"; do
  name=${spec%%|*}; adapter=${spec#*|}
  $PY src/eval_passk.py --model "$MODEL" --adapter "$adapter" \
    --data "$DATA/E_math500.jsonl" \
    --out "$OUT/passk_e_math500_${name}.json" \
    --n 8 --k 1 4 8 --batch-prompts 2 --max-new-tokens 512
done

echo "extra eval done: $OUT"
