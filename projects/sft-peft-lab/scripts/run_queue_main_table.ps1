# 串行排队跑主表剩余实验：A2 → A3 → B1 → B2 → B3
# 每组：训练（~15 min）+ GSM8K 全量评测（~20 min），总计约 3 小时
# 单组失败不阻塞后续（会记录错误并继续）；每跑完一组自动重新汇总 results/summary.md
#
# 用法：powershell -ExecutionPolicy Bypass -File scripts/run_queue_main_table.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
chcp 65001 | Out-Null
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"

$Python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }
$Model  = if ($env:MODEL_PATH) { $env:MODEL_PATH } else { "D:\models\Qwen3-0.6B-Base" }
$Log = Join-Path $Root "results\queue_main_table.log"

function Log($msg) {
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $msg"
    Write-Host $line
    $line | Out-File -FilePath $Log -Append -Encoding utf8
}

function Run-Py([string[]]$pyArgs) {
    & $Python @pyArgs 2>&1 | ForEach-Object {
        $_ | Out-File -FilePath $Log -Append -Encoding utf8
        Write-Host $_
    }
    if ($LASTEXITCODE -ne 0) { throw "命令失败（退出码 $LASTEXITCODE）: $Python $($pyArgs -join ' ')" }
}

# 队列定义：config 模式 或 method 模式
$queue = @(
    @{ Tag = "a2_lora_r64_all";    Kind = "config"; Config = "configs/a2_lora_r64_all.yaml"; SaveDir = "outputs/a2_lora_r64_all" },
    @{ Tag = "a3_dora_r16_all";    Kind = "config"; Config = "configs/a3_dora_r16_all.yaml"; SaveDir = "outputs/a3_dora_r16_all" },
    @{ Tag = "b1_qv";              Kind = "method"; Method = "lora"; R = 16; Targets = "qv";   SaveDir = "outputs/b1_qv" },
    @{ Tag = "b2_attn";            Kind = "method"; Method = "lora"; R = 16; Targets = "attn"; SaveDir = "outputs/b2_attn" },
    @{ Tag = "b3_mlp";             Kind = "method"; Method = "lora"; R = 16; Targets = "mlp";  SaveDir = "outputs/b3_mlp" }
)

Log "########## QUEUE START（共 $($queue.Count) 组） ##########"
$t0 = Get-Date
$failed = @()

foreach ($exp in $queue) {
    $tag = $exp.Tag
    Log "========== [$tag] 开始 =========="
    try {
        if ($exp.Kind -eq "config") {
            Run-Py @("src/train_sft.py", "--config", $exp.Config, "--save-dir", $exp.SaveDir)
        } else {
            Run-Py @("src/train_sft.py", "--model", $Model, "--method", $exp.Method, "--r", "$($exp.R)",
                     "--targets", $exp.Targets, "--save-dir", $exp.SaveDir)
        }
        Log "[$tag] 训练完成，开始全量评测"
        Run-Py @("src/eval_gsm8k.py", "--model", $Model, "--adapter", $exp.SaveDir,
                 "--tag", $tag, "--save-preds")
        Log "[$tag] 评测完成"
        Run-Py @("src/summarize_results.py")
        Log "[$tag] 汇总完成"
    } catch {
        Log "[$tag] 失败：$($_.Exception.Message)"
        $failed += $tag
    }
}

$elapsed = (Get-Date) - $t0
Log ("########## QUEUE DONE：用时 {0:N1} 分钟；失败组：{1} ##########" -f $elapsed.TotalMinutes, $(if ($failed.Count) { $failed -join ", " } else { "无" }))
