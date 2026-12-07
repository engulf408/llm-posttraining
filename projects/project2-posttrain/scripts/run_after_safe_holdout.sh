#!/usr/bin/env bash
# After the full 204 safe-verifier DAPO holdout, run pass@k, abstention, 1.7B scale.
set -uo pipefail
ROOT=${ROOT:-/workspace/project2-posttrain}
OUT=${EXTRA_OUT:-/workspace/logs/rl_extra_eval}
PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
MODEL=${MODEL:-/workspace/models/Qwen3-0.6B-Base-ms}
declare -A ADAPTER=(
  [sft]="/workspace/outputs/a2_lora_r64"
  [grpo42]="/workspace/outputs/rl_full/grpo_06b_full_s42"
  [grpo43]="/workspace/outputs/rl_full/grpo_06b_full_s43"
  [dapo42]="/workspace/outputs/rl_full/dapo_06b_full_s42"
  [dapo43]="/workspace/outputs/rl_full/dapo_06b_full_s43"
)
cd "$ROOT"; mkdir -p "$OUT"

while pgrep -f 'band_holdout_dapo42_safe|band_holdout_dapo43_safe' >/dev/null; do sleep 60; done

echo "=== pass@k ==="
for name in sft grpo42 grpo43 dapo42 dapo43; do
  f="$OUT/passk_e_math500_${name}.json"
  [ -f "$f" ] && { echo "skip $name"; continue; }
  timeout 5400 "$PY" src/eval_passk.py --model "$MODEL" --adapter "${ADAPTER[$name]}" \
    --data data/processed/E_math500.jsonl --out "$f" \
    --limit 250 --n 8 --k 1 4 8 --batch-prompts 2 --max-new-tokens 512 --verify-timeout 5 \
    || echo "WARN: passk $name failed"
done

echo "=== abstention ==="
bash scripts/run_rl_abstention.sh || echo "WARN: abstention failed"

echo "=== 1.7B scale ==="
bash scripts/run_rl_scale17b.sh || echo "WARN: 1.7B scale failed"
echo "after-safe-holdout chain done"
