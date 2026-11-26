# 统一口径重跑 10 组 ppl（A4 完成后执行）
# 目的：修复"旧版 eval_ppl（labels 分母）与新版（token-shift）混用"问题，保证 10 组可比
$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
chcp 65001 | Out-Null
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"

$Python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }
$Model  = if ($env:MODEL_PATH) { $env:MODEL_PATH } else { "D:\models\Qwen3-0.6B-Base" }
$Holdout = Join-Path $Root "data\general_holdout.jsonl"
$Log = Join-Path $Root "results\ppl_all_run.log"

function Log($msg) {
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $msg"
    Write-Host $line
    $line | Out-File -FilePath $Log -Append -Encoding utf8
}

$targets = @(
    @{ Tag = "base";       Args = @("--model", $Model) },
    @{ Tag = "a1";         Args = @("--model", $Model, "--adapter", "outputs/a1_lora_r16_all") },
    @{ Tag = "a2";         Args = @("--model", $Model, "--adapter", "outputs/a2_lora_r64_all") },
    @{ Tag = "a3";         Args = @("--model", $Model, "--adapter", "outputs/a3_dora_r16_all") },
    @{ Tag = "a4_adalora"; Args = @("--model", $Model, "--adapter", "outputs/a4_adalora_r32to16") },
    @{ Tag = "a5_qlora";   Args = @("--model", $Model, "--adapter", "outputs/a5_qlora_r16_all") },
    @{ Tag = "a6_full";    Args = @("--model", "outputs/a6_full") },
    @{ Tag = "b1_qv";      Args = @("--model", $Model, "--adapter", "outputs/b1_qv") },
    @{ Tag = "b2_attn";    Args = @("--model", $Model, "--adapter", "outputs/b2_attn") },
    @{ Tag = "b3_mlp";     Args = @("--model", $Model, "--adapter", "outputs/b3_mlp") }
)

Log "########## PPL ALL START（10 组，统一 token-shift 口径） ##########"
foreach ($t in $targets) {
    Log "---------- [ppl-$($t.Tag)] ----------"
    $pyArgs = @("src/eval_ppl.py") + $t.Args + @("--file", $Holdout, "--tag", $t.Tag)
    & $Python @pyArgs 2>&1 | ForEach-Object {
        $_ | Out-File -FilePath $Log -Append -Encoding utf8
        Write-Host $_
    }
}
Log "---------- 汇总 ----------"
& $Python src/summarize_results.py 2>&1 | ForEach-Object {
    $_ | Out-File -FilePath $Log -Append -Encoding utf8
    Write-Host $_
}
Log "########## PPL ALL DONE ##########"
