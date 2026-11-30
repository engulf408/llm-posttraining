#!/usr/bin/env bash
set -euo pipefail
source /usr/local/miniconda3/bin/activate py312
export HF_HOME=/workspace/hf
export PIP_CACHE_DIR=/workspace/cache/pip
mkdir -p /workspace/models /workspace/hf /workspace/cache/pip /workspace/logs
python -m pip install -q --no-cache-dir transformers peft datasets accelerate pyyaml math-verify modelscope
python - <<'PY'
from modelscope import snapshot_download
p=snapshot_download('Qwen/Qwen3-1.7B-Base', local_dir='/workspace/models/Qwen3-1.7B-Base-ms')
print('MODEL_DONE',p)
PY
python - <<'PY'
import torch, transformers, peft, modelscope
print('torch',torch.__version__,torch.cuda.get_device_name(0))
print('transformers',transformers.__version__,'peft',peft.__version__)
PY
