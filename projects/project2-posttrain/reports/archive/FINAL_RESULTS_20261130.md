# 项目 2.0 最终结果汇总（4090 P1–P5 + A100 1.7B GRPO）

> 生成时间：2026-11-30。数据来源：`results/aggregated/P1_P5_summary.md`（4090 自动汇总）、`artifacts/server/a100/`（A100 GRPO + 评测；入库副本 `results/aggregated/a100/`）。
> 注意：PPO 全 0 是**实现未按设计验证**（无 ref/KL、每 prompt 单样本 vs 设计 G=4/KL=0.02），不能写成“PPO 方法失败”；DPO 未带来正向收益；不写“方法有效/规模有效”。详见 `RL_DIAGNOSIS_20261130.md`。

## 图表

图表目录：[`figures/README.md`](figures/README.md)

| 图 | 文件 |
|---|---|
| Phase A PEFT/SFT 选型 | [`figures/fig1_p1_peft_cdev.png`](figures/fig1_p1_peft_cdev.png) |
| P5 0.6B 方法对比 | [`figures/fig2_p5_06b_methods.png`](figures/fig2_p5_06b_methods.png) |
| 1.7B D1/DPO/GRPO | [`figures/fig3_p5_17b_compare.png`](figures/fig3_p5_17b_compare.png) |
| pass@1 vs pass@8 | [`figures/fig4_pass1_pass8.png`](figures/fig4_pass1_pass8.png) |
| PPL | [`figures/fig5_ppl.png`](figures/fig5_ppl.png) |

## 1. P1 Phase A：0.6B SFT / PEFT 选型

| arm | 方法 | C dev pass@1 | format |
|---|---|---:|---:|
| A1 | LoRA r16 | 0.1000 | 0.5867 |
| **A2（选中）** | LoRA r64 | **0.1133** | 0.5733 |
| A3 | DoRA r16 | 0.1133 | 0.5833 |
| A4 | QLoRA r16 | 0.0967 | 0.4500 |
| A6 | GSM8K | 0.1000 | 0.6967 |
| A6′ | OT3 同 token 子采样 | 0.0967 | 0.5767 |
| D1 | 1.7B LoRA | 0.1200 | 0.5100 |

- A2/A3 pass@1 并列；按规则选 A2。
- A1 681 步 / 62.7min / peak 5.45GB；A3 101.5min / peak 5.46GB；D1 61.8min / peak 7.77GB。

## 2. P3：0.6B RLHF

- 偏好对：vLLM 对 B 组 5000 prompts × k=8 自采样，**2,655 对** format-matched。
- DPO：331 步 / 34.8min / loss 0.668→0.072 / acc_last20 **0.85**。
- GRPO：250 步 / 157.8min / reward_mean **0.226** / zero-var **0.522**。
- PPO：131 个有效更新步 / 55.4min；**实现与冻结设计不一致**（无 ref/KL、每 prompt 单样本 vs 设计 G=4/KL=0.02），全 0 说明实验未跑通/未验证，不能归因于 PPO 方法。
- BC：166 步 / 14.8min / last loss 0.360。

## 3. P5：公开评测（pass@1，0.6B/1.7B）

| arm | GSM8K (1319) | MATH-500 (500) | GSM-Symbolic (500) | LiveMathBench (200) |
|---|---:|---:|---:|---:|
| selected SFT (A2) | **0.6156** | 0.348 | 0.578 | 0.080 |
| DPO 0.6B | 0.2676 | 0.162 | 0.196 | 0.060 |
| GRPO 0.6B | **0.6224** | 0.366 | 0.546 | 0.075 |
| PPO 0.6B | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| BC 0.6B | 0.6194 | 0.390 | 0.554 | 0.080 |
| D1 1.7B | **0.7862** | 0.484 | **0.772** | **0.105** |
| P4 1.7B DPO | 0.4261 | 0.250 | 0.386 | 0.045 |

pass@8（GSM8K / MATH-500）：

| arm | GSM8K pass@8 | MATH-500 pass@8 |
|---|---:|---:|
| selected SFT | 0.8461 | 0.558 |
| GRPO 0.6B | **0.8560** | 0.598 |
| DPO 0.6B | 0.5830 | 0.408 |
| PPO 0.6B | 0.00076 | 0.0020 |

PPL（F 组）：

| arm | PPL |
|---|---:|
| selected SFT | 16.475 |
| GRPO | 16.451 |
| DPO | 16.478 |
| BC | 16.815 |
| PPO | 17.301 |

## 4. A100：1.7B GRPO（本次最后一块）

- 起点：A100 上重训 D1 1.7B SFT（同配置/数据/seed）；
- GRPO：**250 步 / 7,330.6s（约 2.04h）/ peak 7.57GB**；
  - reward_mean **0.231**；
  - zero_var_rate **0.468**；
  - last loss ≈ -3.4e-4；
- 评测（A100，HF generate）：
  - **GSM8K pass@1 = 0.7703**，format 0.9962；
  - **MATH-500 pass@1 = 0.5260**，format 0.854。

### 1.7B 对比

| arm | GSM8K | MATH-500 |
|---|---:|---:|
| D1 SFT | 0.7862 | 0.484 |
| P4 1.7B DPO | 0.4261 | 0.250 |
| **1.7B GRPO** | **0.7703** | **0.526** |

结论：1.7B 上 **DPO 明显破坏能力**；**GRPO 在 MATH-500 上高于 D1，GSM8K 略低**；没有“GRPO 全面优于 SFT”的证据。

## 5. 结论边界

- PPO 全 0：实现与设计不一致，属于**实验实现未验证**，不能写成“PPO 有效”，也不能写成“PPO 方法失败”；
- DPO 在 0.6B/1.7B 都低于 SFT/GRPO/BC，说明该偏好数据/离线目标不适合本设置；
- GRPO 与 SFT/BC 接近，pass@8 略高，但 0.6B pass@1 只高约 0.7 个点，需谨慎表述；
- 1.7B GRPO 的 GSM8K 0.7703 低于 D1 0.7862，MATH-500 0.526 高于 D1 0.484，属于混合结果；
- 不写“SOTA/首次/人类偏好对齐/规模有效”。


## 6. 实验协议与统计限制

- **单 seed**：项目 1 仅 A1 有 2 个 seed（53.68/52.54，均值 53.11）；项目 2 基本全部单 seed；
- **A2 选择**：300 dev 上 A2 0.1133 vs A1 0.1000，只多 4 题（SE≈1.8 点），是“按规则选代表”，不是显著更优；
- **预算偏离**：设计为 4h/臂；实际 DPO 34.8min、PPO 55.4min、GRPO 157.8min；`configs/server/tuning/` 的 12 个配置未执行/未产出；
- **PPO 实现**：设计要求 G=4、KL=0.02；实际代码无 ref/KL、每 prompt 单样本，因此 PPO 全 0 只能作为“实现未验证”，不能作为 PPO 方法负结果；
- **DPO 根因未定位**：训练偏好 acc 0.85，但 GSM8K 0.6156→0.2676；PPL 几乎不变（16.475→16.478），BC 用同批 chosen 仍 0.6194；缺 margin/β/lr/长度诊断；
- **证据口径**：同一 A2 的 0.6065/0.322 是修复 pass@1 tuple bug 前的自动聚合；最终采用修复后的 0.6156/0.348；多数 P5 原始 preds 未回传，仅保留聚合 JSON。
