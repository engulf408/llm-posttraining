#!/usr/bin/env bash
# Final secondary chain:
# - DAPO held-out full 204 with subprocess verifier (hard timeout)
# - pass@k on E_math500 for 5 arms
# - abstention
# - 1.7B minimal scale check
# Each stage is logged; failures do not block later stages.
set -uo pipefail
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

echo "=== DAPO held-out full 204 with subprocess verifier ==="
for name in dapo42 dapo43; do
  word=${name#dapo}
  f="$OUT/band_holdout_${name}_safe.json"
  [ -f "$f" ] && { echo "skip $name"; continue; }
  timeout 2400 "$PY" src/eval_bench.py --model "$MODEL" \
    --adapter "/workspace/outputs/rl_full/dapo_06b_full_s${word}" \
    --data "$DATA/B_band_holdout.jsonl" --out "$f" \
    --batch-size 8 --max-new-tokens 512 --verify-timeout 5 --verify-subprocess \
    || echo "WARN: $name failed"
done

echo "=== pass@k E_math500 (5 arms) ==="
for name in sft grpo42 grpo43 dapo42 dapo43; do
  f="$OUT/passk_e_math500_${name}.json"
  [ -f "$f" ] && { echo "skip $name"; continue; }
  timeout 5400 "$PY" src/eval_passk.py --model "$MODEL" --adapter "${ADAPTER[$name]}" \
    --data "$DATA/E_math500.jsonl" --out "$f" \
    --limit 250 --n 8 --k 1 4 8 --batch-prompts 2 --max-new-tokens 512 --verify-timeout 5 \
    || echo "WARN: passk $name failed"
done

echo "=== abstention ==="
bash scripts/run_rl_abstention.sh || echo "WARN: abstention failed"

echo "=== 1.7B scale check ==="
bash scripts/run_rl_scale17b.sh || echo "WARN: 1.7B scale failed"

echo "final secondary chain done"
