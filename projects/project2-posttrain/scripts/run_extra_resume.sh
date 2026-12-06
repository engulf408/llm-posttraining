#!/usr/bin/env bash
# Resume post-full secondary evaluations after the DAPO holdout hang.
# Skips existing SFT/GRPO holdout JSONs; reruns DAPO42/43, then pass@k.
set -euo pipefail
PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
MODEL=${MODEL:-/workspace/models/Qwen3-0.6B-Base-ms}
OUT=${EXTRA_OUT:-/workspace/logs/rl_extra_eval}
DATA=$ROOT/data/processed
mkdir -p "$OUT"; cd "$ROOT"

declare -A ADAPTER=(
  [sft]="/workspace/outputs/a2_lora_r64"
  [grpo42]="/workspace/outputs/rl_full/grpo_06b_full_s42"
  [grpo43]="/workspace/outputs/rl_full/grpo_06b_full_s43"
  [dapo42]="/workspace/outputs/rl_full/dapo_06b_full_s42"
  [dapo43]="/workspace/outputs/rl_full/dapo_06b_full_s43"
)

echo "=== resume DAPO held-out ==="
for name in dapo42 dapo43; do
  f="$OUT/band_holdout_${name}.json"
  if [ -f "$f" ]; then echo "skip $name"; continue; fi
  if ! timeout 1800 "$PY" src/eval_bench.py --model "$MODEL" --adapter "${ADAPTER[$name]}" \
      --data "$DATA/B_band_holdout.jsonl" --out "$f" \
      --batch-size 8 --max-new-tokens 512 --verify-timeout 5; then
    echo "WARN: $name timeout/fail; leaving missing"
  fi
done

echo "=== pass@k (all arms) ==="
for name in sft grpo42 grpo43 dapo42 dapo43; do
  f="$OUT/passk_e_math500_${name}.json"
  if [ -f "$f" ]; then echo "skip $name"; continue; fi
  if ! timeout 7200 "$PY" src/eval_passk.py --model "$MODEL" --adapter "${ADAPTER[$name]}" \
      --data "$DATA/E_math500.jsonl" --out "$f" \
      --n 8 --k 1 4 8 --batch-prompts 2 --max-new-tokens 512; then
    echo "WARN: passk $name timeout/fail; leaving missing"
  fi
done

echo "resume extra eval done: $OUT"
