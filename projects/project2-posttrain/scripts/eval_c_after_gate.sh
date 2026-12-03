#!/usr/bin/env bash
# 等 gate 结束后，补 C dev 缺失项：d1_qwen17b_lora_r16_seed44。
# 不在 gate 期间抢 GPU；batch=1 降低再次卡住概率。
set -u
PY=${PY:-/usr/local/miniconda3/envs/py312/bin/python}
ROOT=${ROOT:-/workspace/project2-posttrain}
LOG=${LOG:-/workspace/logs/project2_seeds3/C_after_gate.log}
OUT=${OUT:-/workspace/results/project2_seeds3/d1_qwen17b_lora_r16_seed44_C.json}
MARK=${MARK:-/workspace/C_AFTER_GATE_DONE}
mkdir -p "$(dirname "$LOG")"
exec >>"$LOG" 2>&1
echo "[$(date -u +%FT%TZ)] watcher start; wait for gate to exit"
while pgrep -f '[r]un_rl_gate.sh' >/dev/null 2>&1; do
  sleep 60
done
echo "[$(date -u +%FT%TZ)] gate process ended; check PASS"
GATE=${GATE_DECISION:-/workspace/outputs/rl_fix/gate_decision.json}
if [ ! -f "$GATE" ] || ! grep -q '"gate_decision": "PASS"' "$GATE"; then
  echo "[$(date -u +%FT%TZ)] gate not PASS ($GATE); skip C"
  echo "$(date -u +%FT%TZ) SKIP gate not PASS" > "$MARK"
  exit 0
fi
echo "[$(date -u +%FT%TZ)] wait 30s for GPU release"
sleep 30
cd "$ROOT" || exit 1
echo "[$(date -u +%FT%TZ)] run C eval: $OUT"
run_c() {
  local bs=$1
  timeout 7200 "$PY" src/eval_bench.py \
    --model /workspace/models/Qwen3-1.7B-Base-ms \
    --adapter /workspace/outputs/project2_seeds3/d1_qwen17b_lora_r16_seed44 \
    --data data/processed/C.jsonl \
    --out "$OUT" \
    --batch-size "$bs" --max-new-tokens 512 --verify-timeout 10
}
run_c 4
rc=$?
if [ "$rc" -ne 0 ]; then
  echo "[$(date -u +%FT%TZ)] batch4 failed rc=$rc; retry batch2"
  run_c 2
  rc=$?
fi
echo "[$(date -u +%FT%TZ)] exit=$rc out=$OUT"
if [ "$rc" -eq 0 ] && [ -s "$OUT" ]; then
  echo "$(date -u +%FT%TZ) OK" > "$MARK"
else
  echo "$(date -u +%FT%TZ) FAIL rc=$rc" > "$MARK"
fi
