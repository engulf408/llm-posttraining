# 跑单组实验：训练 + 评测 +（若无则）基座评测 + 汇总
# 用法：
#   powershell -ExecutionPolicy Bypass -File scripts/run_experiment.ps1 -Config configs/a2_lora_r64_all.yaml
#   powershell -ExecutionPolicy Bypass -File scripts/run_experiment.ps1 -Method lora -R 16 -Targets qv -Tag b1_qv
param(
    [string]$Config = "",
    [string]$Method = "",
    [string]$Targets = "all",
    [int]$R = 16,
    [string]$Tag = "",
    [string]$SaveDir = ""
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
chcp 65001 | Out-Null
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"

$Python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }
$Model  = if ($env:MODEL_PATH) { $env:MODEL_PATH } else { "D:\models\Qwen3-0.6B-Base" }
if (-not $Tag) {
    $Tag = if ($Config) { (Split-Path -Leaf $Config) -replace '\.ya?ml$', '' } else { "${Method}_r${R}_${Targets}" }
}
if (-not $SaveDir) { $SaveDir = "outputs/$Tag" }
$Log = Join-Path $Root "results/${Tag}_run.log"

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

Log "===== START $Tag ====="
if ($Config) {
    Log "--- [1/3] 训练（config=$Config, save=$SaveDir） ---"
    Run-Py @("src/train_sft.py", "--config", $Config, "--save-dir", $SaveDir)
} else {
    Log "--- [1/3] 训练（method=$Method r=$R targets=$Targets, save=$SaveDir） ---"
    Run-Py @("src/train_sft.py", "--method", $Method, "--r", "$R", "--targets", $Targets, "--save-dir", $SaveDir)
}

Log "--- [2/3] 评测 $Tag ---"
Run-Py @("src/eval_gsm8k.py", "--model", $Model, "--adapter", $SaveDir, "--tag", $Tag, "--save-preds")

if (-not (Test-Path (Join-Path $Root "results/eval_base.json"))) {
    Log "--- [2.5/3] 基座评测（只跑一次） ---"
    Run-Py @("src/eval_gsm8k.py", "--model", $Model, "--tag", "base", "--save-preds")
}

Log "--- [3/3] 汇总 ---"
Run-Py @("src/summarize_results.py")
Log "===== DONE $Tag ====="
