#!/usr/bin/env bash
# A100 1.7B GRPO 收尾评测：GSM8K + MATH-500；成功后写 A100_EVAL_DONE 供 watchdog 关机。
set -u
source /usr/local/miniconda3/bin/activate py312
cd /workspace/project2-posttrain || exit 1
mkdir -p /workspace/logs /workspace/results
log() { echo "$(date -u +%FT%TZ) $*" | tee -a /workspace/logs/a100_eval.log; }

/usr/local/miniconda3/envs/py312/bin/python - <<'PY'
import json
rows=[json.loads(x) for x in open('data/processed/E.jsonl',encoding='utf-8') if x.strip()]
for src,name in [('gsm8k_test','E_gsm8k.jsonl'),('math500','E_math500.jsonl')]:
    sub=[r for r in rows if r.get('source')==src]
    open('data/processed/'+name,'w',encoding='utf-8').write(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in sub))
    print(src,len(sub))
PY

for spec in "E_gsm8k.jsonl gsm8k" "E_math500.jsonl math500"; do
  set -- $spec; data="$1"; tag="$2"
  log "START eval $tag"
  /usr/local/miniconda3/envs/py312/bin/python src/eval_bench.py \
    --model /workspace/models/Qwen3-1.7B-Base-ms \
    --adapter /workspace/outputs/p4_grpo_17b \
    --data "data/processed/$data" \
    --out "/workspace/results/a100_p4_grpo_17b_${tag}.json" \
    --batch-size 8 --max-new-tokens 512 > "/workspace/logs/a100_eval_${tag}.log" 2>&1
  if [ $? -ne 0 ]; then log "FAIL eval $tag"; exit 2; fi
  log "DONE eval $tag"
done
touch /workspace/A100_EVAL_DONE
log "A100_EVAL_DONE"
