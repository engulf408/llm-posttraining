# 本地调试（RTX 5070 12G）

> 服务器上的正式实验继续在 A100 上跑；本地只做代码调试/小步 smoke，不要跑全量。

## 1. 用 PyCharm 打开

项目目录：

```text
C:\Users\33709\Desktop\大模型后训练项目\projects\project2-posttrain
```

PyCharm → Open → 选这个目录。
Interpreter 选：

```text
E:\anaconda\envs\qwen\python.exe
```

## 2. 本地最小 SFT 调试

配置文件：`configs/local/debug_a1.yaml`（本地 0.6B、A 组数据、batch1/grad1、max_len512）。

命令行：

```powershell
cd C:\Users\33709\Desktop\大模型后训练项目\projects\project2-posttrain
E:\anaconda\envs\qwen\python.exe src\train_sft.py --config configs\local\debug_a1.yaml --limit 8 --max-steps 1
```

- 只跑 1 步，本地 12G 足够；输出在 `outputs/local_debug_a1/`。
- 在 `src/train_sft.py` 的 `main()`、`build_model()`、训练循环里下断点即可 Debug。

## 3. 本地冒烟（LoRA/QLoRA/DPO/17B 前向）

```powershell
$env:PROJECT2_MODEL_06B="D:/models/Qwen3-0.6B-Base"
$env:PROJECT2_MODEL_17B="D:/models/Qwen3-1.7B-Base"
$env:PROJECT2_SMOKE_DATA="C:/Users/33709/Desktop/大模型后训练项目/projects/project2-posttrain/data/processed/A.jsonl"
E:\anaconda\envs\qwen\python.exe scripts\smoke_0_6b.py --mode lora --steps 3
```

## 4. 单测 Debug

右键 `tests/test_losses.py` 或 `tests/test_n1_sampling.py` → Debug 'pytest in ...'。
全量：

```powershell
E:\anaconda\envs\qwen\python.exe -m pytest tests -q
```

## 5. 代码入口速查

| 任务 | 文件 |
|---|---|
| SFT | `src/train_sft.py` |
| DPO | `src/train_dpo.py` |
| GRPO | `src/train_grpo.py` |
| PPO | `src/train_ppo.py` |
| 偏好对采样（vLLM） | `scripts/sample_pairs_vllm.py` |
| 偏好对采样（HF，本地小样本） | `scripts/sample_pairs.py` |
| benchmark | `scripts/eval_vllm.py` |
| PPL | `scripts/eval_ppl.py` |
| P0 契约测试 | `tests/test_splits.py`、`tests/test_verifiers.py` |

## 6. 注意

- 本地 5070 12G 不建议跑 1.7B GRPO；那是 A100 的任务；
- 服务器正式训练不受本地调试影响；
- 本地模型路径：`D:/models/Qwen3-0.6B-Base`、`D:/models/Qwen3-1.7B-Base`。
