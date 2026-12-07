# 联合评审：项目 2 结果/结论边界与 7 天优先级（task-81，2026-12-07）

- 评审人：`auditor2`（只读；未跑 GPU）
- 对象：`FINAL_RESULTS_SUMMARY_20261207.md`、`FINAL_REPORT_20261207.md`、`DECISION_MEMO_20261207.md`、`TRANSFER_ANALYSIS_20261207.md`、`HOLDOUT_HANG_ROOTCAUSE_20261206.md`、`docs/plan/7DAY_IMPROVEMENT_PLAN.md`、data aliases
- 结论：**有条件通过**。E primary、PPO invalid、1.7B 的表述总体克制；但 **B_band held-out 的 canonical 注册/证据未闭环**，且若干补充结果只有点估计、无 CI/seed 标注，最终报告需补边界。**主结论不应改做 B_band。**

---

## §0 P0（最终交付前必须修）

### P0-1 B_band held-out 的 canonical 注册/证据未闭环

- 最终报告/汇总使用 **B_band held-out 204**：SFT 18.63 / GRPO 21.81 / DAPO 24.26；
- 但 `data_aliases.json` 中 `D-RL-EVAL-BHOLDOUT` 仍是 `status: planned/not_used_yet`、`rows: null`、server_only，`D-RL-EVAL-BHOLDOUTCAND` 也是 planned；
- 本地没有 `B_band_holdout` 文件/manifest/hash；结果只在 server/report。
- 后果：**“held-out” 的来源、行数、split seed、与 B_band/B 的 overlap、是否真正未参与训练**没有 canonical 记录；不可复现，也不能在面试中当“独立 held-out”使用。
- 修：更新 `data_aliases.json`（rows=204、sha、source、seed、derived_from、status=used/diagnostic）、补 holdout 构建/评测 manifest；写明与 B_band 训练集是否互斥；若只是 B_band 同分布诊断，**报告统一改称 “B_band-distribution diagnostic”**，不要用 “held-out” 暗示泛化。

### P0-2 主结论不能改做 B_band

- E primary 是预注册的 DAPO vs GRPO（-0.22pp，CI 跨 0，不显著）；
- B_band 204 是 **训练分布内诊断**，不是独立 test，也没有预注册/CI；把主结论改成 B_band 属于 **post-hoc 换主指标**，会 overclaim“泛化/有效”。
- 正确主结论：
  - **E primary：DAPO 未显著优于 GRPO；DAPO vs SFT 仅 +1.28pp，不显著；**
  - **B_band：同分布描述性提升，未迁移到 E；**
  - **不能写 RL 无效/容量是唯一原因。**
- 若要回答“业务/分布内是否值得上线”，应作为**新的预注册问题**，不能用本轮 E 数据改口径。

---

## §1 P1（报告/统计边界）

1. **“没有迁移” vs “未观察到可检测迁移”**：E 的 95% CI 仍有 [-0.32,+2.88]；MDE=1.5pp，不能证明“零迁移”。FINAL_REPORT 建议统一写“**未观察到可检测迁移**”，不要写绝对“没有迁移”。
2. **B_band 204 只有点估计**：DAPO s42 还有 1 条 verify_timeout；应报 n、timeout、2 seed 范围/配对 CI（或明确“descriptive, no CI”），不能把 +2.45pp 写成“显著”。
3. **pass@k 250**：仅 E_math500 前 250 条、secondary；已写；需在结论附近再标“非完整 500、不用于主结论”，避免被读成 DAPO 采样劣势的强证据。
4. **abstention**：K12 对 A6 非 held-out；E_business ⊂ E_GSM8K；DAPO wrong-accept 8.5% vs GRPO6.5% 只有点估计；应报 n/CI/seed，并写“描述性、未达 5% 目标”，不写“业务更差”作为方法结论。
5. **1.7B**：100 步/G4/单 seed/E_math500；DAPO +1.4pp 只是方向性；报告已写；保留，不写容量证明/7B 外推。
6. **PPO invalid**：不写“方法失败/有效”；报告已隔离；保留 appendix。
7. **DAPO LOO**：MATH-500 差距异常、仅 1 seed/两 benchmark；不得写机制显著；报告已写 caveat；最终报告需保留。

---

## §2 P2（展示/工程）

1. `DATA_NAMING` 的 E_math500 行仍写 “test once”，建议改“E once；pass@k secondary”（上轮遗留）。
2. 7 天计划中 Day2 repro 目前 P1、Day5 verifier P2；从面试可信度看，**repro/verifier 证据**可提升为 P1，PPT polish 保持 P2。
3. PPT/讲稿数字与 FINAL_RESULTS/JSON 对齐；避免 “held-out 提升” 单独放大。
4. 服务器容器需控制台停止；交付 README 记录该操作。

---

## §3 7 天计划优先级建议

现有：P0 Day1/3/7；P1 Day2/4；P2 Day5/6。建议调整：
- **P0**：Day1 决策备忘录、Day3 最终报告、**B_band holdout provenance/命名修正**、Day7 讲稿/追问；
- **P1**：Day2 repro 包、Day4 迁移分析（含 CI/边界）、Day5 verifier 说明；
- **P2**：Day6 PPT polish、图表排版。
- 不需要新增 GPU 实验；1.7B 250 步 2 seed 仍是可选项，未预注册前不混入主结论。

---

## §4 Verdict

**有条件通过。**
- E primary null、PPO invalid、1.7B/abstention/pass@k 的克制表述方向正确；**主结论不能改做 B_band**。
- 最终交付前必须修 **P0-1（B_band holdout canonical/证据）**，并把 P1 的 CI/描述性/“未观察到”措辞补齐。
- 7 天计划按上面优先级调整；无需 GPU 也能完成。
