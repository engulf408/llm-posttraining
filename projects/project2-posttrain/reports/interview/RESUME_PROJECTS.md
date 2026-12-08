# 简历项目经历：项目 1 + 项目 2

> 用途：一页简历 / 技术岗项目经历。
> 原则：项目 2 放前，体现实验体系与决策；项目 1 放后，体现 SFT/PEFT 基本功与负结果分析。
> 数字均来自项目 1 `README.md` 与项目 2 `FINAL_RESULTS_SUMMARY_20261207.md`。

---

## 项目 2｜Qwen3 0.6B/1.7B 数学推理后训练与 RL 方法判断

**个人项目｜2026.10–2026.12**

技术栈：Python / PyTorch / HuggingFace / PEFT（LoRA, DoRA, QLoRA）/ DPO / PPO / GRPO / DAPO / math_verify / paired bootstrap

- 搭建可预注册的后训练实验体系：SFT 选型 → DPO/PPO/GRPO/DAPO 7-arm 对比 → gate → E-once；预注册 MDE 1.5pp、paired bootstrap（10k），让“未观察到差异”成为提前写好的判定，而不是事后解释。（2 seed 关键 RL · 4 benchmark · E 2,519 题 · 100 GPU·h 预算内）
- 完成主结果与迁移分析：E 上 DAPO 40.84% vs GRPO 40.62%，Δ=GRPO−DAPO −0.22pp、95% CI 跨 0；B_band held-out 上 DAPO−SFT +5.63pp，迁移到 E 仅 +1.28pp，据此判定 RL 学到的是分布内适配而非通用推理，输出 no-go 决策。
- 修复 verifier 病态 LaTeX 触发的 sympy 死锁：定位到具体 batch，改用 subprocess 硬超时，held-out 评测从 96/204 卡死恢复到 204/204；将 PPO s42 退化、s43 挂死隔离为 invalid + protocol deviation，避免污染方法结论。

可选第 4 条（空间够时放）：

- 补充 1.7B 方向性检查：E_math500 DAPO 52.4% vs GRPO 51.0% / SFT 49.8%；仅 100 步 / G=4 / 单 seed，明确作为边界，不作容量结论。

---

## 项目 1｜Qwen3-0.6B GSM8K SFT / PEFT 消融实验

**个人项目｜2026**

技术栈：Python / PyTorch / Transformers / PEFT（LoRA, DoRA, AdaLoRA, QLoRA）/ bitsandbytes / GSM8K

- 设计并完成 Qwen3-0.6B 的 GSM8K SFT/PEFT 消融：覆盖 LoRA r16/r64、DoRA、AdaLoRA、QLoRA、全参，以及 q/v、attention、MLP 三类 target module，共 9 组配置 + A1 重复 seed（10 个训练 run），统一 generation pass@1、格式错误率、通用 PPL、训练时长/显存评测。
- 发现 SFT 的首要收益是格式对齐：base GSM8K 39.88%、92.4% 输出缺 `####`、平均长度 291；LoRA r16 后 53.68%、格式错误率 1.9%、平均长度 128；A1 两 seed 均值 53.11%、σ≈0.80，1319 题 SE≈1.4pp。
- 在 n=1319 / SE≈1.4pp 下未观察到 LoRA r16/r64、DoRA、全参的稳定差异；AdaLoRA 48.82%（较 A1 均值 −4.28pp，约 3×SE，训练 2.6×）为负结果；QLoRA 峰值显存 3.58GB（−39%）但 50.34%（−2.77pp），形成明确的显存—效果权衡；只加 MLP 52.77%，而只加 attention / q,v 分别 50.95% / 49.36%，说明 target module 选择比 rank 更关键。

---

## 紧凑版（每个项目 2 条）

### 项目 2

- 搭建预注册后训练实验体系：SFT 选型 → DPO/PPO/GRPO/DAPO 7-arm → gate → E-once；MDE 1.5pp + paired bootstrap 10k + 2 seed，E 2,519 题、100 GPU·h 预算内。
- E 上 DAPO 40.84% vs GRPO 40.62%（Δ=GRPO−DAPO −0.22pp，CI 跨 0），held-out +5.63pp 未迁移到 E（+1.28pp），输出 no-go；修复 verifier 卡死使 held-out 从 96/204 恢复到 204/204，并将 PPO 失败隔离为 invalid。

### 项目 1

- 完成 Qwen3-0.6B GSM8K SFT/PEFT 消融：9 组配置 + A1 重复 seed，覆盖 LoRA r16/r64、DoRA、AdaLoRA、QLoRA、全参与 target module；统一 pass@1 / 格式 / PPL / 效率评测。
- base 39.88% → A1 53.68%，格式错误 92.4% → 1.9%，长度 291 → 128；LoRA/DoRA/全参在 SE≈1.4pp 下未观察到稳定差异，AdaLoRA −4.28pp、QLoRA −2.77pp 作为负结果/权衡报告。

---

## 不要写

```text
✗ DAPO 显著优于 GRPO
✗ RL 无效
✗ held-out 提升 = E 提升
✗ 1.7B 证明容量
✗ LoRA 一定优于全参
✗ AdaLoRA 有效
✗ QLoRA 效果更好
```
