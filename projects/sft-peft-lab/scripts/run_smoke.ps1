# 冒烟测试（Windows）：50 条数据、20 步 LoRA，验证整条链路能跑通
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
chcp 65001 | Out-Null
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"

$env:HF_ENDPOINT = "https://hf-mirror.com"
$Python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }
$Model  = if ($env:MODEL_PATH) { $env:MODEL_PATH } else { "D:\models\Qwen3-0.6B-Base" }

Write-Host "== 1/3 准备数据 ==" -ForegroundColor Cyan
& $Python data/prepare_gsm8k.py

Write-Host "== 2/3 冒烟训练（50 条 / 20 步） ==" -ForegroundColor Cyan
& $Python src/train_sft.py `
    --model $Model `
    --method lora --targets all --r 16 `
    --limit 50 --batch-size 2 --grad-accum 2 --epochs 20 --max-steps 20 `
    --save-dir outputs/smoke --metrics results/smoke_metrics.jsonl

Write-Host "== 3/4 冒烟评测：基座（20 条，看基座原始格式） ==" -ForegroundColor Cyan
& $Python src/eval_gsm8k.py --model $Model --limit 20 --batch-size 8 `
    --tag smoke_base --out results/smoke_eval_base.json

Write-Host "== 4/4 冒烟评测：SFT 适配器（20 条，对比格式与准确率） ==" -ForegroundColor Cyan
& $Python src/eval_gsm8k.py --model $Model --adapter outputs/smoke --limit 20 --batch-size 8 `
    --tag smoke_adapter --out results/smoke_eval_adapter.json --save-preds
