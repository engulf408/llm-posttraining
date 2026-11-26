#!/usr/bin/env bash
# 冒烟测试（Linux 租卡）：50 条数据、20 步 LoRA，验证整条链路能跑通
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export HF_ENDPOINT=${HF_ENDPOINT:-https://hf-mirror.com}
PYTHON=${PYTHON_EXE:-python}
MODEL=${MODEL_PATH:-/root/autodl-tmp/models/Qwen3-0.6B-Base}

echo "== 1/3 准备数据 =="
$PYTHON data/prepare_gsm8k.py

echo "== 2/3 冒烟训练（50 条 / 20 步） =="
$PYTHON src/train_sft.py \
    --model "$MODEL" \
    --method lora --targets all --r 16 \
    --limit 50 --batch-size 2 --grad-accum 2 --epochs 20 --max-steps 20 \
    --save-dir outputs/smoke --metrics results/smoke_metrics.jsonl

echo "== 3/4 冒烟评测：基座（20 条，看基座原始格式） =="
$PYTHON src/eval_gsm8k.py --model "$MODEL" --limit 20 --batch-size 8 \
    --tag smoke_base --out results/smoke_eval_base.json

echo "== 4/4 冒烟评测：SFT 适配器（20 条，对比格式与准确率） =="
$PYTHON src/eval_gsm8k.py --model "$MODEL" --adapter outputs/smoke --limit 20 --batch-size 8 \
    --tag smoke_adapter --out results/smoke_eval_adapter.json --save-preds
