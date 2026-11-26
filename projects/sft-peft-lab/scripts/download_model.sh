#!/usr/bin/env bash
# 在 Linux 租卡机器上下载 Qwen3-0.6B-Base（国内走 hf-mirror）
set -e
REPO=${REPO:-Qwen/Qwen3-0.6B-Base}
DEST=${DEST:-/root/autodl-tmp/models/Qwen3-0.6B-Base}
export HF_ENDPOINT=${HF_ENDPOINT:-https://hf-mirror.com}
mkdir -p "$DEST"
echo "下载 $REPO -> $DEST"
hf download "$REPO" --local-dir "$DEST"
echo "完成。用 python src/verify_model.py --model $DEST 核对配置。"
