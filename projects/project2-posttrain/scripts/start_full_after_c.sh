#!/usr/bin/env bash
# 等 C dev 补测完成后，确认 gate PASS，再启动 full。
# 不绕过 gate/full 的既有 guard；只做顺序编排。
set -u
ROOT=${ROOT:-/workspace/project2-posttrain}
LOG=${LOG:-/workspace/logs/rl_fix/full_after_c.log}
C_MARK=${C_MARK:-/workspace/C_AFTER_GATE_DONE}
C_FILE=${C_FILE:-/workspace/results/project2_seeds3/d1_qwen17b_lora_r16_seed44_C.json}
GATE=${GATE_DECISION:-/workspace/outputs/rl_fix/gate_decision.json}
mkdir -p "$(dirname "$LOG")"
exec >>"$LOG" 2>&1
echo "[$(date -u +%FT%TZ)] wait for C marker"
while [ ! -f "$C_MARK" ]; do sleep 60; done
sleep 10
if ! grep -q ' OK' "$C_MARK" || [ ! -s "$C_FILE" ]; then
  echo "[$(date -u +%FT%TZ)] C failed/missing; do not start full"
  exit 1
fi
if [ ! -f "$GATE" ] || ! grep -q '"gate_decision": "PASS"' "$GATE"; then
  echo "[$(date -u +%FT%TZ)] gate not PASS; do not start full"
  exit 1
fi
cd "$ROOT" || exit 1
echo "[$(date -u +%FT%TZ)] start full"
nohup bash scripts/run_rl_full.sh > /workspace/logs/rl_fix/full_after_c.nohup 2>&1 &
echo "[$(date -u +%FT%TZ)] full pid=$!"
