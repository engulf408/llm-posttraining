# 联合评审：RL 方案外部/科学完整性（task-54）

- 评审人：`auditor2`（外部/科学完整性；只读，只写本报告）
- 时间：2026-12-03 01:19（Asia/Shanghai）
- 对象：v2.2 plan/PREREG、DAPO full smoke、K12/E_business、gate-entry 后的方法/数据/成本协议、`configs/server/p3` 与 `rl_fix` 配置
- 结论：**有条件通过**。方向/实现/预注册基本齐；但 **full 阶段的数据口径（PPO/GRPO 用 B 还是 B_band）不一致**，以及 **DAPO vs GRPO 的 KL 混杂**，会直接推翻“方法差异”与“DAPO 适配”结论，必须在 full 前修。

---

## §0 四维评分

| 维度 | 分数 | 理由 |
|---|---|---|
| 合理性 | **3.5/5** | K12/E_business/预注册/统计总体自洽；扣分在 prompt 数据口径与 KL 混杂。 |
| 完整性 | **4/5** | DAPO full/LOO、abstention、K12、gate/预算都齐；缺 full 配置与 gate 配置的冻结一致性。 |
| 创新性 | **2.5/5** | DAPO-style adaptation + LOO + no-gold risk–coverage，是工程/应用贡献，不是新算法；表述已收窄。 |
| 可行性 | **4/5** | 100h cap 内可执行；补 1–2 个低成本控制即可，不推倒预算。 |
| **综合** | **3.5/5** | **有条件通过**；gate-entry 已批准，但 full 前必须修 P0。 |

---

## §1 业务 K12 proxy 边界

**成立的部分**：
- 明确 final-answer proxy，不声称 step-level 批改/真实课堂；
- GSM8K 主代理，MATH-500/LiveMath 标 OOD；
- K12_calib=200 来自 GSM8K train，A6 已见故 **K12 业务表排除 A6**；A2/BC/DPO/PPO/GRPO/DAPO 未训练 GSM8K；
- E_business=500 从 E-GSM8K 固定种子抽取；K12 与 E 交集 0；
- no-gold confidence（p_top；format/entropy 诊断；parse-fail 弃答；threshold_feasible 报告）；D2 只做通用 dev。

**P1（不推翻结论，但影响外推）**：
- 业务指标按 GSM8K 难度/年级分层；MATH/LiveMath 只作 OOD，不能合并成“K12 效果”。
- 业务表排除 A6 应写成脚本/报告断言（现已写 manifest note，建议再加断言）。
- K12_calib=200 的阈值 CI 会较大；报告阈值不确定性和 coverage CI。

---

## §2 方法/数据/算力公平性（P0）

### P0-1：PPO/GRPO 的 full 数据口径不一致

- `EXPERIMENT_PLAN_FINAL_20261202.md` 方法矩阵：
  - PPO = **B prompts**；
  - GRPO/DAPO = **B_band**。
- 但 gate configs：`ppo_06b_gate.yaml` 与 `grpo_06b_gate.yaml` 都用 **B_band**；
- `configs/server/p3/ppo_06b.yaml` / `grpo_06b.yaml` 仍用 **B.jsonl**；
- 这意味着 full 阶段可能在不同 prompt 分布上比较 PPO/GRPO/DAPO；PPO 若用 B（更难/全量），GRPO/DAPO 用 B_band（0.2–0.8），**方法差异与“筛题/难度”混在一起**，直接推翻“PPO/GRPO/DAPO 方法对比”。
- **必须 before full 冻结**：三选一并写入 plan/config/PREREG：
  1. PPO/GRPO/DAPO 全用 **B_band**（推荐；与 N1 预注册一致；gate 已用 B_band）；
  2. 全用 B（但 DAPO/GRPO 的 zero-var 高，需说明）；
  3. PPO 用 B、GRPO/DAPO 用 B_band，但**不把 PPO 放进方法主比较**，只作不同数据条件下的单独观察。
- 同时更新 `configs/server/p3/*.yaml` 或 full runner，避免 gate 与 full 数据不一致。

### P0-2：DAPO full 与 GRPO 的 KL 混杂

- DAPO full 设计 `kl_coef=0.0`（论文去掉 KL）；GRPO gate/full 配置 `kl_coef=0.02`。
- 因此 **DAPO vs GRPO 的差异 = 四机制 + KL 移除**，不是纯 DAPO 机制；DAPO LOO 只去 DS/clip/token/overlong，仍保留 KL=0，无法把 KL 效应拆出来。
- 必须加一个低成本控制（1 seed 诊断即可）：
  - **GRPO + KL=0**（同 B_band、同 G=8、同 reward，仅 KL=0）；或
  - **DAPO + KL=0.02**（与 GRPO 同 KL，仅四机制）。
- 最终 plan 已写“DAPO+KL=0.02 稳定性对照”，但它没有进 §7 消融矩阵/预算；必须把它变成正式对照臂，或明确写“DAPO vs GRPO 含 KL 差异，不归因到四机制”。

---

## §3 DAPO 适配 + LOO 叙事

**成立**：
- DAPO full 实现了 DS fill batch、token-level total-token、overlong soft（带/不带 EOS）、clip-higher、KL=0；
- B_band 20 步 smoke：batch_fill=1.0、EOS=.75、KL=0、overlong 带 EOS 71、zero-var=0、reward=.36；gate-entry 已有证据；
- LOO 矩阵 4 臂（−DS/−clip/−token/−overlong）已写；DS 控制（GRPO+同过滤/同 token）已写；
- token-level 不再是 no-op（已实现 total-token），负结果/无效机制会如实报告。

**P1**：
- DAPO LOO 4 臂 ×1 seed 只能做“机制方向诊断”，不能做强显著；报告必须标 1 seed/诊断。
- `DAPO − clip-higher` 和 `DAPO − token-level` 若与 full 无差异，如实写“未观察到贡献”。
- 不要写“四机制全部有效/完整复现 DAPO”；只写 DAPO-style adaptation。

---

## §4 统计/预注册/negative result

**成立**：
- primary pass@1（E 四 benchmark）/ business K12 coverage；MDE 1.5pp/2.0pp；paired bootstrap 10,000；E 只评一次；技术/业务冲突并列；失败/负结果保留；
- 2 seed 起步；DAPO LOO 1 seed 诊断；DPO/PPO/GRPO/DAPO gate 数值化；
- negative result 口径（token-level no-op/DS filter/overlong proxy/gate fail）已写。

**P1**：
- 2 seed 只有 1 df；MDE 已预注册，报告要按预注册判定，不因 secondary 改主结论。
- business coverage 的 CI/MDE 要在 `eval_risk_coverage` 输出中落盘；`aggregate_stats.py` 只处理 pass@1。
- K12_calib=200 的阈值选择不确定度要报告。

---

## §5 机制 vs 筛题/算力

- **筛题**：DAPO DS vs B_band；Stage3 有 **GRPO+同过滤/同 token** 控制，方向正确；报告要列 effective prompt 分布、kept/dropped tokens。
- **算力**：equal generated-token 主口径；DPO/BC 数据生成 token、PPO/GRPO/DAPO rollout、DAPO dropped 都计入；这是正确的。
- **仍未控制**：
  - PPO/GRPO/DAPO 的 prompt 分布（P0-1）；
  - DAPO vs GRPO 的 KL（P0-2）；
  - PPO G=4 vs GRPO/DAPO G=8 是方法定义，报告即可，但不要写“同配置”。

---

## §6 最小补充实验集（低成本、能支撑结论）

1. **冻结 full prompt 口径（P0-1，无 GPU/仅配置）**：PPO/GRPO/DAPO 全用 B_band；更新 `configs/server/p3/*` + plan/PREREG；gate 已用 B_band，与 full 对齐。若坚持 PPO=B，则 PPO 不进入方法主比较。
2. **GRPO + KL=0 控制（1 seed，低成本）**：与 GRPO 完全相同，仅 `kl_coef=0`；用于拆 DAPO vs GRPO 的 KL 效应。或 **DAPO+KL=0.02** 1 seed。
3. **DAPO LOO 4 臂**：按现有预算执行（1 seed 诊断）；不做更多。
4. **K12/E_business**：已就绪；无需新 GPU 实验；补阈值 CI/ECE 报告。
5. **abstention**：SFT/GRPO/DAPO 三个 baseline；按现有预算；不需加 A6。
6. **可选**：DAPO+KL=0.02 若与 GRPO+KL=0 二选一，优先 GRPO+KL=0（直接回答“去掉 KL 是否解释 DAPO 增益”）。

预算影响：加 1 个 GRPO+KL=0 1 seed ≈ 2–4h；通过砍 LOO 2 臂/评测或 abstention 300→200 可保持在 100h cap 内；主方法 2 seed 不砍。

---

## §7 结论

**有条件通过**：
- K12 proxy、DAPO full/LOO、预注册/统计、negative result、gate-entry 都基本成立；
- 但 **full 前必须修 P0-1（PPO/GRPO/DAPO prompt 数据口径）与 P0-2（DAPO vs GRPO KL 混杂）**，否则“方法差异 vs 数据/算力”和“DAPO 适配”结论不成立。
- 修完后可进入 full；full 结果出来再 final sign-off，不是现在。

> 一句话：方案已经能把“跑现成 DAPO”讲成“小模型适配 + LOO + 诚实 no-op + no-gold 弃答”，但 **PPO/GRPO 的 full 数据配置与 gate 不一致、DAPO 与 GRPO 的 KL 不同** 是当前最可能让结论不一致的两处；各补一个低成本控制/一次配置冻结即可。
