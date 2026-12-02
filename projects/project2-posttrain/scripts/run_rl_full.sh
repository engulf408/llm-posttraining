#!/usr/bin/env bash
# RL full 2-seed runner（v2.3 草案；未执行）。
# 规则：PPO/GRPO/DAPO 全部使用 B_band；DPO 使用 B pairs；E 只评一次。
set -euo pipefail

PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
DATA=$ROOT/data/processed
CFG=$ROOT/configs/server/tuning/rl_fix
OUT=${RL_FULL_OUT:-/workspace/outputs/rl_full}
LOG=${RL_FULL_LOG:-/workspace/logs/rl_full}
SEEDS=${SEEDS:-"42 43"}
METHODS=${METHODS:-"dpo ppo grpo dapo"}

mkdir -p "$OUT" "$LOG"
cd "$ROOT"

fail() { echo "[full] ERROR: $*" >&2; exit 1; }
[ -f /workspace/ALL_SEEDS3_DONE ] || fail "SFT 队列未结束"
[ -f "$CFG/ppo_06b_full.yaml" ] || fail "缺 PPO full config"
[ -f "$CFG/grpo_06b_full.yaml" ] || fail "缺 GRPO full config"
[ -f "$CFG/dpo_06b_full.yaml" ] || fail "缺 DPO full config"
[ -f "$CFG/dapo_06b_full.yaml" ] || fail "缺 DAPO full config"

run_one() {
  local method=$1 seed=$2
  local cfg="$CFG/${method}_06b_full.yaml"
  local run_dir="$OUT/${method}_06b_full_s${seed}"
  local tmp="$OUT/.${method}_s${seed}.yaml"
  [ -f "$cfg" ] || fail "缺 $cfg"
  sed -e "s#^seed:.*#seed: $seed#" -e "s#^save_dir:.*#save_dir: $run_dir#" "$cfg" > "$tmp"
  local train_py="src/train_${method}.py"
  [ "$method" = "dapo" ] && train_py="src/train_grpo.py"
  "$PY" "$train_py" --config "$tmp" 2>&1 | tee "$LOG/${method}_s${seed}.log"
  rm -f "$tmp"
  echo "$method s$seed -> $run_dir"
}

for seed in $SEEDS; do
  for method in $METHODS; do
    run_one "$method" "$seed"
  done
done

# E 评测：只评一次，在 full 训练完成后单独执行（见 run_rl_eval.sh 草案）
echo "full training done; run E evaluation separately"
