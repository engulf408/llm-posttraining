# 外部/科学审查：RL 数据、评测与消融可信度（task-36）

- 审查人：`auditor2`（独立外部/科学审查；只读代码/设计，只写本报告）
- 时间：2026-12-02 10:48（Asia/Shanghai）
- 对象：`docs/design/项目2.0_v2.1_业务与DAPO_20261202.md`（v2.2 §11）、`projects/project2-posttrain/reports/EXPERIMENT_PLAN_V2.md`、`scripts/eval_risk_coverage.py`、`scripts/make_d1_d2.py`、`src/dapo.py`、`src/train_grpo.py`、`RL_FIX_PLAN.md`
- 目标：从外部视角审查**数据/评测/消融能否支撑结论**，重点不是“有没有实验”，而是“实验差异能否归因到方法，而不是数据/算力/阈值/指标选择”。
- 边界：未跑 GPU、未改代码/设计；只新增本报告。

---

## §0 结论与四维评分

### 0.1 结论

**有条件通过（当前 v2.2 设计可进入 gate 准备；结论层还有 2 个 P0 会推翻业务/方法归因，必须先修）。**

- **通过的部分**：
  - K12 业务已收窄为 final-answer proxy（GSM8K 主代理，MATH/LiveMath 标 OOD）；
  - D1/D2 拆分、E 只评一次、no-gold confidence、SFT/GRPO/DAPO abstention baseline、DAPO LOO-2、equal generated-token、数值 gate、预算 76–98h ≤100 都已落地或写清；
  - DAPO 的 **DS = zero-var filtering variant、overlong = truncation proxy、token-level = no-op** 已在 §11.3 明确命名边界，不再冒充“完整 DAPO”，这是正确的科学态度。
- **仍会推翻结论的 P0**：
  1. **D2 与 K12 业务分布不一致**：D1/D2 来自 D dev（DeepMath 200 + MATH-train 100），而业务主代理是 GSM8K（小学/初中）。在 D2 上选出的 abstention 阈值 τ 直接拿到 E 的 GSM8K 子集上做 K12 业务指标，**存在明显的 domain shift**；当前设计没有 K12 校准集，risk–coverage 的“业务说服力”不成立。
  2. **缺少预注册的 primary metric / MDE / 结论判定规则**：2 seed 只有 1 df；E 只评一次是对的，但如果事先不写死“主指标是 pass@1 还是 business risk、差异多大算有意义、CI 重叠怎么写”，很容易出现“技术指标说 GRPO 好、业务指标说 DAPO 好、最后挑一个讲故事”的不一致结论。
- **次要但重要的 P1**：DAPO LOO 只做 DS/overlong 两臂、clip-higher 不做 LOO、DAPO DS 是 filtering variant；这些必须在报告中降级表述，不能写“四机制完整消融”。D2 只有 150 题，阈值 CI 偏大，建议 cross-fitting 或 K12 校准集至少 150–200。

### 0.2 四维评分（1–5）

| 维度 | 分数 | 理由 |
|---|---|---|
| **合理性** | **3.5/5** | 方法/数据/算力协议基本自洽；扣分在 D2→K12 的 domain shift、缺少预注册 MDE/结论标准。 |
| **完整性** | **4/5** | 数据、代码、gate、预算、abstention、LOO-2 基本齐；缺 K12 校准、random-drop 控制、clip-higher 归因说明。 |
| **创新性** | **2.5/5** | DAPO 适配 + LOO-2 + 诚实 no-op + no-gold risk–coverage，是工程/应用贡献，不是新算法；表述已收窄，合格但不宜拔高。 |
| **可行性** | **4/5** | 76–98h ≤100；代码/测试/gate 可执行；2 seed、DAPO LOO-2、abstention 300 题在预算内。 |
| **综合** | **3.5/5** | **有条件通过**：先补 K12 校准 + 预注册统计标准，再开 gate/结论。 |

---

## §1 K12 proxy 下 D1/D2/E 与 risk–coverage 的说服力

### 1.1 成立的部分

- **D1/D2 拆分**正确：D1 选型/早停，D2 只做阈值；`make_d1_d2.py` 用题级 key 断言 150/150 互斥（`D1_D2_manifest.json` 交集=0）。
- **E 只评一次**：D1/D2 选型、E 只报；没有 E 调参。
- **no-gold confidence**：`eval_risk_coverage.py` 的 `p_top = count_top/k`，`format_ok` 只用于 parse-fail，`answer_entropy` 只作诊断；gold 只在 accepted 后判正确——这是正确的 no-gold 设计。
- **threshold feasible 报告**：无可行 τ 时输出 `threshold_feasible=false` / `no_tau_at_target`，不用 coverage=0 冒充通过；这是加分项。
- **abstention baselines**：SFT/GRPO/DAPO 三个方法同协议；这是业务层归因的最低要求，已满足。
- **指标**：coverage/selective accuracy/wrong-accept/review/ECE/CI 口径清楚；risk–coverage 曲线可复算。

### 1.2 P0：D2 不是 K12 分布

- D dev 来源：DeepMath 200 + MATH-train 100（竞赛/较难）；D1/D2 从中拆。
- 业务主代理：**GSM8K（小学/初中）**；E 里的 K12 业务指标应主要看 GSM8K 子集。
- 在 D2（难分布）上选 τ，再在 E 的 GSM8K（易分布）上报 coverage/wrong-accept，**阈值与业务风险会系统性偏移**：难分布上“高置信”比例低、错误模式不同；E 的 coverage 可能被高估/低估，wrong-accept 也不可比。
- **修改（P0，低成本）**：
  1. 新增 **K12 校准集 K**：从 GSM8K train 中整题留出 150–200 题（不参与 A6/SFT/RL 训练；A2/RL 主线不用 GSM8K，A6 只作对照，需确认不混入），在 K 上选 τ；
  2. 报告 **D2-calibrated vs K12-calibrated** 两套阈值在 E-GSM8K 上的 coverage/wrong-accept，明确 domain shift；
  3. 业务主表用 **K12 校准阈值**；D2 只用于 RL 选型/通用阈值对照；
  4. 若不做 K12 校准，则只能写“在 DeepMath/MATH 难度上校准的阈值，K12 业务结论仅为探索”，不能写“K12 业务效果”。
- 这是当前**最能推翻业务结论**的 P0，优先级高于 DAPO 消融。

### 1.3 P1：D2 150 与 E 子集

- D2 150 题：阈值 CI 较大；建议 **cross-fitting（K-fold）** 或 K12 校准 200；报告阈值选择的不确定性。
- E 的业务指标只报 GSM8K 子集（或明确主代理），MATH/LiveMath 标 OOD；不要用全 E 混合算 coverage 当 K12。
- risk–coverage 的 target risk（如 0.05）要预注册；容差/CI 写清。

---

## §2 方法差异 vs 数据/算力差异

### 2.1 成立的部分

- 同 A2 起点、同 B prompt、同 verifier、同 E；DPO/BC 用同 SFT B 自采样数据；PPO/GRPO/DAPO 在线 B；**equal generated-token** 主口径（DPO/BC 数据生成 token、PPO/GRPO/DAPO rollout token、DAPO 丢弃 group token 都计入）。
- `train_grpo.py` 已记录 `zero_var_all`、`dropped_groups`、`dropped_groups_tokens`、`generated_tokens_total/kept`；这是正确的算力归因基础。
- DAPO DS 控制：Stage3 有 GRPO + 同 prompt 过滤/同 token 控制；这是必须的。
- 2 seed 起始；DAPO LOO 1 seed 诊断；主方法 2 seed——与预算匹配。

### 2.2 仍可能混淆的点（P1）

- **DPO/BC 数据生成 token 是否真的入账**：设计写了，但代码/汇总表要出每臂 actual generated tokens；否则 DAPO/GRPO 的 rollout 多、DPO/BC 数据生成少，读者无法判断是否 equal-token。
- **PPO G=4 vs GRPO/DAPO G=8** 是方法定义差异；报告要写“同 token 不同 G”，不要写“同配置”。
- **DAPO DS = filtering variant**：`train_grpo.py:146-172` 只过滤、不做 oversample 填满 batch；有效 batch 会变小、可能 skip 步。已改名 boundary 正确；但报告要写“filtering variant，非 DAPO 论文 DS”，否则方法差异与数据差异又混在一起。
- **DAPO overlong = truncation proxy**：只罚“无 EOS 且长度≥阈值”；带 EOS 的超长不罚；报告要写“truncation/length proxy，不是论文 overlong reward”。
- **clip-higher 无 LOO**：只有 full 配置；不能把 clip-higher 的贡献写进消融结论；只能写“full 配置包含 clip-higher，未单独归因”。

---

## §3 DAPO 适配 + LOO + 诚实 no-op 是否够创新

- **够“工程/应用贡献”，不够“方法创新”**：
  - DAPO 是公开方法；本项目的可辩护贡献是 **0.6B 有限算力适配 + LOO-2（DS/overlong）+ token-level no-op 诚实报告 + no-gold risk–coverage 业务层**；
  - §11.3 已写“proxy 若有效，只写 DAPO-style adaptation，不写复现四机制”；这个表述正确；
  - 面试/报告应写“DAPO-style adaptation + ablation + business evaluation”，不写“提出新算法/四机制完整复现”。
- **LOO-2 的边界**：
  - 只做 DS/overlong 两臂，clip-higher 留 full，token-level no-op 诊断；这足以支撑“两个关键机制的归因”，但不足以支撑“四机制消融”；
  - 报告中应写“Tier-1 LOO-2，不是完整 DAPO 消融”；不要把 LOO-2 写成“完整四机制”。
- **token-level no-op**：现有 `grpo.py` 已是 token-level；DAPO token-level 无法验证；写“no-op/不可归因”是正确负结果，不应作为创新点。
- **DS/overlong 是 proxy**：若 LOO 显示有效，只能写“zero-var filtering / truncation penalty 在该任务上有效”，不能写“DAPO 论文机制有效”。

---

## §4 2 seed/CI/MDE、E 只评一次、预注册结论标准

### 4.1 现状

- 2 seed；主表 paired per-question CI/MDE；E 只评一次；DAPO LOO 1 seed 诊断；D2 阈值+CI。
- 这些方向正确；但**缺少“预注册的 primary metric / MDE / 结论判定规则”**：
  - 主指标是 pass@1（E）还是 business risk（GSM8K）？
  - 2 seed 只有 1 df，MDE 多少？CI 重叠时写“未观察到显著差异”还是“方向一致”？
  - 技术指标（pass@1）与业务指标（coverage/wrong-accept）冲突时，以哪个为准？
  - DAPO 与 GRPO 的差异小于 MDE 时，是否还能写“DAPO 更好”？
- **风险**：E 只评一次是对的，但“一次”之后仍可以从多个指标里挑一个讲故事；必须在开跑前写死 primary/secondary/decision rule。

### 4.2 必须补（P0，低成本，纯文档）

1. **预注册主指标**：技术主指标 = E pass@1；业务主指标 = E-GSM8K 在 target wrong-accept 下的 coverage；两者分开报，不互相替代。
2. **MDE**：按 2 seed/paired bootstrap 估 MDE（例如 1.5–2.0 pp）；DAPO vs GRPO 差异 < MDE 写“未观察到显著差异”，不写“更好”。
3. **结论判定规则**：
   - pass@1：paired CI 排除 0 且 ≥MDE 才算“优于”；
   - 业务：coverage 在固定 wrong-accept 目标下比较，报 CI；
   - 若技术/业务冲突，写“技术指标 X，业务指标 Y，二者不一致”，不择一。
4. **E 只评一次**：E 不参与任何阈值/模型/消融选择；D1/D2/K12 各司其职；报告 E 使用次数=1。
5. **多重比较**：DAPO vs 多个 baseline、多 benchmark；至少标“探索性”，或对主指标做校正；不要把 8 个指标里最好的那个当主结论。

---

## §5 结论不一致风险

| 风险 | 现状 | 处理 |
|---|---|---|
| **D2 vs K12 分布** | D2 来自 DeepMath/MATH，业务主代理 GSM8K | **P0 加 K12 校准集**；两套阈值对照 |
| **指标切换** | pass@1/pass@8/format/PPL/business 多指标 | **P0 预注册 primary/secondary + MDE** |
| **数据/算力** | equal generated-token 已写；DPO/BC 数据生成 vs rollout | P1 出每臂 token 表；DS filtering 的 dropped token 计入 |
| **DAPO 命名** | §11.3 已写 DS/overlong proxy、token no-op | 报告严格用“DAPO-style adaptation”，不写完整复现 |
| **旧文档冲突** | `EXPERIMENT_PLAN_V2.md` 仍写 D dev 300 做 RL+阈值 | 归档/标记 superseded，以 v2.2 为唯一权威；否则团队结论不一致 |
| **2 seed** | 1 df；DAPO LOO 1 seed | 预注册 MDE；LOO 只作诊断；不写强显著 |

---

## §6 必须补项（P0/P1）

### P0（不做不能开 gate/不能下业务结论）

1. **K12 校准集**：从 GSM8K train 整题留出 150–200，作为 abstention 阈值校准；K12 主表用它选 τ；D2 仅作 RL/通用校准；报告两套阈值在 E-GSM8K 的 coverage/wrong-accept 差异。
2. **预注册统计标准**：primary metric、MDE、CI 方法、结论判定规则、多重比较处理；E 只评一次；写进设计/实验协议。
3. **DAPO 命名/实现边界**：DS=filtering variant、overlong=truncation proxy、token-level=no-op；报告只用“DAPO-style adaptation”；LOO-2 不冒充四机制。
4. **DAPO 集成 smoke**：20–50 步 DS 路径（非随机 adapter 全 zero-var），记录 kept/dropped groups/tokens、batch 大小、reward 分布；否则 gate 只验证 skip 逻辑。
5. **equal-token 账本**：每臂 actual generated tokens（含 DPO/BC 数据生成、PPO/GRPO/DAPO rollout、DS dropped），与 wall-clock 一起报。
6. **文档一致性**：把 `EXPERIMENT_PLAN_V2.md` 标 superseded/归档，v2.2 为唯一权威；避免“D dev 300 同时做 RL+阈值”旧口径残留。

### P1（低成本增强）

1. D2 150 → cross-fitting 或 K12 校准 200；阈值 CI。
2. 加 **GRPO + random-drop 同 token** 控制（低成本，1 seed）；区分“DS 有效”vs“少数据/少 token”。
3. risk–coverage 加 format/entropy 两信号诊断（CPU，无 GPU）；不改变主阈值。
4. DAPO LOO-2 只 1 seed：报告为诊断；clip-higher 不单独归因；token-level no-op 写负结果。
5. 2 seed 1 df：主表 paired CI/MDE；3 seed 只给 DAPO/GRPO 时说明。
6. 业务指标按 GSM8K 难度分层；MATH/LiveMath 只 OOD。

---

## §7 最小可执行实验集（低成本、能支撑结论）

**CPU/文档（0 GPU）**
1. K12 校准集（GSM8K train 150–200，整题 hash=0 于 A6/E）；
2. 预注册 primary/MDE/decision rule；
3. D1/D2 已生成；K12 校准 manifest；
4. 212 tests + DAPO 集成 smoke 脚本准备。

**0.6B gate（4–6 GPU h）**
- DPO/PPO/GRPO/DAPO 40–50 步；`gate_summary.json`；B_band adapter/hash；DPO best_path；PPO EV 诊断；
- DAPO 集成 smoke（DS 真实可学习信号、overlong 记录、clip stats）。

**0.6B full（28–36 GPU h）**
- SFT(A2)/BC/DPO/PPO/GRPO/DAPO ×2 seed；equal generated-token；E 只评一次；
- E 主表：pass@1/pass@8/format/PPL；paired CI/MDE。

**DAPO LOO-2（7–9 GPU h）**
- DAPO − DS、DAPO − overlong ×1 seed；GSM8K 评测 2–3h；
- GRPO + 同过滤/同 token 控制（可用现有 full 的 GRPO + 控制臂）。

**Abstention（3–4 GPU h）**
- SFT/GRPO/DAPO ×300–500 题 ×k=8；
- K12 校准阈值 τ；E-GSM8K 报 coverage/selective acc/wrong-accept/review/ECE/CI；
- no-gold confidence；E 只评一次。

**低成本补充（可选，2–3h）**
- GRPO + random-drop 同 token 控制（1 seed）；
- format/entropy risk–coverage 诊断（CPU/轻 GPU）。

**预算**：gate 4–6 + full 28–36 + E 15–20 + LOO-2 7–9 + LOO eval 2–3 + abstention 3–4 + buffer 4 ≈ **63–82h**；+20% = **76–98h ≤100**；K12 校准/random-drop 若加 1–3h，仍可在 100 内（需把 LOO eval/abstention 300 题按实测调）。

---

## §8 四维评分与一句话总评

- **合理性 3.5/5**：数据/算力/方法协议基本自洽；D2→K12 的 domain shift、缺 MDE/预注册是硬扣分。
- **完整性 4/5**：D1/D2、E、gate、预算、abstention、LOO-2 齐；缺 K12 校准、random-drop、clip-higher 归因说明。
- **创新性 2.5/5**：DAPO adaptation + LOO-2 + 诚实 no-op + no-gold risk–coverage，是工程/应用贡献，不是新算法；表述已收窄，合格。
- **可行性 4/5**：76–98h ≤100；代码/测试/gate 可执行；K12 校准和 random-drop 可在预算内。
- **综合 3.5/5，结论：有条件通过。**

> **一句话总评**：v2.2 已经能把“跑现成 DAPO”讲成“小模型适配 + LOO-2 + 诚实 no-op + no-gold 弃答评测”，数据和算力协议也基本自洽；但 **D2（DeepMath/MATH）与 K12（GSM8K）分布不一致，直接用 D2 阈值做 K12 业务结论会被一问即穿**；同时缺 **预注册 primary metric/MDE/结论判定规则**。补上 K12 校准集和统计预注册（都是低成本、无 GPU/轻 GPU），再开 0.6B gate，结论才一致、可防守。**当前允许进入 gate 准备，不允许把业务结论写死。**
