# Qwen3-0.6B-Base 上 PEFT 家族 SFT 消融（v3：A4 修正后有效结果 + 全量对账）

> 版本：v3（2026-11-26）。v2 补 A4/A5/A6/第二 seed/ppl；v3 修正 A4（两个 bug：`tfinal` 语义 + 缺手动剪枝调度）并重跑出**有效结果**，统一统计口径（baseline=A1 两 seed 均值 53.11）。
> 数据：GSM8K（train 7273 / dev 200 / test 1319）；greedy；seed 42（A1 另跑 seed 43）。
> 代码：`projects/sft-peft-lab/`；明细：`results/summary.md`、`results/main_table.md`、`results/eval_*.json`。

## 1. 摘要

单卡 RTX 5070 12G，Qwen3-0.6B-Base，GSM8K SFT，9 组 SFT 配置（含全参）+ 1 个第二 seed（共 10 次训练）+ 基座评测。主要发现：

1. SFT 让 pass@1 从 **39.88% → 53.68%**（+13.8），格式错误率 **92.4% → 1.9%**，平均输出 291 → 128 token；
2. **简单 LoRA r=16 与全参未观察到显著差异**：A1 两 seed 53.68/52.54（均值 **53.11**，σ≈0.80）；A2 +0.42、A3 −0.49、A6 −0.57 均在 1σ 内。**表述为"未观察到显著差异"（n=2，SE≈1.4 点），不宣称"相等"**；
3. **AdaLoRA 是有效的负结果**：修正两个 bug 后剪枝成功（rank 32→16，kept 6272→3136，最终平均 rank 16.0），但 48.82%（相对 A1 均值 **−4.28**，约 **3×SE**（1319 题 SE≈1.4 点；A1 两 seed σ≈0.80 对应 ≈5.3σ）），训练 39.9 min（2.6× A1）——0.6B/GSM8K/2 epoch 下动态 rank 分配 + 正交正则不划算；
4. **QLoRA 换显存不换效果**：peak 3.58GB（−39%），但 50.34%（−2.77），训练最慢（29.6 min）；
5. **MLP 适配是关键**：仅 MLP 52.77%（相对 A1 均值 −0.34，1σ 内；参数仅 55%）；仅 attention −2.16，仅 q,v −3.75；
6. **遗忘**（ppl 相对基座 19.970）：A4 +0.5% < B3 +1.0% < A6 +1.4% < A3/A1 +2.2% < B2 +2.4% < B1 +2.5% < A5 +4.3% < A2 +6.0%——"LoRA 比全参忘得少"不成立；rank 越大漂移越大；**AdaLoRA 学得最少也忘得最少，不能当优点**；
7. **loss 与 pass@1 不同步**：loss 更低的配置（A2/B1）准确率并不更高，必须生成式评测。

## 2. 实验设置

| 项 | 值 |
|---|---|
| 底座 | Qwen3-0.6B-Base（28 层，hidden 1024，16Q:8KV，tie embedding，596M） |
| 数据 | GSM8K train 7273 / dev 200 / test 1319；纯文本模板 + response-only loss mask；13-gram 污染：题干 0.23%、题干+答案 0.76% |
| 训练 | max_len 768，有效 batch 32，2 epoch（其余组历史记录为 456，**名义 ceil 值，实际执行同为 454**，micro-batch 余数跨 epoch 累积；A4 记录 454），bf16，cosine + 3% warmup，grad ckpt |
| 评测 | greedy，max_new_tokens 512，答案抽取（优先 `####`，兜底最后一个数字），数值比较 |
| 遗忘 | 2000 段 held-out 中文通用语料（约 95 万 token）的 token-level ppl |
| 硬件 | RTX 5070 12G（全部本机完成，未租卡） |

## 3. 主结果

| 配置 | 可训练参数 | GSM8K | 格式错误率 | 长度 | 通用 ppl | 显存峰值 | 训练时长 |
|---|---|---|---|---|---|---|---|
| A0 基座 | 0 | 39.88% | 92.42% | 291.2 | 19.970 | 2.44（评测） | — |
| A1 LoRA r16 all | 10.09M (1.67%) | **53.68%** | 1.90% | 127.9 | 20.405 | 5.82GB | 15.2 min |
| A1₂ seed43 | 10.09M | 52.54% | 2.20% | 130.2 | — | 5.82GB | 14.0 min |
| A2 LoRA r64 all | 40.37M (6.34%) | 53.53% | 1.14% | 126.0 | 21.166 | 6.27GB | 20.1 min |
| A3 DoRA r16 | 10.44M (1.72%) | 52.62%（merge 后 53.22%） | 1.97% | 128.0 | 20.403 | 5.82GB | 25.5 min；merge 后评测 11.2 min |
| A4 AdaLoRA | 20.19M (3.28%) | 48.82% | 2.05% | 126.7 | **20.064** | 6.19GB | 39.9 min（454 步；剪枝 rank 32→16） |
| A5 QLoRA r16 | 10.09M | 50.34% | 3.56% | 140.0 | 20.838 | **3.58GB** | 29.6 min |
| A6 全参 | 596.05M (100%) | 52.54% | 2.27% | 127.9 | **20.252** | 6.78GB | 14.9 min |
| B1 LoRA q,v | 2.29M (0.38%) | 49.36% | 2.50% | 129.6 | 20.466 | 5.70GB | 28.5 min* |
| B2 LoRA attn | 4.59M (0.76%) | 50.95% | 1.82% | 128.4 | 20.448 | 5.73GB | 16.8 min |
| B3 LoRA MLP | 5.51M (0.92%) | 52.77% | 2.05% | 127.1 | **20.160** | 5.75GB | 13.1 min |

\* B1 训练受其他进程干扰，耗时不可比。Δ 与完整字段见 `results/main_table.md`（baseline = A1 两 seed 均值 53.11）；A4 为修正后有效结果（454 步、剪枝 rank 32→16）。

## 4. 分析

### 4.1 SFT 先修格式，再涨准确率

基座 92.4% 输出没有 `####`，但兜底抽取仍得 39.88%——基座有数学能力，缺输出契约。SFT 后格式错误率 1.9%、长度减半、准确率 +13.8 点。**评测必须同时看格式错误率与长度。**

### 4.2 简单 LoRA 就够：rank / 全参 / DoRA 都在噪声内

A1 两个 seed：53.68%、52.54%（均值 53.11，σ≈0.80）。A2 53.53（+0.42）、A3 52.62（−0.49）、A6 52.54（−0.57）与 A1 均值差均 ≤0.57 点，在 1σ 内，**未观察到加大 rank、换 DoRA 或全参优于 LoRA r=16 的证据**；而 A2 参数是 4 倍、DoRA 训练慢 68%、全参显存高 1GB。注意：A1 只有 2 个 seed（σ 的 1 个自由度），1319 题准确率 SE≈1.4 点，故严格统计检验不成立，表述使用"未观察到显著差异"。结论：该设定下 r=16 all-linear 是性价比最优解。

### 4.3 AdaLoRA：修正后剪枝成功，但仍是负结果

第一版（47.76%）无效；第二次重跑在修复前被主动终止（step≈60–100，未评测、无产物）。原因是**两个独立的 bug 叠加**：
1. **`tfinal` 语义**：按"绝对停止步"填成 `total_steps-50=406`，而 peft 的语义是"最后保留 N 步"（判断 `global_step < total_step - tfinal`），导致 `total_step - tfinal = 50 < tinit = 100`，裁剪窗口为空；
2. **缺少手动调度**：peft 的 AdaLoRA 只定义了 `update_and_allocate`，训练循环不调用就永远不会剪枝。

两版实际都等价于 rank=32 的 LoRA + 正交正则。修复后（`tfinal=50`、每优化步调 `update_and_allocate`、合法性校验、实际步数 454、metrics 记录 rank）：**剪枝确实发生**——kept-rank sum 6272 → 5972（step 110）→ 3136（step 400），最终平均 rank **16.0**（target 16）。但有效结果仍是 **48.82%**（相对 A1 均值 **−4.28**，约 **3×SE**（1319 题 SE≈1.4 点；A1 两 seed σ≈0.80 对应 ≈5.3σ）），训练 **39.9 min（2.6× A1）**。**结论：0.6B/GSM8K/2 epoch 下，AdaLoRA 的动态 rank 分配 + 正交正则不划算。这是有效的负结果，也留下了"第三方库不会自动做某事"的调试案例。**

### 4.4 QLoRA：显存-效果权衡

peak 3.58GB（比 LoRA 少 39%），但准确率 −2.8、格式错误率 3.56%、训练最慢 29.6 min（4bit 反量化开销大）。适合显存极紧张时的保底方案，不适合追求效果。

### 4.5 适配位置：MLP 是关键

仅 MLP 52.77%（相对 A1 均值 −0.34，1σ 内；参数仅 55%）；仅 attention 50.95%（−2.16）；仅 q,v 49.36%（−3.75）。结合 Qwen3 的 SwiGLU 结构（`down(silu(gate(x)) * up(x))`），数学推理更依赖 MLP 层表示变换。**参数受限时优先 MLP 适配。**

### 4.6 遗忘：没有"LoRA 一定忘得少"

通用 ppl（新口径 token-shift；旧口径重算对照见 4.6.1；基座 19.970）：

| 配置 | ppl | 相对基座 |
|---|---|---|
| base | 19.970 | — |
| A4 AdaLoRA | 20.064 | +0.5% |
| B3 MLP-only | 20.160 | +1.0% |
| A6 全参 | 20.252 | +1.4% |
| A3 DoRA | 20.403 | +2.2% |
| A1 LoRA r16 | 20.405 | +2.2% |
| B2 attn | 20.448 | +2.4% |
| B1 q,v | 20.466 | +2.5% |
| A5 QLoRA | 20.838 | +4.3% |
| A2 LoRA r64 | 21.166 | +6.0% |

结论：
- "LoRA 比全参忘得少"的常见直觉在本实验不成立（全参 +1.4%，比 LoRA 的 +2.2% 还少）；
- rank 越大、参数改动越多，通用能力漂移越大（r64 = +6.0%）；
- **AdaLoRA 遗忘最少（+0.5%）但任务效果最差（48.82%）——"学得少也忘得少"，不能当优点**；
- 只改 MLP 的 B3 遗忘最少（+1.0%）且任务效果相对 A1 均值仅 −0.34（1σ 内），是参数受限时的最优折中。

#### 4.6.1 ppl 口径对账（回应审计）

旧版 `eval_ppl`（labels 口径，953871 tokens）与新版（token-shift，951770 tokens）差异主要来自"是否计入每块首 token"。实测同一模型两种口径的 ppl 差 <0.01%：

| 模型 | 旧口径 | 新口径 | 差异 |
|---|---|---|---|
| base | 19.970（953871 tok） | 19.970（951770 tok） | <0.001 |
| A1 | 20.406（953871 tok） | 20.405（951770 tok） | 0.0006（0.003%） |

因此 10 组 ppl 可直接比较；A4 只能用新口径（AdaLoRA 带 labels forward 会报错），其 20.064 与上表同口径。审计指出的"旧口径可能低估 0.66%"理论上限未在实际数据中出现（旧值是 loss 按 token 数加权，权重与 token 数一致，数学上近似等价）。

### 4.7 loss 与 pass@1 不同步

A2 loss 最低（0.3278）准确率不最高；B1 loss（0.3666）低于 A1（0.3736），准确率却低约 3.8 点（对 A1 均值）。teacher-forced loss 衡量"给定标准前缀的下一 token"，自由生成任务必须用 pass@1 评测。

### 4.8 推理开销与 merge

全参模型推理最快（A6 评测 11.0 min/1319 题）；PEFT adapter 未 merge 时 1.7–3.5 倍慢（A1 19.5 min、A3 DoRA 38.1 min），因为每次前向多算一次 adapter。DoRA merge 后评测降到 11.2 min（3.4× 加速），准确率 53.22%（未 merge 52.62%，差异在噪声内）——**部署前必须 merge，DoRA 的"推理慢"是未 merge 的假象**。

## 5. 失败与异常（写报告时保留）

| 现象 | 原因 | 处理 |
|---|---|---|
| B1 训练 28.5 min（异常） | GPU 被游戏抢占，tok/s 2600→644 | 记录并标注，不计入性能比较 |
| A3 评测 38 min（≈2 倍） | DoRA 未 merge，前向多算 weight norm | 补 merge 后评测（11.2 min） |
| **A4 第一版 47.76% 无效**（第二版修复前被终止，未评测） | ① `tfinal` 语义理解错导致裁剪窗口为空；② 训练循环未调 `update_and_allocate`（peft 不会自动剪枝） | 两处修复后重跑：剪枝成功（rank 32→16），有效结果 48.82% |
| A4 ppl 失败 | peft AdaLoRA 带 labels forward 访问 `trainable_adapter_name` 报错 | 改为手动计算 NLL（eval_ppl 已修） |
| A3 merge 评测失败 | DoRA merge 后权重为 float32，与 bf16 输入不匹配 | merge 后 `.to(bfloat16)`（已修，重跑完成） |
| B 组首次全部失败 | 命令行模式未传 `--model`，默认 HF id 连不上外网 | 显式传本地路径（已修） |
| 队列把 triton 警告误判为失败 | PS 5.1 `ErrorActionPreference=Stop` 把原生 stderr 当终止错误 | 改 `Continue`，只看退出码 |

## 6. 推荐配置

**单卡 12G / 0.6B / GSM8K SFT：LoRA r=16、all-linear、lr 1e-4、2 epoch。** 显存紧张时退化为 LoRA r=16 仅 MLP（与 A1 均值差 −0.34，参数 55%，遗忘最小之一）；AdaLoRA 已验证不划算（48.82%，−4.28，训练 2.6×）；DoRA 无收益且训练慢 68%；QLoRA 仅作显存保底。

## 7. 局限

- 单底座、单任务、2 epoch；只有 A1 有 2 个 seed（σ≈0.80），其余配置（含修正后的 A4）均 1 个 seed；1319 题 SE≈1.4 点，统计表述统一用"未观察到显著差异"；
- 未做 per-method lr sweep（LoRA 1e-4 / 全参 2e-5 为经验值），dev 200 题未用于逐方法调参；
- 遗忘用 ppl 代理，未测 C-Eval/MMLU 等下游能力；7 个配置的 ppl 来自旧口径（labels 版，953871 tokens），已用同模型对账证明与新版差异 <0.01%（见 4.6.1），但严格统一需重训产物；
- **判分器已知边界**：当前正则在 `#### N. 标题` 这类输出上会把 `N` 误当答案（实证 1 例：base id=7794 假阳性，影响 1/1319 ≈ 0.08 点）；为保持所有配置数字可比，本轮不改规则，若改规则需重跑全部评测；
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

## 9. 总结 bullet（v3 定稿数字）

- 在 Qwen3-0.6B-Base 上完成 GSM8K SFT 系统消融（LoRA rank、DoRA、AdaLoRA、QLoRA、全参、适配位置，共 9 组配置含全参 + 1 个第二 seed = 10 次训练），单卡 12G 全流程自建；最佳配置 pass@1 39.9%→53.7%，格式错误率 92.4%→1.9%。
- 发现"简单 LoRA r=16 与全参未观察到显著差异"（A1 两 seed 均值 53.11，全参 52.54；n=2，SE≈1.4 点），QLoRA 显存降 39% 但掉 2.8 点，AdaLoRA 修正剪枝后仍低 4.28 点且训练 2.6 倍——给出算力受限下的选型结论。
- 通过适配位置消融定位 MLP 层为数学推理关键：仅适配 MLP（55% 参数）与 A1 均值差 −0.34（1σ 内），仅 q,v 掉 3.8 点；并用通用语料 ppl 给出遗忘排序（MLP-only +1.0%、全参 +1.4%、rank64 +6.0%、AdaLoRA +0.5% 但任务最差）。
- 定位并修复 peft AdaLoRA 的两个静默失效点（`tfinal` 语义、缺少手动剪枝调度），用 kept-rank/平均 rank 监控验证剪枝确实发生（rank 32→16），建立完整实验基础设施（训练/评测/ppl/汇总脚本、配置化方法、日志与结果落盘），全部实验可复现。

## 10. 附录：A4 剪枝关键记录（训练日志未持久化，此处转录）

> 说明：A4 训练日志只存在于运行终端（`*.log` 被 .gitignore 忽略），以下关键行从运行输出转录；最终值已由审计方用适配器权重独立验证（196 个 `lora_E` 非零行 = 3136）。

```
step 110  kept-rank sum=5972  loss 0.9929
step 120  kept-rank sum=5692  loss 0.8987
step 200  kept-rank sum=4083  loss 0.4962
step 300  kept-rank sum=3301  loss 0.4789
step 400  kept-rank sum=3136  loss 0.4678
step 454  (最后一组) final avg rank=16.0 (target 16, init 32, modules 196)
```

- 剪枝窗口 [100, 404]（total_step=454、tinit=100、tfinal=50），deltaT=10；
- 保存的适配器张量仍是 init_r=32（20.19M 参数），但有效行 3136/6272 → 有效参数约 **10.5M**（精确 10,465,344，占 1.76%；按均匀折算约 10.1M），与 LoRA r16 同量级；
- 后续改进：训练日志落盘到 `results/*.log` 并纳入 git（或至少保存 kept-rank 曲线 CSV）。
