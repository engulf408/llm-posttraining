# Qwen3-0.6B-Base 上 PEFT 家族 SFT 消融（v2：含全参对照与遗忘指标）

> 版本：v2（2026-11-25）。v1 只覆盖 A0–A3、B1–B3；v2 补上 A4 AdaLoRA、A5 QLoRA、A6 全参、A1 第二 seed、通用语料 ppl（遗忘）。
> 数据：GSM8K（train 7273 / dev 200 / test 1319）；greedy；seed 42（A1 另跑 seed 43）。
> 代码：`projects/sft-peft-lab/`；明细：`results/summary.md`、`results/main_table.md`、`results/eval_*.json`。

## 1. 摘要

单卡 RTX 5070 12G，Qwen3-0.6B-Base，GSM8K SFT，10 组配置 + 全参对照 + 第二 seed。主要发现：

1. SFT 让 pass@1 从 **39.88% → 53.68%**（+13.8），格式错误率 **92.4% → 1.9%**，平均输出 291 → 128 token；
2. **简单 LoRA r=16 与全参无显著差异**（53.68/52.54 vs 52.54，A1 两 seed 标准差约 0.8）；rank 64（53.53）、DoRA（52.62）也都在噪声内；
3. **AdaLoRA 待重跑**：第一版 47.76%（−5.3）因 peft `tfinal` 语义 bug 无效（裁剪窗口为空、根本没剪枝）；配置已修正（`tfinal=50`）并有合法性校验，重跑后更新本报告；
4. **QLoRA 换显存不换效果**：peak 3.58GB（−39%），但 50.34%（−2.8），训练最慢；
5. **MLP 适配是关键**：仅 MLP（55% 参数）= all-linear 的 98.3%；仅 attention −2.7，仅 q,v −4.3；
6. **遗忘**：最少的是 MLP-only（ppl +0.9%），全参 +1.4%、LoRA/DoRA +2.2%、QLoRA +4.3%、rank 64 最多（+6.0%）——"LoRA 比全参忘得少"不成立；A4 AdaLoRA 待重跑后补。
7. **loss 与 pass@1 不同步**：loss 更低的配置（A2/B1）准确率并不更高，必须生成式评测。

## 2. 实验设置

| 项 | 值 |
|---|---|
| 底座 | Qwen3-0.6B-Base（28 层，hidden 1024，16Q:8KV，tie embedding，596M） |
| 数据 | GSM8K train 7273 / dev 200 / test 1319；纯文本模板 + response-only loss mask；13-gram 污染：题干 0.23%、题干+答案 0.76% |
| 训练 | max_len 768，有效 batch 32，2 epoch（456 步），bf16，cosine + 3% warmup，grad ckpt，seed 42 |
| 评测 | greedy，max_new_tokens 512，答案抽取（优先 `####`，兜底最后一个数字），数值比较 |
| 遗忘 | 2000 段 held-out 中文通用语料（约 95 万 token）的 token-level ppl |
| 硬件 | RTX 5070 12G（全部本机完成，未租卡） |

## 3. 主结果

| 配置 | 可训练参数 | GSM8K | 格式错误率 | 长度 | 通用 ppl | 显存峰值 | 训练时长 |
|---|---|---|---|---|---|---|---|
| A0 基座 | 0 | 39.88% | 92.42% | 291.2 | 19.970 | 2.44（评测） | — |
| A1 LoRA r16 all | 10.09M (1.67%) | **53.68%** | 1.90% | 127.9 | 20.406 | 5.82GB | 15.2 min |
| A1₂ seed43 | 10.09M | 52.54% | 2.20% | 130.2 | — | 5.82GB | 14.0 min |
| A2 LoRA r64 all | 40.37M (6.34%) | 53.53% | 1.14% | 126.0 | 21.166 | 6.27GB | 20.1 min |
| A3 DoRA r16 | 10.44M (1.72%) | 52.62%（merge 后 53.22%） | 1.97% | 128.0 | 20.403 | 5.82GB | 25.5 min；merge 后评测 11.2 min |
| A4 AdaLoRA | 20.19M (3.28%) | 待重跑（旧结果 47.76% 无效） | — | — | — | 5.97GB | 21.5 min |
| A5 QLoRA r16 | 10.09M | 50.34% | 3.56% | 140.0 | 20.838 | **3.58GB** | 29.6 min |
| A6 全参 | 596.05M (100%) | 52.54% | 2.27% | 127.9 | **20.252** | 6.78GB | 14.9 min |
| B1 LoRA q,v | 2.29M (0.38%) | 49.36% | 2.50% | 129.6 | 20.466 | 5.70GB | 28.5 min* |
| B2 LoRA attn | 4.59M (0.76%) | 50.95% | 1.82% | 128.4 | 20.448 | 5.73GB | 16.8 min |
| B3 LoRA MLP | 5.51M (0.92%) | 52.77% | 2.05% | 127.1 | **20.160** | 5.75GB | 13.1 min |

\* B1 训练受其他进程干扰，耗时不可比。

## 4. 分析

### 4.1 SFT 先修格式，再涨准确率

基座 92.4% 输出没有 `####`，但兜底抽取仍得 39.88%——基座有数学能力，缺输出契约。SFT 后格式错误率 1.9%、长度减半、准确率 +13.8 点。**评测必须同时看格式错误率与长度。**

### 4.2 简单 LoRA 就够：rank / 全参 / DoRA 都在噪声内

A1 两个 seed：53.68%、52.54%（均值 53.11，标准差约 0.8）。A2 53.53、A3 52.62、A6 52.54 与 A1 均值差均 ≤1.1 点，约 1.4σ 以内，**没有证据表明加大 rank、换 DoRA 或全参优于 LoRA r=16**；而 A2 参数是 4 倍、DoRA 训练慢 68%、全参显存高 1GB。结论：该设定下 r=16 all-linear 是性价比最优解。

### 4.3 AdaLoRA：前两版结果无效，已定位并修复（重跑中）

前两版都跑出 47.76% 左右，但均无效，原因是**两个独立的 bug 叠加**：
1. **`tfinal` 语义**：按"绝对停止步"填成 `total_steps-50=406`，而 peft 的语义是"最后保留 N 步"（判断 `global_step < total_step - tfinal`），导致 `total_step - tfinal = 50 < tinit = 100`，裁剪窗口为空；
2. **缺少手动调度**：peft 的 AdaLoRA 只定义了 `update_and_allocate`，训练循环不调用就永远不会剪枝；我们的 `train_sft.py` 没有调用，所以即使窗口正确也不会剪。

两版实际都等价于 rank=32 的 LoRA + 正交正则。已修复：配置 `tfinal=50`、训练循环每优化步调 `model.base_model.update_and_allocate(step)`（backward 后、zero_grad 前）、加合法性校验、修正实际优化步数（454 而非 456，micro-batch 余数会累积），并在 metrics 里记录 `final_avg_rank`。冒烟验证：kept-rank sum 6272→3528→3136、最终平均 rank **16.0**（target 16），说明剪枝确实发生；全量重跑后本节结论会更新。**这也是有价值的调试案例：第三方库"自动"做某事的假设必须核对源码。**

### 4.4 QLoRA：显存-效果权衡

peak 3.58GB（比 LoRA 少 39%），但准确率 −2.8、格式错误率 3.56%、训练最慢 29.6 min（4bit 反量化开销大）。适合显存极紧张时的保底方案，不适合追求效果。

### 4.5 适配位置：MLP 是关键

仅 MLP 52.77% = all-linear 的 98.3%，参数仅 55%；仅 attention 50.95%（−2.7）；仅 q,v 49.36%（−4.3）。结合 Qwen3 的 SwiGLU 结构（`down(silu(gate(x)) * up(x))`），数学推理更依赖 MLP 层表示变换。**参数受限时优先 MLP 适配。**

### 4.6 遗忘：没有"LoRA 一定忘得少"

通用 ppl（基座 19.970）：B3 MLP-only 20.160（+0.9%）最少，A6 全参 20.252（+1.4%），A1 20.406（+2.2%），A3 DoRA 20.403（+2.2%），A5 QLoRA 20.838（+4.3%），**A2 rank64 21.166（+6.0%）最多**；A4 AdaLoRA 待重跑后补。结论：
- "LoRA 比全参忘得少"的常见直觉在本实验不成立（全参 +1.4%，比 LoRA 的 +2.2% 还少）；
- rank 越大、参数改动越多，通用能力漂移越大（r64 = +6.0%）；
- A4 AdaLoRA 待重跑后再判断"遗忘与任务效果"的取舍；
- 只改 MLP 的 B3 遗忘最小且任务效果保留 98.3%，是参数受限时的最优折中。

### 4.7 loss 与 pass@1 不同步

A2 loss 最低（0.3278）准确率不最高；B1 loss（0.3666）低于 A1（0.3736），准确率却低 4.3 点。teacher-forced loss 衡量"给定标准前缀的下一 token"，自由生成任务必须用 pass@1 评测。

### 4.8 推理开销与 merge

全参模型推理最快（A6 评测 11.0 min/1319 题）；PEFT adapter 未 merge 时 1.7–3.5 倍慢（A1 19.5 min、A3 DoRA 38.1 min），因为每次前向多算一次 adapter。DoRA merge 后评测降到 11.2 min（3.4× 加速），准确率 53.22%（未 merge 52.62%，差异在噪声内）——**部署前必须 merge，DoRA 的"推理慢"是未 merge 的假象**。

## 5. 失败与异常（写报告时保留）

| 现象 | 原因 | 处理 |
|---|---|---|
| B1 训练 28.5 min（异常） | GPU 被游戏抢占，tok/s 2600→644 | 记录并标注，不计入性能比较 |
| A3 评测 38 min（≈2 倍） | DoRA 未 merge，前向多算 weight norm | 补 merge 后评测 |
| A4 ppl 失败 | peft AdaLoRA 带 labels forward 访问 `trainable_adapter_name` 报错 | 改为手动计算 NLL（eval_ppl 已修） |
| A3 merge 评测失败 | DoRA merge 后权重为 float32，与 bf16 输入不匹配 | merge 后 `.to(bfloat16)`（已修，重跑） |
| B 组首次全部失败 | 命令行模式未传 `--model`，默认 HF id 连不上外网 | 显式传本地路径（已修） |
| 队列把 triton 警告误判为失败 | PS 5.1 `ErrorActionPreference=Stop` 把原生 stderr 当终止错误 | 改 `Continue`，只看退出码 |

## 6. 推荐配置

**单卡 12G / 0.6B / GSM8K SFT：LoRA r=16、all-linear、lr 1e-4、2 epoch。** 显存紧张时退化为 LoRA r=16 仅 MLP（效果 98.3%、参数 55%、遗忘最小）；AdaLoRA 待重跑后再定；QLoRA 仅作显存保底。

## 7. 局限

- 单底座、单任务、2 epoch；A2/A3/A6 只有 1 个 seed，只有 A1 有 2 个；
- 未做 per-method lr sweep（LoRA 1e-4 / 全参 2e-5 为经验值）；
- 遗忘用 ppl 代理，未测 C-Eval/MMLU 等下游能力；
- 结论是否迁移到 1.5B+/更多数据未验证。

## 8. 复现

```bash
python data/prepare_gsm8k.py && python data/check_contamination.py
python data/make_general_holdout.py --src <课程语料.jsonl> --n 2000
python src/train_sft.py --config configs/a1_lora_r16_all.yaml
python src/eval_gsm8k.py --model D:/models/Qwen3-0.6B-Base --adapter outputs/a1_lora_r16_all --tag a1 --save-preds
python src/eval_ppl.py --model D:/models/Qwen3-0.6B-Base --adapter outputs/a1_lora_r16_all --file data/general_holdout.jsonl --tag a1
python src/summarize_results.py
```

## 9. 简历 bullet（v2 定稿数字）

- 在 Qwen3-0.6B-Base 上完成 GSM8K SFT 系统消融（LoRA rank、DoRA、AdaLoRA、QLoRA、全参、适配位置共 10 组 + 第二 seed），单卡 12G 全流程自建；最佳配置 pass@1 39.9%→53.7%，格式错误率 92.4%→1.9%。
- 发现"简单 LoRA r=16 与全参无显著差异"（53.68/52.54 vs 52.54，2 seed 标准差 0.8），QLoRA 显存降 39% 但掉 2.8 点；AdaLoRA 待重跑后确认——给出算力受限下的选型结论。
- 通过适配位置消融定位 MLP 层为数学推理关键：仅适配 MLP（55% 参数）达到 all-linear 的 98.3%，仅 q,v 掉 4.3 点；并用通用语料 ppl 给出遗忘排序（全参 +1.4%、rank64 +6.0%、MLP-only +0.9%）。
- 建立完整实验基础设施（训练/评测/ppl/汇总脚本、配置化方法、日志与结果落盘），全部实验可一键复现。
