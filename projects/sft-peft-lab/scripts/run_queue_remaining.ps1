# 队列：把剩余实验一次跑完
#   A4 AdaLoRA（本机） → A6 全参（本机 12G，batch2×accum16） → A5 QLoRA（本机，4bit）
#   → A3 DoRA merge 后评测 → 通用语料 ppl（遗忘指标，全部配置） → A1 第二 seed
# 单步失败不阻塞，继续下一项。日志：results/queue_remaining.log
# 注意：不能用 Stop —— PS 5.1 下原生命令往 stderr 写警告（如 triton not found）会被当成
# 终止错误，导致正常命令被误判为失败。这里用 Continue，失败判定依赖 $LASTEXITCODE。
$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
chcp 65001 | Out-Null
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"

$Python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }
$Model  = if ($env:MODEL_PATH) { $env:MODEL_PATH } else { "D:\models\Qwen3-0.6B-Base" }
$Log = Join-Path $Root "results\queue_remaining.log"
$Holdout = Join-Path $Root "data\general_holdout.jsonl"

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
    if ($LASTEXITCODE -ne 0) { throw "命令失败（退出码 $LASTEXITCODE）: $($pyArgs -join ' ')" }
}

function Step($name, [string[]]$pyArgs) {
    Log "---------- [$name] 开始 ----------"
    try {
        Run-Py $pyArgs
        Log "[$name] 完成"
        return $true
    } catch {
        Log "[$name] 失败：$($_.Exception.Message)"
        return $false
    }
}

Log "########## QUEUE REMAINING START ##########"
$t0 = Get-Date
$failed = @()

# 1) A4 AdaLoRA
if (-not (Step "A4-训练" @("src/train_sft.py", "--config", "configs/a4_adalora.yaml"))) { $failed += "A4-train" }
elseif (-not (Step "A4-评测" @("src/eval_gsm8k.py", "--model", $Model, "--adapter", "outputs/a4_adalora_r32to16", "--tag", "a4_adalora", "--save-preds"))) { $failed += "A4-eval" }
Step "A4-汇总" @("src/summarize_results.py") | Out-Null

# 2) A6 全参（12G 本地配置）
if (-not (Step "A6-训练" @("src/train_sft.py", "--config", "configs/a6_full_12g.yaml"))) { $failed += "A6-train" }
elseif (-not (Step "A6-评测" @("src/eval_gsm8k.py", "--model", "outputs/a6_full", "--tag", "a6_full", "--save-preds"))) { $failed += "A6-eval" }
Step "A6-汇总" @("src/summarize_results.py") | Out-Null

# 3) A5 QLoRA（4bit）
if (-not (Step "A5-训练" @("src/train_sft.py", "--config", "configs/a5_qlora.yaml"))) { $failed += "A5-train" }
elseif (-not (Step "A5-评测" @("src/eval_gsm8k.py", "--model", $Model, "--adapter", "outputs/a5_qlora_r16_all", "--tag", "a5_qlora", "--save-preds"))) { $failed += "A5-eval" }
Step "A5-汇总" @("src/summarize_results.py") | Out-Null

# 4) A3 DoRA merge 后评测（公平比较部署速度）
Step "A3-merge评测" @("src/eval_gsm8k.py", "--model", $Model, "--adapter", "outputs/a3_dora_r16_all", "--tag", "a3_dora_merged", "--merge", "--save-preds") | Out-Null

# 5) 通用语料 ppl（遗忘指标）：base + 各适配器
$pplTargets = @(
    @{ Tag = "base";    Args = @("--model", $Model) },
    @{ Tag = "a1";      Args = @("--model", $Model, "--adapter", "outputs/a1_lora_r16_all") },
    @{ Tag = "a2";      Args = @("--model", $Model, "--adapter", "outputs/a2_lora_r64_all") },
    @{ Tag = "a3";      Args = @("--model", $Model, "--adapter", "outputs/a3_dora_r16_all") },
    @{ Tag = "a4_adalora"; Args = @("--model", $Model, "--adapter", "outputs/a4_adalora_r32to16") },
    @{ Tag = "a5_qlora";   Args = @("--model", $Model, "--adapter", "outputs/a5_qlora_r16_all") },
    @{ Tag = "a6_full";    Args = @("--model", "outputs/a6_full") },
    @{ Tag = "b1_qv";   Args = @("--model", $Model, "--adapter", "outputs/b1_qv") },
    @{ Tag = "b2_attn"; Args = @("--model", $Model, "--adapter", "outputs/b2_attn") },
    @{ Tag = "b3_mlp";  Args = @("--model", $Model, "--adapter", "outputs/b3_mlp") }
)
foreach ($t in $pplTargets) {
    $argsPpl = @("src/eval_ppl.py") + $t.Args + @("--file", $Holdout, "--tag", $t.Tag)
    if (-not (Step ("ppl-" + $t.Tag) $argsPpl)) { $failed += ("ppl-" + $t.Tag) }
}

# 6) A1 第二 seed（方差）
if (-not (Step "A1-seed43-训练" @("src/train_sft.py", "--config", "configs/a1_lora_r16_all.yaml", "--seed", "43", "--save-dir", "outputs/a1_seed43"))) { $failed += "A1-seed43-train" }
elseif (-not (Step "A1-seed43-评测" @("src/eval_gsm8k.py", "--model", $Model, "--adapter", "outputs/a1_seed43", "--tag", "a1_seed43", "--save-preds"))) { $failed += "A1-seed43-eval" }
Step "final-汇总" @("src/summarize_results.py") | Out-Null

$elapsed = (Get-Date) - $t0
$msg = if ($failed.Count) { $failed -join ", " } else { "无" }
Log ("########## QUEUE REMAINING DONE：用时 {0:N1} 分钟；失败项：{1} ##########" -f $elapsed.TotalMinutes, $msg)
