#!/usr/bin/env bash
# DAPO LOO 4 臂 ×1 seed（v2.3 草案；未执行）。
set -euo pipefail
GATE_DECISION=${GATE_DECISION:-/workspace/outputs/rl_fix/gate_decision.json}
[ -f "$GATE_DECISION" ] || { echo "missing gate decision: $GATE_DECISION" >&2; exit 1; }
grep -q '"gate_decision": "PASS"' "$GATE_DECISION" || { echo "gate not PASS: $GATE_DECISION" >&2; exit 1; }
PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
CFG=$ROOT/configs/server/tuning/rl_fix
OUT=${RL_LOO_OUT:-/workspace/outputs/rl_loo}
LOG=${RL_LOO_LOG:-/workspace/logs/rl_loo}
SEED=${SEED:-42}
mkdir -p "$OUT" "$LOG"; cd "$ROOT"
for arm in no_ds no_clip_high no_token_level no_overlong; do
  cfg="$CFG/dapo_06b_loo_${arm}.yaml"
  [ -f "$cfg" ] || { echo "missing $cfg" >&2; exit 1; }
  run_dir="$OUT/dapo_loo_${arm}_s${SEED}"
  tmp="$OUT/.${arm}.yaml"
  sed -e "s#^seed:.*#seed: $SEED#" -e "s#^save_dir:.*#save_dir: $run_dir#" "$cfg" > "$tmp"
  "$PY" src/train_grpo.py --config "$tmp" 2>&1 | tee "$LOG/${arm}.log"
  rm -f "$tmp"
  echo "LOO $arm -> $run_dir"
done

# LOO 评测：GSM8K / MATH-500；只诊断，不扩 LOO
MODEL=${MODEL:-/workspace/models/Qwen3-0.6B-Base-ms}
for arm in no_ds no_clip_high no_token_level no_overlong; do
  adapter="$OUT/dapo_loo_${arm}_s${SEED}"
  [ -d "$adapter" ] || { echo "missing $adapter" >&2; exit 1; }
  for b in E_gsm8k E_math500; do
    "$PY" src/eval_bench.py --model "$MODEL" --adapter "$adapter" \
      --data "$ROOT/data/processed/${b}.jsonl" --out "$LOG/loo_${arm}_${b}.json" \
      --batch-size 8 --max-new-tokens 512 2>&1 | tee "$LOG/loo_${arm}_${b}.log"
    if [ "${LOO_PASS8:-0}" = "1" ] && [ -x "${VLLM_PY:-/workspace/venv-vllm/bin/python}" ]; then
      "${VLLM_PY:-/workspace/venv-vllm/bin/python}" scripts/eval_vllm.py \
        --model "$MODEL" --adapter "$adapter" --data "$ROOT/data/processed/${b}.jsonl" \
        --out "$LOG/loo_${arm}_${b}_pass8.json" --n-samples 8 --k 8 --chunk 64 --max-tokens 512 \
        2>&1 | tee "$LOG/loo_${arm}_${b}_pass8.log"
    fi
  done
done
