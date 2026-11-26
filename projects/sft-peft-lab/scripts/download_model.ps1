param(
    [string]$Repo = "Qwen/Qwen3-0.6B-Base",
    [string]$Dest = "D:\models\Qwen3-0.6B-Base"
)
# 下载 Qwen3-0.6B-Base（国内走 hf-mirror；先 conda activate qwen）
# 如果 hf download 卡在 0 KB/s（xet 协议问题），改用：
#   python scripts/fetch_model_hf_mirror.py --dest D:/models/Qwen3-0.6B-Base
$ErrorActionPreference = "Stop"
$env:HF_ENDPOINT = "https://hf-mirror.com"

if (-not (Get-Command hf -ErrorAction SilentlyContinue)) {
    Write-Error "找不到 hf 命令。请先 conda activate qwen 并 pip install -U huggingface_hub"
    exit 1
}
New-Item -ItemType Directory -Force -Path $Dest | Out-Null
Write-Host "下载 $Repo -> $Dest"
hf download $Repo --local-dir $Dest
Write-Host "完成。用 src/verify_model.py 核对配置（28 层 / 16Q:8KV / tie embedding）。"
