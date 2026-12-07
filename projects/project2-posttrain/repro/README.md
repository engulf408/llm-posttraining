# 项目 2 可复现包（Repro Package）

> 目标：让另一个工程师在不读整段对话的情况下，复现/核对本轮后训练实验与结论。

## 1. 这个包回答什么

```text
SFT 选型 → RL 方法比较 → E 一次评测
DAPO 是否优于 GRPO
B_band held-out 是否提升
pass@k / abstention / 1.7B scale 的边界
```

## 2. 关键结论

```text
E primary：Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22pp），不显著
E primary：DAPO vs SFT +1.28pp，不显著
held-out：SFT 18.63 / GRPO 21.81 / DAPO 24.26
pass@k：DAPO 无稳定优势
abstention：DAPO wrong-accept 更差
1.7B：DAPO +1.4pp，但 100 步/单 seed
```

## 3. 目录

```text
projects/project2-posttrain/
  configs/server/tuning/rl_fix/          0.6B full 配置
  configs/server/tuning/rl_scale17b/     1.7B 配置
  scripts/                              训练/评测/校验脚本
  src/eval_bench.py                     pass@1 评测
  src/eval_passk.py                     pass@k
  src/eval_verifier.py                  math_verify verifier
  src/verify_one.py                     verifier 子进程 worker
  data/data_aliases.json                canonical/legacy 映射
  scripts/check_data_naming.py          命名/alias 校验
  reports/final/                        最终报告/决策/迁移
  reports/evidence/                     gate/figures/C 证据
  reports/interview/                    PPT/讲稿/追问
  reviews/evidence/final_results_20261207/ 最终结果 JSON
```

## 4. 快速校验（CPU，无 GPU）

```powershell
cd C:\Users\33709\Desktop\大模型后训练实习\projects\project2-posttrain

# 数据命名/alias/hash
E:\anaconda\envs\qwen\python.exe scripts\check_data_naming.py
E:\anaconda\envs\qwen\python.exe scripts\check_data_naming.py `
  --data-root data\processed

# 或使用 DSH Python
& 'C:\Users\33709\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' `
  scripts\check_data_naming.py
```

## 5. 评测/复现命令

### 5.1 单模型 E 评测

```bash
python src/eval_bench.py \
  --model /workspace/models/Qwen3-0.6B-Base-ms \
  --adapter /workspace/outputs/a2_lora_r64 \
  --data data/processed/E_math500.jsonl \
  --out results/eval.json \
  --batch-size 8 --max-new-tokens 512
```

### 5.2 病态 verifier 的安全评测

```bash
python src/eval_bench.py \
  --model /workspace/models/Qwen3-0.6B-Base-ms \
  --adapter /workspace/outputs/rl_full/dapo_06b_full_s42 \
  --data data/processed/B_band_holdout.jsonl \
  --out results/holdout_dapo42.json \
  --verify-subprocess --verify-timeout 5
```

### 5.3 pass@k

```bash
python src/eval_passk.py \
  --model /workspace/models/Qwen3-0.6B-Base-ms \
  --adapter /workspace/outputs/a2_lora_r64 \
  --data data/processed/E_math500.jsonl \
  --out results/passk_sft.json \
  --limit 250 --n 8 --k 1 4 8 --verify-timeout 5
```

### 5.4 1.7B scale

```bash
bash scripts/run_rl_scale17b.sh
```

## 6. 结果文件

| 内容 | 路径 |
|---|---|
| 最终汇总 | `reports/final/FINAL_RESULTS_SUMMARY_20261207.md` |
| 决策备忘 | `reports/final/DECISION_MEMO_20261207.md` |
| 最终报告 | `reports/final/FINAL_REPORT_20261207.md` |
| 迁移分析 | `reports/final/TRANSFER_ANALYSIS_20261207.md` |
| verifier 修复 | `reports/evidence/VERIFIER_SUBPROCESS_FIX.md` |
| PPT（最终） | `reports/interview/ppt_v2/项目2_后训练实验_面试汇报_v2_20261207.pptx` |
| PPT（v1 归档） | 外部 `大模型后训练实习_archive_20261207/ppt_v1.zip` |
| E primary 证据 | `reviews/evidence/final_results_20261207/E_primary/` |
| 1.7B E_math500 JSON | `reviews/evidence/final_results_20261207/{sft17,grpo,dapo}_E_math500.json` |
| 结果 JSON | `reviews/evidence/final_results_20261207/` |

## 7. 重要边界

```text
E 只评一次，不能重评/挑结果
held-out 204 条，DAPO s42 有 1 条 verifier timeout
pass@k 250 条，是 secondary
abstention 的 K12 对 A6 非 held-out
1.7B 是 100 步/单 seed/E_math500 only
服务器是容器，无 systemd；内部 shutdown 命令不可用
```

## 8. 不可写

```text
DAPO 显著优于 GRPO
RL 无效
容量是唯一原因
held-out 提升等于 E 提升
```


## 9. 已知证据缺口

```text
E primary 的 50 个 raw per-benchmark eval JSON 在服务器；
服务器容器已停机，未回传本地。
本地 E_primary/aggregate_v23.json + primary_*.json 是证据；
可用 aggregate_v23.json 的 values 复算 macro，但无法从 raw 重跑。
```

## 10. 方向符号

```text
PREREG: a=DAPO, b=GRPO, Δ=GRPO−DAPO
Δ=-0.22pp => DAPO 点估计高 0.22pp，CI 跨 0，不显著
DAPO vs SFT +1.28pp 是 s42 paired secondary
```
