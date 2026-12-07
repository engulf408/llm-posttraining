#!/usr/bin/env bash
# RL 修复 gate：preflight -> N1 band -> A2 baseline -> DPO -> GRPO -> PPO -> DAPO。
# 必须在 SFT 3-seed 队列结束（ALL_SEEDS3_DONE）后执行。
set -euo pipefail
GATE_TAG=${GATE_TAG:-rl-v23.8}
GATE_COMMIT=${GATE_COMMIT:-7bfe04ff98cb41e9ece507ff5e58e61488f612a8}

PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
DATA=$ROOT/data/processed
PAIRS=${DPO_PAIRS:-$DATA/dpo_pairs_06b_band.jsonl}
ADAPTER=${SFT_ADAPTER:-/workspace/outputs/a2_lora_r64}
OUT=${RL_GATE_OUT:-/workspace/outputs/rl_fix}
LOG=${RL_GATE_LOG:-/workspace/logs/rl_fix}
BAND_LIMIT=${BAND_LIMIT:-1000}
MIN_BAND=${MIN_BAND:-300}
BAND_REBUILD=${BAND_REBUILD:-1}

cd "$ROOT"
mkdir -p "$OUT" "$LOG"

# 兼容旧数据根：把 DPO pairs 复制到统一位置
if [ ! -f "$PAIRS" ] && [ -f /workspace/data/processed/dpo_pairs_06b.jsonl ]; then
  cp /workspace/data/processed/dpo_pairs_06b.jsonl "$PAIRS"
fi

fail() { echo "[preflight] ERROR: $*" >&2; exit 1; }

echo "=== preflight ==="
[ -f /workspace/ALL_SEEDS3_DONE ] || fail "SFT 3-seed 未完成：缺少 /workspace/ALL_SEEDS3_DONE"
if pgrep -f 'run_all_seeds3|run_seeds3_server|post_eval_a6' >/dev/null 2>&1; then
  fail "SFT 队列/后置评测仍在运行；不要抢 GPU"
fi
[ -f "$DATA/A.jsonl" ] || fail "缺少 $DATA/A.jsonl"
[ -f "$DATA/B.jsonl" ] || fail "缺少 $DATA/B.jsonl"
[ -f "$DATA/D.jsonl" ] || fail "缺少 $DATA/D.jsonl"
[ -f "$DATA/D1.jsonl" ] || fail "缺少 $DATA/D1.jsonl（RL 选型/早停）"
[ -f "$DATA/D2.jsonl" ] || fail "缺少 $DATA/D2.jsonl（abstention 校准）"
[ -f configs/server/tuning/rl_fix/dapo_06b_gate.yaml ] || fail "缺少 DAPO gate config"
[ -f "$PAIRS" ] || fail "缺少 DPO pairs: $PAIRS"
[ -d "$ADAPTER" ] || fail "缺少 SFT adapter: $ADAPTER"
[ -f "$ADAPTER/adapter_model.safetensors" ] || fail "adapter_model 不存在: $ADAPTER"
[ -f "$ROOT/configs/server/tuning/rl_fix/dpo_06b_gate.yaml" ] || fail "缺少 DPO gate config"

echo "PY=$PY"
echo "ROOT=$ROOT"
echo "PAIRS=$PAIRS"
echo "ADAPTER=$ADAPTER"
echo "BAND_LIMIT=$BAND_LIMIT MIN_BAND=$MIN_BAND BAND_REBUILD=$BAND_REBUILD"

cat > "$OUT/versions.json" <<EOF
{
  "date": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "git_commit": "${GATE_COMMIT:-unknown}",
  "git_tag": "${GATE_TAG:-unknown}",
  "git_dirty": "$(git status --porcelain 2>/dev/null | wc -l)",
  "model": "/workspace/models/Qwen3-0.6B-Base-ms",
  "tokenizer": "/workspace/models/Qwen3-0.6B-Base-ms",
  "sft_adapter": "$ADAPTER",
  "adapter_sha256": "$(sha256sum "$ADAPTER/adapter_model.safetensors" 2>/dev/null | cut -d' ' -f1 || echo missing)",
  "pairs": "$PAIRS",
  "pairs_sha256": "$(sha256sum "$PAIRS" 2>/dev/null | cut -d' ' -f1 || echo missing)",
  "data_sha256": {
    "D1": "$(sha256sum "$DATA/D1.jsonl" 2>/dev/null | cut -d' ' -f1 || echo missing)",
    "D2": "$(sha256sum "$DATA/D2.jsonl" 2>/dev/null | cut -d' ' -f1 || echo missing)",
    "B_band": "$(sha256sum "$DATA/B_band.jsonl" 2>/dev/null | cut -d' ' -f1 || echo missing)"
  },
  "config_sha256": "$(sha256sum configs/server/tuning/rl_fix/*.yaml 2>/dev/null | sha256sum | cut -d' ' -f1 || echo missing)",
  "data_root": "$DATA",
  "gate_configs": "configs/server/tuning/rl_fix"
}
EOF
"$PY" scripts/fill_gate_versions.py --versions "$OUT/versions.json" --manifest "$ROOT/reports/evidence/VERSIONS_MANIFEST.json" || fail "fill_gate_versions failed"
echo "=== [1/6] build/validate GRPO band ==="
if [ "$BAND_REBUILD" = "1" ]; then
  rm -f "$DATA/B_band.jsonl" "$OUT/band_stats.json"
fi
if [ ! -s "$DATA/B_band.jsonl" ]; then
  "$PY" scripts/build_grpo_band.py \
    --model /workspace/models/Qwen3-0.6B-Base-ms \
    --adapter "$ADAPTER" \
    --data "$DATA/B.jsonl" \
    --out "$DATA/B_band.jsonl" \
    --stats "$OUT/band_stats.json" \
    --n1 8 --lo 0.2 --hi 0.8 --limit "$BAND_LIMIT" \
    --batch-prompts 4 --max-new-tokens 512 \
    2>&1 | tee "$LOG/band.log"
fi
KEPT=$(wc -l < "$DATA/B_band.jsonl")
[ "$KEPT" -ge "$MIN_BAND" ] || fail "B_band kept=$KEPT < $MIN_BAND；提高 BAND_LIMIT 或检查 adapter"

# 校验 band 和 zero-var：从 B_band 的 pass_rate 直接算
"$PY" - "$DATA/B_band.jsonl" "$MIN_BAND" <<'PY'
import json
import sys
path, min_band = sys.argv[1], int(sys.argv[2])
rows = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
rates = [float(r["pass_rate"]) for r in rows]
if len(rows) < min_band:
    raise SystemExit(f"kept={len(rows)} < {min_band}")
if min(rates) < 0.2 or max(rates) > 0.8:
    raise SystemExit(f"pass_rate band out of range: min={min(rates)} max={max(rates)}")
zero = sum(1 for r in rates if r <= 0.0 or r >= 1.0) / max(1, len(rates))
if zero >= 0.2:
    raise SystemExit(f"zero-var ratio too high: {zero:.3f}")
print(f"band ok: kept={len(rows)} zero_var={zero:.3f} min={min(rates)} max={max(rates)}")
PY

"$PY" scripts/make_band_manifest.py \
  --band "$DATA/B_band.jsonl" \
  --out "$DATA/manifests/B_band_manifest.json" \
  --stats "$OUT/band_stats.json" \
  --model /workspace/models/Qwen3-0.6B-Base-ms \
  --adapter "$ADAPTER" --limit "$BAND_LIMIT" --seed 42 \
  || fail "B_band manifest 生成失败"

echo "=== [2/6] A2 SFT D-baseline ==="
if [ ! -f "$OUT/a2_sft_D.json" ]; then
  "$PY" src/eval_bench.py \
    --model /workspace/models/Qwen3-0.6B-Base-ms \
    --adapter "$ADAPTER" \
    --data "$DATA/D1.jsonl" \
    --out "$OUT/a2_sft_D.json" \
    --batch-size 8 --max-new-tokens 512 \
    2>&1 | tee "$LOG/a2_sft_D.log"
fi
"$PY" - "$OUT/a2_sft_D.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1], encoding="utf-8"))
print(f"A2 SFT D pass@1={r['pass@1']:.4f} n={r['n']} format={r.get('format_rate')}")
PY

echo "=== [3/6] DPO gate (100 steps, replay + dev early stop) ==="
"$PY" src/train_dpo.py \
  --config configs/server/tuning/rl_fix/dpo_06b_gate.yaml \
  2>&1 | tee "$LOG/dpo_gate.log"

DPO_CKPT="$OUT/dpo_06b_gate/best"
[ -d "$DPO_CKPT" ] || DPO_CKPT="$OUT/dpo_06b_gate"
echo "DPO eval checkpoint: $DPO_CKPT"
"$PY" src/eval_bench.py \
  --model /workspace/models/Qwen3-0.6B-Base-ms \
  --adapter "$DPO_CKPT" \
  --data "$DATA/D1.jsonl" \
  --out "$OUT/dpo_best_D.json" \
  --batch-size 8 --max-new-tokens 512 \
  2>&1 | tee "$LOG/dpo_best_D.log"

echo "=== [4/6] GRPO gate (40 steps, eval rollout + band) ==="
"$PY" src/train_grpo.py \
  --config configs/server/tuning/rl_fix/grpo_06b_gate.yaml \
  2>&1 | tee "$LOG/grpo_gate.log"
"$PY" src/eval_bench.py \
  --model /workspace/models/Qwen3-0.6B-Base-ms \
  --adapter "$OUT/grpo_06b_gate" \
  --data "$DATA/D1.jsonl" \
  --out "$OUT/grpo_D.json" \
  --batch-size 8 --max-new-tokens 512 \
  2>&1 | tee "$LOG/grpo_D.log"

echo "=== [5/6] PPO gate (40 steps, G=4 + ref/KL) ==="
"$PY" src/train_ppo.py \
  --config configs/server/tuning/rl_fix/ppo_06b_gate.yaml \
  2>&1 | tee "$LOG/ppo_gate.log"
"$PY" src/eval_bench.py \
  --model /workspace/models/Qwen3-0.6B-Base-ms \
  --adapter "$OUT/ppo_06b_gate" \
  --data "$DATA/D1.jsonl" \
  --out "$OUT/ppo_D.json" \
  --batch-size 8 --max-new-tokens 512 \
  2>&1 | tee "$LOG/ppo_D.log"

echo "=== [6/6] DAPO full gate (40–50 steps, DS fill + token-level + overlong + KL=0) ==="
"$PY" src/train_grpo.py \
  --config configs/server/tuning/rl_fix/dapo_06b_gate.yaml \
  2>&1 | tee "$LOG/dapo_gate.log"
"$PY" src/eval_bench.py \
  --model /workspace/models/Qwen3-0.6B-Base-ms \
  --adapter "$OUT/dapo_06b_gate" \
  --data "$DATA/D1.jsonl" \
  --out "$OUT/dapo_D.json" \
  --batch-size 8 --max-new-tokens 512 \
  2>&1 | tee "$LOG/dapo_D.log"

echo "=== gate summary ==="
"$PY" scripts/make_gate_summary.py --runs "$OUT" --out "$OUT/gate_summary.json"
if ! "$PY" scripts/check_gate.py --summary "$OUT/gate_summary.json" --out "$OUT/gate_decision.json"; then
  "$PY" scripts/collect_gate_artifacts.py --runs "$OUT" --reports "$ROOT/reports/evidence/gate" --index "$ROOT/results/runs/runs_index.json" --band-manifest "$DATA/manifests/B_band_manifest.json" || true
  fail "gate 判据未通过；见 $OUT/gate_decision.json"
fi
"$PY" scripts/collect_gate_artifacts.py --runs "$OUT" --reports "$ROOT/reports/evidence/gate" --index "$ROOT/results/runs/runs_index.json" --band-manifest "$DATA/manifests/B_band_manifest.json" || fail "gate artifact collect failed"
echo "=== gate artifacts ==="
ls -lh "$OUT"
echo "baseline: $OUT/a2_sft_D.json"
echo "DPO:      $OUT/dpo_06b_gate/train_record.json (best=$OUT/dpo_06b_gate/best)"
echo "GRPO:     $OUT/grpo_06b_gate/train_record.json"
echo "PPO:      $OUT/ppo_06b_gate/train_record.json"
echo "DAPO:     $OUT/dapo_06b_gate/train_record.json"
