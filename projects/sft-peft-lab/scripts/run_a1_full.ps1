# A1 全量：训练 + A1 全量评测 + 基座全量评测 + 汇总（约 80–100 分钟）
# 用法：powershell -ExecutionPolicy Bypass -File scripts/run_a1_full.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
chcp 65001 | Out-Null
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"

$Python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }
$Model  = if ($env:MODEL_PATH) { $env:MODEL_PATH } else { "D:\models\Qwen3-0.6B-Base" }
$Log = Join-Path $Root "results\a1_full_run.log"

function Log($msg) {
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $msg"
    Write-Host $line
    $line | Out-File -FilePath $Log -Append -Encoding utf8
}

if (-not (Test-Path $Log)) { New-Item -ItemType File -Path $Log -Force | Out-Null }

Log "===== START A1 full run ====="
Log "模型: $Model"

Log "--- [1/4] 训练 A1（LoRA r=16 all-linear，2 epoch，456 步） ---"
& $Python src/train_sft.py --config configs/a1_lora_r16_all.yaml 2>&1 |
    Tee-Object -FilePath $Log -Append
if ($LASTEXITCODE -ne 0) { throw "A1 训练失败，退出码 $LASTEXITCODE" }

Log "--- [2/4] 评测 A1（GSM8K test 1319 条） ---"
& $Python src/eval_gsm8k.py --model $Model --adapter outputs/a1_lora_r16_all `
    --tag a1 --save-preds 2>&1 | Tee-Object -FilePath $Log -Append
if ($LASTEXITCODE -ne 0) { throw "A1 评测失败，退出码 $LASTEXITCODE" }

Log "--- [3/4] 评测基座 A0（GSM8K test 1319 条） ---"
& $Python src/eval_gsm8k.py --model $Model --tag base --save-preds 2>&1 |
    Tee-Object -FilePath $Log -Append
if ($LASTEXITCODE -ne 0) { throw "基座评测失败，退出码 $LASTEXITCODE" }

Log "--- [4/4] 汇总结果 ---"
& $Python src/summarize_results.py 2>&1 | Tee-Object -FilePath $Log -Append

Log "===== ALL DONE ====="
