#!/usr/bin/env bash
# DAPO LOO 4 臂 ×1 seed（v2.3 草案；未执行）。
set -euo pipefail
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
