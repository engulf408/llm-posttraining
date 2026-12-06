#!/usr/bin/env bash
# Minimal 1.7B RL scale diagnostic.
# 2 arms x 100 steps, 1 seed, B_band; evaluate E_math500 only.
set -euo pipefail
GATE_DECISION=${GATE_DECISION:-/workspace/outputs/rl_fix/gate_decision.json}
[ -f "$GATE_DECISION" ] || { echo "missing gate decision: $GATE_DECISION" >&2; exit 1; }
grep -q '"gate_decision": "PASS"' "$GATE_DECISION" || { echo "gate not PASS: $GATE_DECISION" >&2; exit 1; }
PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
MODEL=${MODEL:-/workspace/models/Qwen3-1.7B-Base-ms}
SFT=${SFT_ADAPTER:-/workspace/outputs/project2_seeds3/d1_qwen17b_lora_r16_seed44}
OUT=${SCALE17B_OUT:-/workspace/outputs/rl_scale_17b}
LOG=${SCALE17B_LOG:-/workspace/logs/rl_scale17b}
DATA=$ROOT/data/processed/E_math500.jsonl
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p "$OUT" "$LOG"; cd "$ROOT"

for arm in grpo dapo; do
  cfg="$ROOT/configs/server/tuning/rl_scale17b/${arm}_17b_scale.yaml"
  [ -f "$cfg" ] || { echo "missing $cfg" >&2; exit 1; }
  echo "=== 1.7B $arm train ==="
  "$PY" src/train_grpo.py --config "$cfg" 2>&1 | tee "$LOG/${arm}_train.log"
  echo "=== 1.7B $arm eval E_math500 ==="
  "$PY" src/eval_bench.py --model "$MODEL" \
    --adapter "$OUT/${arm}_s42" \
    --data "$DATA" --out "$LOG/${arm}_E_math500.json" \
    --batch-size 4 --max-new-tokens 512 2>&1 | tee "$LOG/${arm}_eval.log"
done

echo "=== 1.7B SFT reference eval E_math500 ==="
"$PY" src/eval_bench.py --model "$MODEL" --adapter "$SFT" \
  --data "$DATA" --out "$LOG/sft17_E_math500.json" \
  --batch-size 4 --max-new-tokens 512 2>&1 | tee "$LOG/sft17_eval.log"

echo "1.7B scale diagnostic done: $LOG"
