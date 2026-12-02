# 实验设计经济性评审（task-66，零 GPU）

- 评审人：`auditor2`（只读，只写本报告；未跑 GPU）
- 时间：2026-12-03 02:14（Asia/Shanghai）
- 对象：`reports/EXPERIMENT_DESIGN_PRINCIPLES.md`、v2.3 current、PREREG、configs、runners、data/manifests
- 新硬约束：实验清晰合理、能得预期结论、不做无意义/重复实验、消融有效不冗杂、数据集有合理原因。
- 结论：**有条件通过，允许进入二次评估；gate/full 前需关 2 个 P0。**

---

## §0 四维评分

| 维度 | 分数 | 理由 |
|---|---|---|
| 合理性 | **4/5** | RQ→实验→对照→判定基本一一对应；扣分在“15 单元”口径、控制臂 seed、BC 重复风险。 |
| 完整性 | **4/5** | full/LOO/control/abstention/E/pass@8 runners 已闭环；扣分在复杂度与重复性未冻结。 |
| 创新性 | **2.5/5** | DAPO-style adaptation + LOO-4 + no-gold risk–coverage；不是新算法，表述已收窄。 |
| 可行性 | **3.5/5** | 预算 69–91h（砍后）可执行；但 full runner 控制臂 2 seed/BC 重跑会增加无意义开销。 |
| **综合** | **3.5/5** | **有条件通过**；二次评估可进，gate/full 前修 P0。 |

---

## §1 做得好的部分（保留）

- **原则已落地**：每个实验有 RQ/自变量/对照/预期结论/失败解释；不重跑 SFT/P5/C/E；E 只评一次；LOO 1 seed；D1 不重复调参。
- **数据集角色清楚**：A=OT3 SFT、B=DeepMath RL prompt、B_band=难度带、C=SFT dev、D1/D2=RL 选型/对照、K12_calib=GSM8K train 阈值、E=最终 test、F=PPL、A6=数据源对照且不进 K12 业务表；A6 已见 GSM8K、K12 排除 A6 的理由成立。
- **消融最小充分方向正确**：DAPO LOO 4 臂（DS/clip/token/overlong）拆机制；GRPO+KL0 拆 KL；GRPO+DS control 拆筛题/采样；不是“多 G/多 KL/多 lr”的无 RQ 搜索。
- **主表/控制/abstention 边界**：PPO/GRPO/DAPO 全 B_band；DPO B pairs；BC B chosen；E_business 固定 500；K12_calib∩E=0。
- **预算**：v2.3 §12 砍后 69–91h ≤100；PPO 500 步、8 E arm、SFT 双 seed 旧假设已重算；砍序保留主方法 2 seed。

---

## §2 剩余 P0（gate/full 前必须修）

### P0-1 “15 单元”口径未冻结，当前 runner 实际超 15

- 原则 §5 定义：主表 6 行 + 控制 2 行 + LOO 4 行 + abstention 3 行 = **15 个“训练/评测单元”**（按方法行计）。
- 但 `run_rl_full.sh` 实际是 **7 个 full 方法（BC/DPO/PPO/GRPO/GRPO+KL0/GRPO+DS/DAPO）×2 seed + 4 LOO + 3 abstention**；若“单元=run”，是 **21 runs**；即使控制臂改 1 seed 也是 **19 runs**。
- 必须二选一写死：
  1. **单元=方法行**（推荐）：15 行，seed 只作统计重复、不计单元；但必须在预算/报告中注明 run 数 21 或 19，且控制臂 1 seed；
  2. **单元=run**：必须砍到 ≤15；至少砍掉 LOO 4→2、控制臂 2→1 seed、BC 重跑、部分 E/pass@8。
- 不写清就违反用户“复杂度≤15 单元”硬约束。

### P0-2 控制臂 2 seed，与原则“LOO/控制 1 seed”冲突

- 原则 §2：KL 控制、DS 控制 **1 seed**；LOO 1 seed。
- `run_rl_full.sh` 的 `SEEDS="42 43"` 对 **所有 METHODS** 生效，包括 `grpo_kl0`、`grpo_ds_control`，即控制臂实际 2 seed；`run_rl_eval.sh` 也按 2 seed 评。
- 这既增加无意义重复，也把预算表“KL0/DS control 4–6h”打穿。
- **修**：主方法（BC/DPO/PPO/GRPO/DAPO）2 seed；控制臂（GRPO+KL0/GRPO+DS）**1 seed（seed42）**；E/评测对应只评 1 seed；aggregate 标明 seed 数不一致。

### P0-3 BC 是否重复：需先判定，不能默认重跑

- 原则 §6 写“不重跑已有 P5/C”；但 full runner 现在默认训练 `bc`（2 seed）。
- 已有 BC 结果 0.6194（旧 P3，A2+B chosen）；若新 BC 使用**同一 A2 adapter、同一 B chosen、同一配方**，2 seed 重训是重复实验；若旧 BC 配方/数据与 v2.3 不同，才需要重跑。
- **修**：先核对旧 BC 的 adapter/data/config；相同则 **复用旧 BC 作 baseline**（或只补 seed43 若旧 BC 单 seed）；不同才重跑，并写明“为什么不重复”。

---

## §3 P1（不影响二次评估，但影响经济性/清晰度）

1. **RQ3 措辞**：写“DAPO/GRPO 优于 SFT/其他方法”，但 abstention 只有 SFT/GRPO/DAPO；建议改成“vs SFT”，否则“其他方法”无数据。
2. **PPO 500 步**：为近似 equal-token；但 500 步本身是主方法 2 seed 的额外开销；保留可以，但报告必须写“近似等 token，非精确等算力”，且预算按实测重算。
3. **pass@8 覆盖**：原则说覆盖主方法+BC+LOO；run_rl_eval 的 pass@8 是主方法/控制 2 seed；LOO pass@8 仅可选；需在报告标注覆盖范围，不要暗示全覆盖。
4. **VERSIONS_MANIFEST**：base/tokenizer/adapter/pairs sha 仍 pending；gate 前填，避免“不可复现”扣分。
5. **A（OT3）理由**：写“覆盖 K12 数学题型”略有拔高；建议写“公开数学长 CoT，作为 SFT 主训练；K12 业务只由 GSM8K 代理”。
6. **D2 角色**：只作通用对照，不参与决策；已写；报告要确保 D2 不被用于阈值/选型。
7. **E_business 500**：固定子集，不当全量；已写；报告加 CI。

---

## §4 建议删/留

### 保留（最小充分）

- **SFT A2**：已有，不重跑（只评测）。
- **BC**：若旧 BC 同协议，**复用**；不同才重跑 1–2 seed。
- **DPO/PPO/GRPO/DAPO full**：主表，2 seed。
- **GRPO+KL0、GRPO+DS control**：各 **1 seed**；分别拆 KL/筛题；不可省。
- **DAPO LOO 4 臂**：1 seed 诊断；预算紧砍到 2（DS/overlong），但必须说明。
- **abstention SFT/GRPO/DAPO**：3 臂；RQ3 的 minimum。
- **E/pass@8/PPL**：E 只评一次；pass@8 只 GSM8K/MATH；PPL F。
- **K12/E_business、A6 排除**：保留。

### 删/不新增

- **不重跑 SFT 14 adapter / P5 / C**。
- **不做 LOO 多 seed**；控制臂 2 seed 改 1 seed。
- **不新增 1.7B full**。
- **不做无 RQ 的多 G/多 KL/多 lr 搜索**。
- **不对 E 多次评测/挑 checkpoint**。
- **不把 A6 放进 K12 业务表**。
- **不新增 PPO G=8、KL=0.02 探索臂**，除非 gate 显示 PPO 异常（诊断，非主实验）。

---

## §5 是否允许进入二次评估

**允许进入二次评估（零 GPU）**，因为：
- 原则与 v2.3 的 RQ/数据/消融/统计框架已可审；
- 剩余 P0 是“单元口径/控制 seed/BC 重复”的执行经济性问题，可在二次评估中核。

**二次评估通过条件（也是 gate/full 前置）**：
1. 写死“15 单元=方法行 vs run”，并给出对应 run 数/预算；
2. 控制臂改 1 seed，主方法 2 seed；runner/E/aggregate 同步；
3. BC 复用/重跑二选一并写明理由；
4. RQ3 措辞收窄；
5. VERSIONS_MANIFEST 可填项补齐。

在这些 P0 关闭前，**不允许开 gate/full**；二次评估可以继续。

---

## §6 四维评分（最终）

- **合理性 4/5**：RQ/数据/消融/预算方向正确；扣分在单元口径、控制 seed、BC 重复。
- **完整性 4/5**：runners/manifests/controls 基本闭环；缺 P0 冻结。
- **创新性 2.5/5**：DAPO-style adaptation + LOO-4 + no-gold risk–coverage，工程/应用贡献，不是新算法。
- **可行性 3.5/5**：69–91h 砍后可执行；控制 2 seed/BC 重跑会浪费预算。
- **综合 3.5/5**。

> 一句话：经济性方向是对的——主表 6 行 + 控制 2 + LOO 4 + abstention 3 正好 15 行；但 **runner 把控制臂也 2 seed、BC 默认重跑、且“单元”未定义成行还是 run**，会让“15 单元”名存实亡。先冻结这三处，再进二次评估/gate。
