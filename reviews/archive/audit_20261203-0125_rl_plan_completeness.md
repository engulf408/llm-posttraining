# RL 试验方案完整性联合评审（task-53，2026-12-03）

- 审核人：审核智能体 auditor（只读；只写 `reviews/`；不重复 gate-entry 审批）
- 对象：`docs/design/current/项目2.0_v2.2_完整实验方案_20261202.md`、`reports/EXPERIMENT_PLAN_FINAL_20261202.md`、`reports/PREREGISTRATION_RL_20261202.md`、`configs/server/tuning/rl_fix/*`、`data/manifests/*`、`src/train_*.py`、`scripts/*`
- 结论：**有条件通过（技术链基本闭合；仍有 2 个 P0：RQ/假设缺失、DS 控制臂未落盘；full/LOO/abstention/E 执行链与 pass@8/equal-token/CI 是 P1）**

## 0. 结论摘要

- **数据/评测切分**：D1/D2/K12/E 角色清楚，D1 选型、K12 阈值、E 只评一次；manifest 已有；✅。
- **方法矩阵**：SFT/BC/DPO/PPO/GRPO/DAPO 同 A2 起点，DAPO LOO 配置齐全；✅。
- **Gate→full→LOO→abstention→E** 顺序与 stop/预算在 §6/§8/§9 + PREREG §7 有定义；✅。
- **缺口**：没有正式 RQ/可falsify假设；`GRPO + 同 prompt 过滤/同 token 控制` 只有文字、无 config/runner；full/LOO/abstention/E 仍无可执行编排（gate 脚本只到 gate）；pass@8 矩阵/equal-token ledger/CI 聚合仍不完整。

## 1. P0（影响可归因/完整性，full 前必须）

### P0-1 RQ/假设缺失
- `v2.2:3-4` 只有目标（DAPO 适配 + 方法对照 + risk-coverage），全文无 RQ1–Rq、无方向性假设、无“什么结果算支持/反驳”。
- PREREG 只有 primary=pass@1/业务 coverage 与判定规则，未映射到 RQ/方法角色。
- 影响：方法矩阵/消融虽在，但无法判断“哪一组对照回答哪个问题”；最终报告容易变成指标堆砌。
- 期望：补 3–4 个 RQ + 可falsify假设（示例）：
  - RQ1：DAPO full 是否优于 GRPO/PPO（primary pass@1，MDE 1.5pp）；
  - RQ2：四机制中哪些有可测贡献（LOO，1 seed 诊断）；
  - RQ3：risk-coverage 弃答是否在 K12 wrong-accept≤5% 下提高 coverage（业务 primary，MDE 2pp）；
  - RQ4：0.6B 结论是否可外推/边界（1.7B Tier-2 另注册）。
  并把每个 RQ 映射到 primary/secondary 与 ablation 行。

### P0-2 DS 控制臂未实现（归因缺口）
- `v2.2:132`/`PREREG:81` 明确要求 `GRPO + 同 prompt 过滤 / 同 token 控制`，但 `configs/server/tuning/rl_fix/` 只有 `dapo_06b_loo_no_ds.yaml`（DAPO−DS），**没有 GRPO+同过滤/同 token 的 config/runner**。
- 影响：DAPO full vs GRPO 的差异同时混入“prompt 分布/rollout token 数”变化；DAPO−DS 只回答“DAPO 内部 DS 贡献”，不能完全回答“DAPO 相对 GRPO 的收益是否来自 DS 的分布筛选”。
- 期望：补 `grpo_06b_ds_control.yaml`（同 B_band、同 DS 过滤逻辑、同 generated-token 口径、G=8，去掉 DAPO 其他机制）与 runner；1 seed 诊断即可；写清它与 `DAPO−DS` 的区别。

## 2. P1（full/final 结论前必须；gate 不阻塞）

1. **full/LOO/abstention/E 无可执行编排**：现有 `run_rl_gate.sh` 只到 gate；`run_p3p4p5.py` 是旧四臂流水线（selected_sft/DPO/GRPO/PPO），没有 v2.2 的 BC/DAPO/LOO/abstention/K12 流程。期望：补 `run_rl_full.py`/`run_rl_loo.py`/`run_abstention.py`（或 shell），固定 artifacts/versions/seed。
2. **pass@8 矩阵不完整**：`v2.2:80` 要求 pass@8；`eval_vllm.py` 有 pass@k，但旧 `run_p3p4p5.py:156` 只对 selected_sft/DPO/GRPO/PPO 跑 GSM8K/MATH-500；**BC/DAPO/DAPO LOO 未接**。期望：补全主表方法+LOO 的 pass@8（n=8/T=0.8/top_p=0.95），并在表格标注子集。
3. **equal-token ledger 不完整**：`v2.2:71` 要求 DPO/BC 离线生成 + online rollout + DAPO 丢弃 token 全部记账；`equal_token_ledger.py:6,73` 仍标 PPO token missing，`train_ppo.py` 无 generated_tokens；DPO/BC 依赖 `--tokenizer` 估计。期望：train_ppo 记录每步 generated tokens；ledger 统一汇总并写入主表。
4. **CI/MDE 只覆盖 pass@1**：`v2.2:95-98` 要求题级 paired bootstrap；`aggregate_stats.py:1-19` 只接受 `preds`/pass@1，不能处理 `eval_vllm` 的 pass@8 results、K12 coverage、多 seed。期望：扩展 aggregate_stats 支持 pass@8/coverage/seed 聚合，或在报告中明确 primary-only CI + secondary exploratory。
5. **DAPO+KL=0.02 稳定性对照未落配置**：`v2.2:63` 明确要另做，但 configs 只有 DAPO KL=0；期望补一个 `dapo_06b_full_kl002.yaml`（仅稳定性对照，不混称原版 DAPO）。
6. **abstention 基线无 runner**：`v2.2:133-135` 列 SFT/GRPO/DAPO + abstention；`eval_risk_coverage.py` 可评任意模型，但没有 K12 τ 三臂的批量命令/汇总。期望：补 abstention runner，产出 coverage/selective accuracy/wrong-accept/review/ECE/CI。
7. **PPO 的 KL/G 配置对照缺失**：`v2.2:70` 固定 PPO G=4，但方法矩阵没有 PPO G/KL 的消融或 sensitivity；若审稿人问“PPO 是否只是配置输”，无对照。期望：至少补 1 个 PPO G=8 或 KL=0.02 vs 0.0 的诊断（1 seed，可选）。
8. **2 seed/预算边界**：`v2.2:73,158-163` 2 seed 只有 1 df；80–103h 上界靠 LOO 4→2 臂到 ≤98h 可执行，但若补 DS control/abstention/PPO 消融需重算；主方法 2 seed 不动。期望：预算表加 DS control/runner 的 1–2h，并明确 2 seed 不宣称强显著。
9. **D2 角色空置**：D2 只写“通用 dev/对照”，没有实际评测/用途；若不用应写明“仅保留作对照，不参与决策”，避免读者以为有独立验证。
10. **B_band server manifest pending**：本地 manifest 只有 32 题 B_band_local；server B_band 由 gate 重建，正式 full 前需补 server manifest/hash（P2）。

## 3. 已闭合/合理项

- 数据：A/B/C/D1/D2/K12/E/E_business/F 角色与交集清楚；K12 从 GSM8K train 且 A6 业务表排除；E 不参与训练/选型/阈值；✅。
- 方法矩阵：SFT/BC/DPO/PPO/GRPO/DAPO 同 A2 起点；PPO G=4/ref/KL，GRPO/DAPO G=8；DPO 低 lr/β/replay/早停；✅。
- DAPO LOO 四臂 config 已存在；token-level no-op 明确标“待验证”；✅。
- Gate 判据/数值/check_gate/gate_decision/B_band≥300/versions 已具备；✅（不重复 gate-entry）。
- 预算/砍序/停止规则（PREREG §7：reward 恒 0/EOS=0 10 步、KL>0.2/NaN、D1 低于 SFT−3、K12 infeasible、超预算）有定义；✅。
- E 只评一次、primary 不改、secondary exploratory、技术/业务冲突并列；✅。

## 4. 最小补充实验集（按优先级）

1. **RQ/假设 + primary/secondary 映射**（无 GPU；文档）。
2. **GRPO + 同过滤/同 token DS 控制**：1 seed，和 DAPO−DS/DAPO full 对照；补 config/runner。
3. **abstention 三臂**：SFT/GRPO/DAPO + K12 τ（200 题）× E_business（500 题）× k=8；产出 coverage/selective/wrong-accept/review/ECE/CI。
4. **full/LOO/E 编排**：5 方法×2 seed full、DAPO LOO 4 臂×1 seed、E 四 benchmark pass@1 + pass@8（GSM8K/MATH）+ F PPL；版本/seed/artifacts 冻结。
5. **equal-token ledger + pass@8 + aggregate_stats**：补 PPO token 记录、BC/DAPO/LOO pass@8、coverage/seed CI；主表统一 token/steps/wall-clock。
6. **可选**：DAPO+KL=0.02 稳定性对照、PPO G=8/KL 诊断（各 1 seed）。

**最终：有条件通过**——数据/评测/方法矩阵/gate/预算/停止规则基本完整；P0 是 RQ/假设与 DS 控制臂，P1 是执行编排与统计/账本闭环。补上述 1–5 后，方案可支撑“可归因、前后一致”的 0.6B 结论。
