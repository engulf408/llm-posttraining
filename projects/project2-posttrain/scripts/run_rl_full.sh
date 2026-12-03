#!/usr/bin/env bash
# RL full 2-seed runner（v2.3 草案；未执行）。
# 规则：PPO/GRPO/DAPO 全部使用 B_band；DPO 使用 B_band pairs；E 只评一次。
set -euo pipefail
GATE_DECISION=${GATE_DECISION:-/workspace/outputs/rl_fix/gate_decision.json}
GATE_VERSIONS=${GATE_VERSIONS:-/workspace/outputs/rl_fix/versions.json}
[ -f "$GATE_DECISION" ] || { echo "missing gate decision: $GATE_DECISION" >&2; exit 1; }

PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
DATA=$ROOT/data/processed
CFG=$ROOT/configs/server/tuning/rl_fix
OUT=${RL_FULL_OUT:-/workspace/outputs/rl_full}
LOG=${RL_FULL_LOG:-/workspace/logs/rl_full}
MODEL=${MODEL:-/workspace/models/Qwen3-0.6B-Base-ms}
SEEDS=${SEEDS:-"42 43"}
METHODS=${METHODS:-"bc dpo ppo grpo grpo_kl0 grpo_ds_control dapo"}
CONTROLS="grpo_kl0 grpo_ds_control"
BC_REUSE=${BC_REUSE:-1}
BC_ADAPTER=${BC_ADAPTER:-/workspace/outputs/p3_bc_06b}

mkdir -p "$OUT" "$LOG"
cd "$ROOT"

fail() { echo "[full] ERROR: $*" >&2; exit 1; }
"$PY" "$ROOT/scripts/check_gate_contract.py" \
  --decision "$GATE_DECISION" --versions "$GATE_VERSIONS" \
  --tag "${GATE_TAG_EXPECTED:-rl-v23.8}" \
  --commit "${GATE_COMMIT_EXPECTED:-7bfe04ff98cb41e9ece507ff5e58e61488f612a8}" \
  --pairs-sha-prefix "086627fa" --bband-sha-prefix "04c85336" || fail "gate contract 不匹配：旧/错配 PASS 不允许 full"
[ -f /workspace/ALL_SEEDS3_DONE ] || fail "SFT 队列未结束"
C_EVAL=${C_EVAL:-/workspace/results/project2_seeds3/d1_qwen17b_lora_r16_seed44_C.json}
[ -s "$C_EVAL" ] || fail "C dev 缺失：先补 $C_EVAL 再 full"
[ -f "$CFG/bc_06b_full.yaml" ] || fail "缺 BC full config"
[ -f "$CFG/ppo_06b_full.yaml" ] || fail "缺 PPO full config"
[ -f "$CFG/grpo_06b_full.yaml" ] || fail "缺 GRPO full config"
[ -f "$CFG/dpo_06b_full.yaml" ] || fail "缺 DPO full config"
[ -f "$CFG/dapo_06b_full.yaml" ] || fail "缺 DAPO full config"
if [ ! -f "$DATA/bc_06b.jsonl" ]; then
  [ -f "$ROOT/scripts/build_bc_data.py" ] || fail "缺 BC 数据且无 build_bc_data.py"
  [ -f "$DATA/dpo_pairs_06b.jsonl" ] || fail "缺 DPO pairs，无法构造 BC"
  "$PY" "$ROOT/scripts/build_bc_data.py" --pairs "$DATA/dpo_pairs_06b.jsonl" --out "$DATA/bc_06b.jsonl"
fi

run_one() {
  local method=$1 seed=$2
  local cfg train_py
  case "$method" in
    bc)          cfg="$CFG/bc_06b_full.yaml"; train_py="src/train_sft.py" ;;
    dpo)         cfg="$CFG/dpo_06b_full.yaml"; train_py="src/train_dpo.py" ;;
    ppo)         cfg="$CFG/ppo_06b_full.yaml"; train_py="src/train_ppo.py" ;;
    grpo)        cfg="$CFG/grpo_06b_full.yaml"; train_py="src/train_grpo.py" ;;
    grpo_kl0)    cfg="$CFG/grpo_06b_kl0.yaml"; train_py="src/train_grpo.py" ;;
    grpo_ds_control) cfg="$CFG/grpo_06b_ds_control.yaml"; train_py="src/train_grpo.py" ;;
    dapo)        cfg="$CFG/dapo_06b_full.yaml"; train_py="src/train_grpo.py" ;;
    *)           fail "未知方法 $method" ;;
  esac
  local run_dir="$OUT/${method}_06b_full_s${seed}"
  local tmp="$OUT/.${method}_s${seed}.yaml"
  [ -f "$cfg" ] || fail "缺 $cfg"
  sed -e "s#^seed:.*#seed: $seed#" -e "s#^save_dir:.*#save_dir: $run_dir#" "$cfg" > "$tmp"
  "$PY" "$train_py" --config "$tmp" 2>&1 | tee "$LOG/${method}_s${seed}.log"
  rm -f "$tmp"
  echo "$method s$seed -> $run_dir"
}

for seed in $SEEDS; do
  for method in $METHODS; do
    if [ "$method" = "bc" ] && [ "$BC_REUSE" = "1" ]; then
      echo "BC reuse: $BC_ADAPTER（不重训）"
      continue
    fi
    if echo " $CONTROLS " | grep -q " $method " && [ "$seed" != "42" ]; then
      echo "control $method 只跑 seed42"
      continue
    fi
    run_one "$method" "$seed"
  done
done

# E 评测：只评一次，在 full 训练完成后单独执行
if [ -f "$ROOT/scripts/equal_token_ledger.py" ]; then
  "$PY" "$ROOT/scripts/equal_token_ledger.py" --runs "$OUT" --out "$LOG/equal_token_ledger.json"     --tokenizer "$MODEL" --pairs "$DATA/dpo_pairs_06b_band.jsonl" --bc-data "$DATA/bc_06b.jsonl" || true
fi
if [ -f "$ROOT/scripts/run_rl_eval.sh" ]; then
  bash "$ROOT/scripts/run_rl_eval.sh" --runs "$OUT" --log "$LOG/eval"
else
  echo "WARN: run_rl_eval.sh 不存在" >&2
fi
echo "full training done"
