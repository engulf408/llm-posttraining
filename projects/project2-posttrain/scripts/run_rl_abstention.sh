#!/usr/bin/env bash
# abstention 三臂：SFT / GRPO / DAPO；K12 校准 + E_business（v2.3 草案；未执行）。
set -euo pipefail
GATE_DECISION=${GATE_DECISION:-/workspace/outputs/rl_fix/gate_decision.json}
[ -f "$GATE_DECISION" ] || { echo "missing gate decision: $GATE_DECISION" >&2; exit 1; }
grep -q '"gate_decision": "PASS"' "$GATE_DECISION" || { echo "gate not PASS: $GATE_DECISION" >&2; exit 1; }
PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
DATA=$ROOT/data/processed
OUT=${RL_ABSTAIN_OUT:-/workspace/outputs/rl_abstention}
LOG=${RL_ABSTAIN_LOG:-/workspace/logs/rl_abstention}
MODEL=${MODEL:-/workspace/models/Qwen3-0.6B-Base-ms}
mkdir -p "$OUT" "$LOG"; cd "$ROOT"

# 任务：把 adapter 路径改成最终 full checkpoint
declare -A ADAPTER=(
  [sft]="${SFT_ADAPTER:-/workspace/outputs/a2_lora_r64}"
  [grpo]="${GRPO_ADAPTER:-/workspace/outputs/rl_full/grpo_06b_full_s42}"
  [dapo]="${DAPO_ADAPTER:-/workspace/outputs/rl_full/dapo_06b_full_s42}"
)

for method in sft grpo dapo; do
  adapter="${ADAPTER[$method]}"
  [ -d "$adapter" ] || { echo "missing adapter $adapter" >&2; exit 1; }
  "$PY" scripts/eval_risk_coverage.py \
    --model "$MODEL" --adapter "$adapter" \
    --calib "$DATA/K12_calib.jsonl" \
    --eval "$DATA/E_business.jsonl" \
    --k 8 --target-risk 0.05 --dump-rows \
    --out "$OUT/${method}_k12.json" 2>&1 | tee "$LOG/${method}.log"
done

# 业务 primary：DAPO vs SFT；secondary：GRPO vs SFT
"$PY" scripts/compare_coverage.py --a "$OUT/sft_k12.json" --b "$OUT/dapo_k12.json" --out "$OUT/compare_dapo_vs_sft.json" || true
"$PY" scripts/compare_coverage.py --a "$OUT/sft_k12.json" --b "$OUT/grpo_k12.json" --out "$OUT/compare_grpo_vs_sft.json" || true
