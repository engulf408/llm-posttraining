#!/usr/bin/env bash
# E 评测 / pass@8 / PPL（v2.3 草案；未执行）。
# E 只在 full 结束后评一次；pass@8 仅 GSM8K/MATH。
set -euo pipefail
GATE_DECISION=${GATE_DECISION:-/workspace/outputs/rl_fix/gate_decision.json}
[ -f "$GATE_DECISION" ] || { echo "missing gate decision: $GATE_DECISION" >&2; exit 1; }
grep -q '"gate_decision": "PASS"' "$GATE_DECISION" || { echo "gate not PASS: $GATE_DECISION" >&2; exit 1; }
PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
VLLM_PY=${VLLM_PY:-/workspace/venv-vllm/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
DATA=$ROOT/data/processed
MODEL=${MODEL:-/workspace/models/Qwen3-0.6B-Base-ms}
RUNS=""
LOG=${RL_EVAL_LOG:-/workspace/logs/rl_eval}
BACKEND=${EVAL_BACKEND:-hf}

while [ $# -gt 0 ]; do
  case "$1" in
    --runs) RUNS="$2"; shift 2 ;;
    --log) LOG="$2"; shift 2 ;;
    *) echo "unknown $1" >&2; exit 1 ;;
  esac
done
[ -n "$RUNS" ] || { echo "need --runs" >&2; exit 1; }
for b in E_math500 E_gsmsymbolic E_livemathbench; do
  if [ ! -f "$DATA/${b}.jsonl" ]; then
    "$PY" "$ROOT/scripts/make_e_subsets.py" --data "$DATA/E.jsonl" --out-dir "$DATA" --manifest "$ROOT/data/manifests/E_subsets_manifest.json"
    break
  fi
done
E_EVAL_DONE=${E_EVAL_DONE:-/workspace/logs/rl_eval/E_EVAL_DONE}
[ ! -f "$E_EVAL_DONE" ] || { echo "E already evaluated: $E_EVAL_DONE" >&2; exit 1; }
mkdir -p "$LOG"; cd "$ROOT"

METHODS=${METHODS:-"sft bc dpo ppo grpo grpo_kl0 grpo_ds_control dapo"}
CONTROLS="grpo_kl0 grpo_ds_control"
BC_REUSE=${BC_REUSE:-1}
BC_ADAPTER=${BC_ADAPTER:-/workspace/outputs/p3_bc_06b}
SEEDS=${SEEDS:-"42 43"}
BENCHES=${BENCHES:-"E_gsm8k E_math500 E_gsmsymbolic E_livemathbench"}

for method in $METHODS; do
  for seed in $SEEDS; do
    if [ "$method" = "sft" ] && [ "$seed" != "42" ]; then
      continue
    fi
    if [ "$method" = "bc" ] && [ "$BC_REUSE" = "1" ] && [ "$seed" != "42" ]; then
      continue
    fi
    if echo " $CONTROLS " | grep -q " $method " && [ "$seed" != "42" ]; then
      continue
    fi
    if [ "$method" = "sft" ]; then
      adapter="${SFT_ADAPTER:-/workspace/outputs/a2_lora_r64}"
    elif [ "$method" = "bc" ] && [ "$BC_REUSE" = "1" ]; then
      adapter="$BC_ADAPTER"
    else
      adapter="$RUNS/${method}_06b_full_s${seed}"
      if [ "$method" = "dpo" ] && [ -d "$adapter/best" ]; then
        adapter="$adapter/best"
      fi
    fi
    [ -d "$adapter" ] || { echo "missing adapter $adapter" >&2; exit 1; }
    for b in $BENCHES; do
      out="$LOG/${method}_s${seed}_${b}.json"
      "$PY" src/eval_bench.py --model "$MODEL" --adapter "$adapter" \
        --data "$DATA/${b}.jsonl" --out "$out" \
        --batch-size 8 --max-new-tokens 512 2>&1 | tee "$LOG/${method}_s${seed}_${b}.log"
    done
    # pass@8：只 GSM8K / MATH-500
    if [ "$BACKEND" != "vllm" ]; then
      echo "WARN: pass@8 skipped (EVAL_BACKEND=$BACKEND, set vllm)" >&2
    fi
    if [ "$BACKEND" = "vllm" ] && [ -x "$VLLM_PY" ]; then
      for b in E_gsm8k E_math500; do
        "$VLLM_PY" scripts/eval_vllm.py --model "$MODEL" --adapter "$adapter" \
          --data "$DATA/${b}.jsonl" --out "$LOG/${method}_s${seed}_${b}_pass8.json" \
          --n-samples 8 --k 8 --chunk 64 --max-tokens 512 \
          2>&1 | tee "$LOG/${method}_s${seed}_${b}_pass8.log"
      done
    fi
    # PPL：F 组
    "$PY" scripts/eval_ppl.py --model "$MODEL" --adapter "$adapter" \
      --data "$DATA/F.jsonl" --out "$LOG/${method}_s${seed}_ppl.json" \
      2>&1 | tee "$LOG/${method}_s${seed}_ppl.log"
  done
done
"$PY" scripts/aggregate_v23.py --runs "$LOG" --out "$LOG/aggregate_v23.json"
for seed in $SEEDS; do
  "$PY" scripts/aggregate_primary.py --a-dir "$LOG" --b-dir "$LOG" \
    --a-prefix "dapo_s${seed}" --b-prefix "grpo_s${seed}" --out "$LOG/primary_dapo_vs_grpo_s${seed}.json"
done
"$PY" scripts/aggregate_primary.py --a-dir "$LOG" --b-dir "$LOG" \
  --a-prefix "sft_s42" --b-prefix "dapo_s42" --out "$LOG/primary_dapo_vs_sft_s42.json"
"$PY" scripts/aggregate_primary.py --a-dir "$LOG" --b-dir "$LOG" \
  --a-prefix "sft_s42" --b-prefix "grpo_s42" --out "$LOG/primary_grpo_vs_sft_s42.json"
"$PY" scripts/aggregate_primary_seeds.py --inputs "$LOG/primary_dapo_vs_grpo_s42.json" "$LOG/primary_dapo_vs_grpo_s43.json" --out "$LOG/primary_dapo_vs_grpo_2seed.json"
mkdir -p "$(dirname "$E_EVAL_DONE")"; date -u +%FT%TZ > "$E_EVAL_DONE"
echo "E eval done: $LOG"
