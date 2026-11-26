# 队列：放置消融 B1（qv）/ B2（attn）/ B3（mlp）
# 注意：命令行模式下必须显式传 --model 本地路径，否则 train_sft.py 默认走 HF id 会连 huggingface.co 超时
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
chcp 65001 | Out-Null
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"

$Python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }
$Model  = if ($env:MODEL_PATH) { $env:MODEL_PATH } else { "D:\models\Qwen3-0.6B-Base" }
$Log = Join-Path $Root "results\queue_b_groups.log"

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

$queue = @(
    @{ Tag = "b1_qv";   R = 16; Targets = "qv";   SaveDir = "outputs/b1_qv" },
    @{ Tag = "b2_attn"; R = 16; Targets = "attn"; SaveDir = "outputs/b2_attn" },
    @{ Tag = "b3_mlp";  R = 16; Targets = "mlp";  SaveDir = "outputs/b3_mlp" }
)

Log "########## QUEUE B START（共 $($queue.Count) 组） ##########"
$t0 = Get-Date
$failed = @()

foreach ($exp in $queue) {
    $tag = $exp.Tag
    Log "========== [$tag] 开始 =========="
    try {
        Run-Py @("src/train_sft.py", "--model", $Model, "--method", "lora", "--r", "$($exp.R)",
                 "--targets", $exp.Targets, "--save-dir", $exp.SaveDir)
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
$msg = if ($failed.Count) { $failed -join ", " } else { "无" }
Log ("########## QUEUE B DONE：用时 {0:N1} 分钟；失败组：{1} ##########" -f $elapsed.TotalMinutes, $msg)
