# 审计与评估报告索引（reviews/INDEX.md）

> 建立：2026-11-28（架构重排）；维护规则：**历史报告文件不改名、不移动、不改内容**；新增报告在对应分组追加一行。
> 共 **46 个文件** = **34 份 Markdown 报告** + **12 个复算脚本/输出**，全部保持平铺（不分组移动，保证历史路径稳定）。
> 结论口径：按 `TEAM.md` 审计闭环规则——「通过 = 无阻塞项；有条件通过/不通过 = 列出可验证阻塞项」。
> ⚠️ 历史报告正文中的 `docs/…`、`projects/…` 路径是**重排前旧路径**（历史证据，不可修改）；旧→新对照见 `docs/architecture/项目架构审查_v1.md` §5。

---

## 1. 当前有效审计链（谁把哪版设计审过了）

| 对象 | 通过链 |
|---|---|
| 项目 1（PEFT/SFT 消融） | `audit_20261126-1937`（有条件）→ `audit_20261126-2114`（有条件）→ **`audit_20261126-2118`（通过）** |
| 项目 2.0 数学主线 | v0.1–v0.5.2 多轮 → **`eval_20261127-2157_project2_0_design_v53.md`（v0.5.3 通过）** |
| Phase C + 整体架构 | v1–v1.5 多轮 → **`eval_20261127-2335_phaseC_architecture_v16.md`（v1.6 通过；文件落地闭环见 §4 注）** |
| Plan B2 | **`eval_20261127-2350_planB2_dual_1.7b_dpo.md`（通过）** |
| Plan B3c 主实验 | v1 不通过 → **`eval_20261128-1543_planB3c_logic_100h_v2.md`（v2 通过）** |
| B3c 调参协议 | v3 不通过 → **`eval_20261128-1556_planB3c_tuning_v4.md`（v4 通过）** |
| 面试防守 | `interview_defense_auditor_20261127-2255.md` + `interview_defense_auditor2_20261127-2252.md` → 汇总为 `docs/interview/面试防守_联合评估_v1.md` |

> 冻结版本清单见 `docs/design/FROZEN.md`。

---

## 2. 项目 1 审计（3 份）

| 报告 | 审计对象 | 结论 |
|---|---|---|
| [audit_20261126-1937_project1_state.md](audit_20261126-1937_project1_state.md) | 项目 1 现状 + A4 AdaLoRA 修复正确性 | **有条件通过**：评测数字逐条对账一致；A4 新结果未出、ppl 口径/统计/文档 5 处不一致 |
| [audit_20261126-2114_a4_rerun.md](audit_20261126-2114_a4_rerun.md) | A4 修正后结果 + ppl 口径 + 文档同步（第二轮） | **有条件通过**：A4 数据四路验证成立；文档/统计口径仍有阻塞项 |
| [audit_20261126-2118_a4_rerun_round2.md](audit_20261126-2118_a4_rerun_round2.md) | `a756aae` 整改核对（第二轮·复审） | **通过（无阻塞项）**：P1–P10 全部核实修复 → 项目 1 闭环定稿 |

## 3. 项目 2 旧 DPO 设计审计（3 份；已被项目 2.0 v0.5+ 取代）

| 报告 | 审计对象 | 结论 |
|---|---|---|
| [audit_20261126-2130_project2_dpo_design.md](audit_20261126-2130_project2_dpo_design.md) | 项目 2 DPO 设计稿 v0.1 | **不通过**：11 项阻塞（格式/长度混淆、dev 同分布、采样未落盘、E2 初始化不可比、变体无公式、预算乐观、方向变更未传播） |
| [audit_20261126-2134_project2_dpo_design_round2.md](audit_20261126-2134_project2_dpo_design_round2.md) | DPO 设计 v0.2 | **不通过**：3 项阻塞（均小改） |
| [audit_20261126-2136_project2_dpo_design_round3.md](audit_20261126-2136_project2_dpo_design_round3.md) | DPO 设计 v0.3 | **通过（无阻塞项）**：R1–R3 修复核实 |

## 4. 方案评估 / 重启计划（3 份）

| 报告 | 评估对象 | 结论 |
|---|---|---|
| [eval_20261126-2215_restart_plan_v1.md](eval_20261126-2215_restart_plan_v1.md) | 新数据 + 双模型 + 租卡重启方案 v1 | **有条件值得做**：必须改走「B 增量升级」，A「推倒重来」不建议 |
| [eval_20261126-2222_restart_plan_v2.md](eval_20261126-2222_restart_plan_v2.md) | 方案 v2「增量升级 B」 | **不通过**：4 项阻塞（均可小改） |
| [eval_20261126-2225_restart_plan_v3.md](eval_20261126-2225_restart_plan_v3.md) | 方案 v3「增量升级 B」 | **通过（无阻塞项）**：预算 ≤80 租用 GPU h、≤¥400 可复算 |

## 5. RLHF 对比 DPO vs GRPO 设计（2 份；历史方案）

| 报告 | 审计对象 | 结论 |
|---|---|---|
| [eval_20261126-2227_rlhf_dpo_vs_grpo_design.md](eval_20261126-2227_rlhf_dpo_vs_grpo_design.md) | RLHF 对比设计 v0.1 | **不通过**：等算力/等样本口径、DPO 数据生成计入等多项需修；方向「有条件值得做」 |
| [eval_20261126-2230_rlhf_dpo_vs_grpo_design_round2.md](eval_20261126-2230_rlhf_dpo_vs_grpo_design_round2.md) | RLHF 对比设计 v0.2 | **通过（无阻塞项）**：G1–G8 落实、两口径可独立复算 |

## 6. 项目 2.0 新数据主线设计 v0.1–v0.5.3（9 份）

| 报告 | 审计对象 | 结论 |
|---|---|---|
| [eval_20261127-2102_project2_0_design_v1.md](eval_20261127-2102_project2_0_design_v1.md) | 设计 v0.1（新数据主线 + SFT 重跑 + DPO/PPO/GRPO） | **不通过**：方向值得做，需修订 |
| [eval_20261127-2105_project2_0_design_v2.md](eval_20261127-2105_project2_0_design_v2.md) | 设计 v0.2 | **不通过**：剩 3 中 + 3 低阻塞项 |
| [eval_20261127-2110_project2_0_design_v3.md](eval_20261127-2110_project2_0_design_v3.md) | 设计 v0.3 | **不通过**：剩 2 中/严重 + 3 建议 |
| [eval_20261127-2107_project2_0_design_v4.md](eval_20261127-2107_project2_0_design_v4.md) | 设计 v0.4 | **通过（无阻塞项，初审终审）** |
| [eval_20261127-2122_project2_0_design_external_review.md](eval_20261127-2122_project2_0_design_external_review.md) | 设计 v0.4（auditor2 独立外部评审） | **有条件通过** |
| [eval_20261127-2148_project2_0_design_v5.md](eval_20261127-2148_project2_0_design_v5.md) | 设计 v0.5（B1–B6 + C1–C4） | **不通过（有条件）**：6 个文档级阻塞项 |
| [eval_20261127-2152_project2_0_design_v51.md](eval_20261127-2152_project2_0_design_v51.md) | 设计 v0.5.1 | **不通过**：R3 缺口 + 3 个新阻塞 |
| [eval_20261127-2155_project2_0_design_v52.md](eval_20261127-2155_project2_0_design_v52.md) | 设计 v0.5.2 | **不通过**：1 阻塞 + 1 同源对齐项（v0.5.3 一轮可过） |
| [eval_20261127-2157_project2_0_design_v53.md](eval_20261127-2157_project2_0_design_v53.md) | 设计 v0.5.3（N3 成本 + 对齐） | **通过（无阻塞项）** → 数学主线冻结 |

## 7. Phase C（RLAIF）+ 整体架构（7 份）

| 报告 | 审计对象 | 结论 |
|---|---|---|
| [eval_20261127-2315_phaseC_architecture_v1.md](eval_20261127-2315_phaseC_architecture_v1.md) | Phase C + 整体架构 v1 | **不通过**（仅 Phase C 扩展；v0.5.3 主线不受影响） |
| [eval_20261127-2318_phaseC_architecture_v11.md](eval_20261127-2318_phaseC_architecture_v11.md) | Phase C + 架构 v1.1（B1–B6） | **不通过**（仅 Phase C） |
| [eval_20261127-2320_phaseC_architecture_v12.md](eval_20261127-2320_phaseC_architecture_v12.md) | Phase C + 架构 v1.2（B3/B4） | **不通过**（仅 Phase C） |
| [eval_20261127-2322_phaseC_architecture_v13.md](eval_20261127-2322_phaseC_architecture_v13.md) | Phase C + 架构 v1.3（B3/B4） | **不通过**（仅 Phase C） |
| [eval_20261127-2323_phaseC_architecture_v14.md](eval_20261127-2323_phaseC_architecture_v14.md) | Phase C + 架构 v1.4（B4-B/砍C/成本/六组/RM） | **通过（无阻塞项）** |
| [eval_20261127-2335_phaseC_architecture_v15.md](eval_20261127-2335_phaseC_architecture_v15.md) | Phase C + 架构 v1.5（C3 混合 + BC） | **不通过**（仅 Phase C） |
| [eval_20261127-2335_phaseC_architecture_v16.md](eval_20261127-2335_phaseC_architecture_v16.md) | Phase C v1.6（C3 控制/BC 公平性）+ 文件/版本复核 | **通过（无阻塞）** |

> **注（历史记录说明）**：`..._v16.md` 报告正文记录了一次"v1.6 文件落地故障"（当时 `v1.6` 不存在、`v1.5` 被脚本覆盖写回），结论为"文件闭环修复后通过"。当前 `docs/design/current/项目2.0_PhaseC_RLAIF与整体架构_v1.6.md` 已存在且内容为 v1.6，该报告无需重写；读者勿误读为"v1.6 未通过"。

## 8. Plan B2 / Plan B3c / 调参协议（5 份）

| 报告 | 审计对象 | 结论 |
|---|---|---|
| [eval_20261127-2350_planB2_dual_1.7b_dpo.md](eval_20261127-2350_planB2_dual_1.7b_dpo.md) | Plan B2（双模 SFT + 1.7B DPO 规模确认） | **通过（无阻塞项）** |
| [eval_20261128-1541_planB3c_logic_100h.md](eval_20261128-1541_planB3c_logic_100h.md) | Plan B3c 逻辑驱动方案 v1（100h） | **不通过**：RQ1b/RQ3 两个硬伤 + 砍序问题 |
| [eval_20261128-1543_planB3c_logic_100h_v2.md](eval_20261128-1543_planB3c_logic_100h_v2.md) | Plan B3c v2（RQ1b/RQ3/砍序修订） | **通过（无阻塞项）** → 主实验方案冻结 |
| [eval_20261128-1554_planB3c_tuning_v3.md](eval_20261128-1554_planB3c_tuning_v3.md) | B3c v3 等预算调参协议（软上限 115h） | **不通过**：等预算未定义、调参集未接题级切分 |
| [eval_20261128-1556_planB3c_tuning_v4.md](eval_20261128-1556_planB3c_tuning_v4.md) | B3c v4 等 GPU 预算调参协议（V3-B1–B5） | **通过（无阻塞项）** → 调参协议冻结 |

## 9. 面试联合评估（2 份）

| 报告 | 视角 | 结论 |
|---|---|---|
| [interview_defense_auditor_20261127-2255.md](interview_defense_auditor_20261127-2255.md) | auditor：方法论与证据链 | **有条件可防守**（项目 1 可防守；2.0 出结果前按"设计 + 工程证据"防守） |
| [interview_defense_auditor2_20261127-2252.md](interview_defense_auditor2_20261127-2252.md) | auditor2：外部/招聘视角 | **不是假大空、也不是创新方法**；定位"工程选型 + 证据链 + 失败分析"是有效加分项 |

## 10. 辅助复算脚本与输出（12 个，非报告）

| 文件 | 用途 | 关联报告 |
|---|---|---|
| `_recompute.py`、`_recompute_out.txt` | 项目 1 全部 eval json/preds 独立重算（accuracy/format/length） | `audit_20261126-1937`、`audit_20261126-2114` |
| `_recompute2.py`、`_recompute2_out.txt` | 通用 holdout/ppl 口径复算 | `audit_20261126-1937` |
| `_recompute3.py`、`_recompute3_out.txt` | A4 适配器剪枝权重级验证 + eval 重算 | `audit_20261126-2114` |
| `_recompute4.py`、`_recompute4_out.txt` | A4 剪枝后有效参数/秩分配与旧新 ppl 对账 | `audit_20261126-2114`、`audit_20261126-2118` |
| `_grep_out.txt`、`_grep_round2.txt` | 文档旧串/残留扫描（GRPO 方向传播、数字残留） | 项目 1/项目 2 设计审计 |
| `_eval_restart_budget.py`、`_eval_restart_budget_out.txt` | 方案评估的预算/吞吐/成本复算 | `eval_20261126-2215/2222/2225` |

---

## 11. 维护规则

1. **新增报告**：按 `TEAM.md` 命名（`audit_` / `eval_` / `interview_defense_` + `YYYYMMDD-HHMM` + 主题），平铺写入 `reviews/`，然后在本索引对应分组**追加一行**。
2. **不改历史**：已有 34 份报告的内容、文件名、位置均不改；本索引也不改写报告正文。
3. **路径**：报告内旧路径不修（历史证据）；新报告一律引用**重排后新路径**（`docs/design/current/…` 等）。
4. **结论检索**：先看 §1"当前有效审计链"，再看对应分组；"不通过"报告用于追溯修订历史，不代表当前设计状态。
