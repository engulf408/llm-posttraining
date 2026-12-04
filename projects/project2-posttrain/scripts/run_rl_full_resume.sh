#!/usr/bin/env bash
# Resume v2.3.9 full after PPO s43 hang.
# Completed: s42 all; s43 dpo. PPO s42/s43 invalid, skipped.
# Run: GRPO s43, GRPO+KL0 s43, DAPO s43; then band ledger + E once.
set -euo pipefail
GATE_DECISION=${GATE_DECISION:-/workspace/outputs/rl_fix/gate_decision.json}
GATE_VERSIONS=${GATE_VERSIONS:-/workspace/outputs/rl_fix/versions.json}
PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
DATA=$ROOT/data/processed
CFG=$ROOT/configs/server/tuning/rl_fix
OUT=${RL_FULL_OUT:-/workspace/outputs/rl_full}
LOG=${RL_FULL_LOG:-/workspace/logs/rl_full}
MODEL=${MODEL:-/workspace/models/Qwen3-0.6B-Base-ms}

mkdir -p "$OUT" "$LOG"
cd "$ROOT"
fail() { echo "[resume] ERROR: $*" >&2; exit 1; }
"$PY" "$ROOT/scripts/check_gate_contract.py" \
  --decision "$GATE_DECISION" --versions "$GATE_VERSIONS" \
  --tag "rl-v23.8" --commit "7bfe04ff98cb41e9ece507ff5e58e61488f612a8" \
  --pairs-sha-prefix "086627fa" --bband-sha-prefix "04c85336" || fail "gate contract"

run_one() {
  local method=$1 seed=$2
  local cfg train_py
  case "$method" in
    grpo) cfg="$CFG/grpo_06b_full.yaml"; train_py="src/train_grpo.py" ;;
    grpo_kl0) cfg="$CFG/grpo_06b_kl0.yaml"; train_py="src/train_grpo.py" ;;
    dapo) cfg="$CFG/dapo_06b_full.yaml"; train_py="src/train_grpo.py" ;;
    *) fail "unknown method $method" ;;
  esac
  local run_dir="$OUT/${method}_06b_full_s${seed}"
  local tmp="$OUT/.${method}_s${seed}.yaml"
  [ -f "$cfg" ] || fail "missing $cfg"
  sed -e "s#^seed:.*#seed: $seed#" -e "s#^save_dir:.*#save_dir: $run_dir#" "$cfg" > "$tmp"
  "$PY" "$train_py" --config "$tmp" 2>&1 | tee "$LOG/${method}_s${seed}_resume.log"
  rm -f "$tmp"
  echo "$method s$seed -> $run_dir"
}

for spec in "grpo 43" "grpo_kl0 43" "dapo 43"; do
  set -- $spec
  run_one "$1" "$2"
done

# Equal-token ledger: MUST use band pairs 503 (not old 2655).
if [ -f "$ROOT/scripts/equal_token_ledger.py" ]; then
  "$PY" "$ROOT/scripts/equal_token_ledger.py" --runs "$OUT" \
    --out "$LOG/equal_token_ledger_band503.json" \
    --tokenizer "$MODEL" --pairs "$DATA/dpo_pairs_06b_band.jsonl" \
    --bc-data "$DATA/bc_06b.jsonl" || fail "ledger failed"
fi

# E only once. PPO excluded (invalid); DPO/GRPO/KL0/DS/DAPO/SFT/BC evaluated.
METHODS="sft bc dpo grpo grpo_kl0 grpo_ds_control dapo" \
  bash "$ROOT/scripts/run_rl_eval.sh" --runs "$OUT" --log "$LOG/eval_resume"

echo "resume full training + E done"
