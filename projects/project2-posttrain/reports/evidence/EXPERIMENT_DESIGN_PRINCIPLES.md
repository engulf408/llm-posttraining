# 实验设计原则与最小充分实验集（v2.3.2，零 GPU）

> 用户新增硬约束（2026-12-03）：实验设计清晰合理、能得到预期结论；不做无意义/重复实验；消融有效但不冗杂；不同数据集必须有合理原因。
> 本文件为 v2.3 的补充约束；与 v2.3 冲突处，以更严格者为准。当前不跑任何 gate/full。

## 1. 五条硬约束

1. **每个实验必须能回答一个 RQ**：没有 RQ、对照、判定指标的实验不做。
2. **每个实验必须有预期结论和失败解释**：支持/反驳/不确定，事先写清。
3. **禁止重复实验**：已有 SFT 14 adapter、P5 结果不重跑；E 只评一次；D1 不重复调参。
4. **消融最小充分**：只保留能拆开主差异的臂；LOO 1 seed，不做 LOO 多 seed。
5. **数据集角色唯一**：同一数据不得既训练又调阈值又报主结果；每个数据集写清“为什么是它”。

---

## 2. 实验矩阵（每个实验只回答一个问题）

| 实验 | 回答的 RQ | 自变量 | 对照 | 预期结论 | 失败如何解释 | 是否保留 |
|---|---|---|---|---|---|---|
| Gate | 链路能否学 | 4 方法 40–50 步 | SFT D1 | reward 非 0、EOS/KL 正常 | 实现/优化问题，不进入 full | 保留 |
| Full 主表 | RQ1 | DAPO vs GRPO/PPO/SFT | 同 B_band、同起点、同 E | DAPO 方向性提升或 null | 容量/奖励稀疏/方法无效 | 保留 2 seed |
| DAPO LOO | RQ2 | 去掉 DS/clip/token/overlong | DAPO full | 至少一个机制非 no-op | 机制冗余或相互抵消 | 保留 4 臂，1 seed；预算紧砍到 2 |
| KL 控制 | RQ2 混杂 | GRPO+KL0 | GRPO/DAPO | 拆出 KL 贡献 | DAPO 差异来自 KL | 保留 1 seed |
| DS 控制 | RQ2 混杂 | GRPO+同过滤/同 token | GRPO/DAPO | 拆出筛题/采样贡献 | DAPO 差异来自筛题 | 保留 1 seed |
| Abstention | RQ3 | SFT/GRPO/DAPO + K12 τ | E_business | 三臂 coverage/wrong-accept 差异 | 置信度不可用/阈值不可行 | 保留，300→200 可砍 |
| 1.7B | RQ4 | 0.6B 结论是否外推 | 1.7B DPO/GRPO | 只作边界，不进主结论 | 容量/数据不匹配 | 不在 Tier-1，默认不做 |

说明：

- PPO G=4 与 GRPO/DAPO G=8 的 token 差异，用 PPO 500 步 / 其他 250 步对齐；实际 token 由 ledger 记录。
- DPO/BC 的离线生成 token 计入 equal-token；不另做“相同 step”伪公平比较。
- 不增加 PPO G=8、KL=0.02 等探索臂，除非 gate 显示 PPO 异常；这些是诊断，不是主实验。

---

## 3. 数据集角色与理由

| 数据 | 角色 | 为什么是它 | 不拿来做什么 |
|---|---|---|---|
| A（OT3） | SFT 主训练 | 覆盖 K12 数学题型，token 预算可控 | 不做 RL prompt |
| B（DeepMath） | RL prompt 池 | 难度高于 GSM8K，适合 RL 探索 | 不做 SFT 主训练 |
| B_band | B 的难度带 | 去掉全对/全错，减少 zero-var | 不做 SFT/DPO |
| C（DeepMath held-out） | SFT 选型 dev | 题级 held-out，避免训练泄漏 | 不做 RL 选型 |
| D1 | RL 选型/早停 | 与 D2 同源但独立 | 不做阈值校准 |
| D2 | 通用对照 | 只做诊断，不参与决策 | 不做 SFT、不做 τ |
| K12_calib | K12 τ 校准 | 来自 GSM8K train，贴近业务分布 | 不做 E 主表 |
| E_gsm8k / MATH / Symbolic / LiveMath | 最终 test | 覆盖分布内、OOD、符号、竞赛 | 不参与训练/选型/阈值 |
| E_business | 业务主表 | E-GSM8K 固定 500 子集，算力可控 | 不当全量 E |
| F（Wikipedia-zh） | PPL | 只查语言建模遗忘 | 不当正确率 |
| A6 | 数据源对照 | GSM8K 自然 token vs OT3 同预算 | 不进 K12 业务表 |

关键边界：

- A6 已见过 GSM8K train，所以 K12/E_business 业务表排除 A6；
- K12_calib ∩ E = 0；K12_calib ∩ E_business = 0；
- D1/D2 不混用；E 只评一次；
- 1.7B 只做 Tier-2 边界，不与 0.6B 主结果混表。

---

## 4. 预期结论模板

每个实验报告必须写：

```text
支持：Δ≥MDE 且 CI 不含 0，方向一致
反驳：Δ≤−MDE 且 CI 不含 0，方向相反
不确定：CI 跨 0 或 |Δ|<MDE，不下结论
```

禁止：

```text
2 seed 写“显著”
LOO 1 seed 写“机制显著”
E 多次评测后挑最好
把 no-op 写成“有效”
```

---

## 5. 复杂度预算

- 主表：SFT + BC + DPO + PPO + GRPO + DAPO = 6 行；
- 控制：GRPO+KL0、GRPO+DS control = 2 行；
- 消融：DAPO LOO 4 臂，预算紧砍到 2 臂；
- abstention：SFT/GRPO/DAPO = 3 行；
- 总计不超过 **15 个训练/评测单元**；超过则砍 LOO，不砍主方法 2 seed。

---

## 6. 删除/不做的实验

- 不重跑 Project 1 的 SFT 14 adapter；
- 不重跑已有 P5/C 结果；
- 不给 DAPO LOO 做 2 seed；
- 不增加 1.7B full；
- 不做无 RQ 的“多 G / 多 KL / 多 lr”搜索；
- 不对 E 做多次评测或挑 checkpoint；
- 不把 A6 放进 K12 业务表。


## 7. 单元口径与重复控制（task-66 P0 关闭）

### 7.1 单元定义

- **1 单元 = 1 个方法行**，不是 1 个 run；seed 是统计重复，不计单元。
- 行数：主表 SFT/BC/DPO/PPO/GRPO/DAPO = 6 行；控制 GRPO+KL0/GRPO+DS = 2；LOO 4；abstention 3；合计 **15 行**。
- 实际 run 数：主方法训练 4×2 seed=8（SFT 只评、BC 复用）；控制 2×1 seed=2；LOO 4×1=4；abstention 3=3；合计 **17 runs**；SFT 只评测、不训练。

### 7.2 seed 规则

- 主方法：2 seed（42/43）；
- GRPO+KL0、GRPO+DS control：**仅 seed42**；
- LOO：仅 seed42；
- abstention：seed42；
- E/pass@8/aggregate 必须标注 seed 数不一致。

### 7.3 BC 复用

- 旧 BC：A2 + B chosen + 旧 P3 配方，结果 0.6194；
- 若新 BC 协议相同：**复用旧 BC**，不重训；`BC_REUSE=1` 默认，`BC_ADAPTER=/workspace/outputs/p3_bc_06b`；
- 若协议不同：只补差异 seed，并在报告写“为什么不重复”。

### 7.4 其他冻结

- PPO 500 步 = 近似 equal-token，不是精确等算力；报告必须写实际 tokens。
- 本次 full 不跑 pass@8（用户 2026-12-03 决定，去掉 vLLM）；不得写成 pass@8 已完成。
- RQ3：仅 DAPO/GRPO **vs SFT**；不写“其他方法”。
- A（OT3）理由改为“公开数学长 CoT，SFT 主训练；K12 只由 GSM8K 代理”。
- E 只评一次；E_business=500 固定；A6 不进 K12。


## 8. 执行顺序（2026-12-03 用户确认）

```text
gate PASS
-> 补 C dev：d1_qwen17b_lora_r16_seed44_C
-> C 文件存在且非空
-> 才允许 full
```

`run_rl_full.sh` 已加 C 文件 guard；C 缺失时直接 fail，不会启动 full。
