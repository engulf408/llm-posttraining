# RL 阶段诊断（2026-11-30）

> 目的：回答“为什么 RL 没有稳定提升”，并把 **PPO 全 0** 从“方法失败”纠正为“实现未验证”。
> 方式：**只读代码/配置 + 现有训练/评测记录**；未重跑 GPU、未修改训练逻辑。
> 机器可读结果：[`../results/aggregated/RL_DIAGNOSIS_20261130.json`](../results/aggregated/RL_DIAGNOSIS_20261130.json)

## 0. 结论摘要

| 方法 | 诊断结论 | 证据强度 |
|---|---|---|
| **PPO** | **实现与冻结设计不一致**：设计要求 G=4、KL=0.02；代码无 ref/KL、每 prompt 单样本。全 0 只能说明 **PPO 实验未验证**，不能说明 PPO 方法失败 | 强（代码/配置可直接核对） |
| **DPO** | 不是数据脏：同批 chosen 的 BC 仍有 0.6194；但 DPO 后 GSM8K 0.6156→0.2676、1.7B 0.7862→0.4261。现有证据指向 **配方/目标/超参**，根因未定位 | 中（有结果，无 margin/lr/β 诊断） |
| **GRPO** | zero-var 远高于 iid 期望：0.6B 0.522 vs 0.129，1.7B 0.468 vs 0.122；大量 prompt 整组全对/全错，rollout 没有学习信号 | 强（现有 record + 概率计算） |
| **统计** | 除 A1 外基本单 seed；A2 以 300 dev 多 4 题被选中（SE≈1.8 点）；设计承诺的等算力/3 lr 调参未执行/未报告 | 强（文件与记录可核对） |

## 1. PPO：先证明实现正确，再谈方法

### 设计 vs 实现

| 项 | 冻结设计（v0.5.3 §3.4） | 实际代码/配置 |
|---|---|---|
| 每 prompt 采样数 | **G=4** | `generate` 未设 `num_return_sequences`，实际 **1 条** |
| KL | **KL=0.02** | `train_ppo.py` **无 ref model、无 KL 项** |
| GAE | γ=1, λ=0.95 | `ppo.py` 有 GAE，代码层面存在 |
| clip/value/entropy | 0.2 / 0.5 / 0.01 | 配置中存在 |
| 预算 | 4h/臂 | 实际 **55.4min**、131 步 |

这意味着：

- PPO 全 0 **不能写成“PPO 方法失败”**；
- 更准确的表述是：**PPO 实验未按设计跑通，方法结论未验证**；
- 需要先修实现，再做 20–50 步 gate，而不是继续跑 250 步。

### 必须补的诊断

1. 每步记录：reward、输出长度、EOS 率、entropy、ratio/clipfrac、value loss/EV；
2. 先 20–50 步确认 reward 非恒 0、EOS 率不是 100%、policy 不是立刻坍缩；
3. 加 ref/KL 与 G=4 后，再谈 PPO 是否适合本任务。

## 2. DPO：不是数据脏，是目标/配方问题未定位

### 关键证据

| 观察 | 含义 |
|---|---|
| DPO 训练偏好 acc_last20 **0.85** | 在训练分布内能分开 chosen/rejected |
| GSM8K 0.6156→**0.2676**；1.7B 0.7862→**0.4261** | 下游能力大幅下降 |
| PPL 16.475→**16.478**（几乎不变） | 不是“语言建模整体崩了” |
| BC 用同一批 chosen：**0.6194** | 偏好数据本身不脏；问题在 DPO 目标/优化 |
| 配置：lr **5e-5**、β **0.1** | DPO 常用 lr 更低；β 偏小 |
| 无 margin/Δlogp/长度曲线、无 SFT replay、无 dev 早停 | 无法定位且容易过优化 |

### 最可能的配方问题（按优先级）

1. **lr 5e-5 偏高**：偏好 margin 很快拉开，但策略偏离 SFT 推理分布；
2. **β=0.1 偏小**：对 reference 的约束弱，容易过优化；
3. **pairs 只来自“有对有错”的中档题**：全错/全对 prompt 被筛掉，训练分布窄；
4. **序列级偏好只监督最终答案**：不能定位中间推理错误；
5. **无 SFT replay / 无 dev 早停**：训练 acc 上升，benchmark 可能早已下降。

### 下一步（先诊断再重跑）

- 从现有 DPO checkpoint 取 3 个点（早/中/晚）在数学 dev 上评测；
- 记录 chosen/rejected 的长度、格式、margin、Δlogp；
- lr/β 小网格：lr {5e-7, 5e-6} × β {0.1, 0.3}，混 20–50% SFT replay，按 dev 早停；
- 若仍无提升，把 DPO 定位为“偏好对齐方法”，不用于数学能力提升。

## 3. GRPO：奖励信号不是“稀疏”，而是“按题聚类”

用 reward_mean 做 Bernoulli-iid 期望：

| 模型 | reward_mean | 实际 zero-var | iid 期望 zero-var |
|---|---:|---:|---:|
| 0.6B | 0.226 | **0.522** | 0.129 |
| 1.7B | 0.231 | **0.468** | 0.122 |

实际 zero-var 是 iid 期望的 **3.8–4.0 倍**，说明：

- 不是“每题随机对错”；
- 而是**按 prompt 聚类**：大量题整组全对/全错；
- 这些 group 的 advantage 全 0，rollout 白跑；
- 0.6B 仅约 4,000 条 rollout，1.7B 约 2,000 条，有效梯度更少。

### 设计层面的冲突

冻结设计允许 **N1 静态筛选**（只保留 pass rate 0.2–0.8 band），并在训练中**禁止 dynamic sampling**。  
实际训练直接用 B 组 prompts，没有按 band 过滤，因此 zero-var 高；这不是 GRPO 公式错，而是 **prompt 难度分布 + 预算**问题。

### 建议

1. 先统计 B 组 prompt 的 SFT pass rate，按 0.2–0.8 过滤；
2. 再增加 rollout/步数（至少 2–3×）；
3. 记录每步 zero-var、reward、长度、KL；
4. 先跑 0.6B，有稳定信号再上 1.7B。

## 4. 统计与协议偏离（必须写进报告）

1. **单 seed**：仅项目 1 A1 有 2 个 seed；项目 2 基本全单 seed；
2. **A2 选择**：300 dev 上 0.1133 vs 0.1000（多 4 题，SE≈1.8 点），只能算“按规则选代表”，不能算显著更优；
3. **预算**：设计 4h/臂；实际 DPO 34.8min、PPO 55.4min、GRPO 157.8min；
4. **调参**：`configs/server/tuning/` 12 个模板未产生结果；
5. **证据**：多数 P5 原始 preds 未回传；同一 A2 的 0.6065/0.322 是修复 pass@1 bug 前口径，最终采用 0.6156/0.348；
6. **PPO 表述**：从“方法失败负结果”改为“实现未验证/实验未跑通”。

## 5. 最终判断

- **SFT/PEFT**：工程闭环，主要缺统计强度；
- **DPO**：明确负向，但根因未定位，不能把“离线目标不适合”当结论；
- **PPO**：实现未按设计验证，不能归因于方法；
- **GRPO**：标准实现，但被 zero-var 和 rollout 预算卡住；
- **因此**：当前不是“RL 方法被证伪”，而是“RL 配方/实现/预算尚未达到可下结论的条件”。

## 6. 复现

```powershell
cd projects/project2-posttrain
E:\anaconda\envs\qwen\python.exe scripts\diagnose_rl.py
E:\anaconda\envs\qwen\python.exe -m pytest tests -q
```

数据来源：`results/aggregated/final_summary.json`、`FINAL_RESULTS_20261130.md`、`BUGS_AND_LESSONS.md`、`src/train_ppo.py`、`configs/server/p3/ppo_06b.yaml`、`configs/server/p3/dpo_06b.yaml`。
