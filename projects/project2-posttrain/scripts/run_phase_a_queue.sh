#!/usr/bin/env bash
# P1 Phase A 训练+selection 评测串行队列；A2 已由手动启动，本脚本等 A2 结束后继续 A3..D1。
set -u
source /usr/local/miniconda3/bin/activate py312
cd /workspace/project2-posttrain || exit 1
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p /workspace/logs /workspace/results /workspace/outputs

log() { echo "$(date -u +%FT%TZ) $*" | tee -a /workspace/logs/phase_a_queue.log; }

wait_a2() {
  while pgrep -f "train_sft.py --config configs/server/phase_a/a2_lora_r64.yaml" >/dev/null; do sleep 20; done
  if [ ! -f /workspace/outputs/a2_lora_r64/train_record.json ]; then
    log "A2 missing train_record; abort queue"; exit 2
  fi
  log "A2 done"
}

run_arm() {
  name="$1"; cfg="$2"
  log "START train $name"
  python src/train_sft.py --config "$cfg" > "/workspace/logs/${name}.log" 2>&1
  rc=$?
  if [ $rc -ne 0 ] || [ ! -f "/workspace/outputs/${name}/train_record.json" ]; then
    log "FAIL train $name rc=$rc"; exit 3
  fi
  log "DONE train $name"
  python src/eval_bench.py --model /workspace/models/Qwen3-0.6B-Base-ms \
    --adapter "/workspace/outputs/${name}" --data data/processed/C.jsonl \
    --out "/workspace/results/eval_${name}_C.json" --batch-size 8 --max-new-tokens 512 --limit 300 \
    > "/workspace/logs/eval_${name}_C.log" 2>&1
  rc=$?
  if [ $rc -ne 0 ]; then log "FAIL eval $name rc=$rc"; exit 4; fi
  log "DONE eval $name"
}

wait_a2
# A2 已在跑，补 A2 的 C 评测
python src/eval_bench.py --model /workspace/models/Qwen3-0.6B-Base-ms \
  --adapter /workspace/outputs/a2_lora_r64 --data data/processed/C.jsonl \
  --out /workspace/results/eval_a2_lora_r64_C.json --batch-size 8 --max-new-tokens 512 --limit 300 \
  > /workspace/logs/eval_a2_lora_r64_C.log 2>&1 || { log "FAIL eval A2"; exit 4; }
log "DONE eval a2_lora_r64"

run_arm a3_dora_r16 configs/server/phase_a/a3_dora_r16.yaml
run_arm a4_qlora_r16 configs/server/phase_a/a4_qlora_r16.yaml
run_arm a6_gsm8k_lora_r16 configs/server/phase_a/a6_gsm8k_lora_r16.yaml
run_arm a6p_ot3_lora_r16 configs/server/phase_a/a6p_ot3_lora_r16.yaml

# D1 1.7B：训练用 1.7B，评测也用 1.7B
log "START train d1_qwen17b_lora_r16"
python src/train_sft.py --config configs/server/phase_a/d1_qwen17b_lora_r16.yaml > /workspace/logs/d1_qwen17b_lora_r16.log 2>&1
rc=$?
if [ $rc -ne 0 ] || [ ! -f /workspace/outputs/d1_qwen17b_lora_r16/train_record.json ]; then
  log "FAIL train D1 rc=$rc"; exit 3
fi
log "DONE train D1"
python src/eval_bench.py --model /workspace/models/Qwen3-1.7B-Base-ms \
  --adapter /workspace/outputs/d1_qwen17b_lora_r16 --data data/processed/C.jsonl \
  --out /workspace/results/eval_d1_qwen17b_lora_r16_C.json --batch-size 4 --max-new-tokens 512 --limit 300 \
  > /workspace/logs/eval_d1_qwen17b_lora_r16_C.log 2>&1
if [ $? -ne 0 ]; then log "FAIL eval D1"; exit 4; fi
log "DONE eval D1"

touch /workspace/PHASE_A_DONE
log "PHASE_A_DONE"
