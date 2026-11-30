#!/usr/bin/env bash
# A100 1.7B GRPO：等 D1 完成后训练；成功后写 A100_GRPO_DONE。
set -u
cd /workspace/project2-posttrain || exit 1
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p /workspace/logs /workspace/outputs
log() { echo "$(date -u +%FT%TZ) $*" | tee -a /workspace/logs/a100_grpo_queue.log; }

while [ ! -f /workspace/outputs/d1_qwen17b_lora_r16/train_record.json ]; do
  log "waiting D1"
  sleep 30
done
log "D1 ready; start 1.7B GRPO"
/usr/local/miniconda3/envs/py312/bin/python src/train_grpo.py --config configs/server/p4/grpo_17b.yaml > /workspace/logs/a100_grpo_17b.log 2>&1
rc=$?
if [ $rc -ne 0 ] || [ ! -f /workspace/outputs/p4_grpo_17b/train_record.json ]; then
  log "FAIL GRPO rc=$rc"; exit 2
fi
touch /workspace/A100_GRPO_DONE
log "A100_GRPO_DONE"
