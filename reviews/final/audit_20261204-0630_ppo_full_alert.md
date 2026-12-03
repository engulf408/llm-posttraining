# PPO full 退化告警核实与处理意见（task-75 持续审计，2026-12-04 06:30）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：`reviews/final/full_alert_ppo_20261204_0622.md`、`VERSIONS_MANIFEST` full alert、PREREG §7 停止规则、PPO gate/full 配置
- 结论：**有条件同意继续 full，但 PPO 必须立即降级为 implementation unstable/degenerate，且本次 full 不是“完全按预注册”的 run**。当前更优先建议：只终止/跳过 PPO seed42/43，保留 DPO/GRPO/DAPO 继续；若编排无法只停 PPO，则让 full 继续，但记录 stop-rule 偏离。

## 1. 告警是否成立

✅ 成立（按 Lead 回传的 server log）：
- PPO seed42 step≈435/500：reward≈0、eos=0、trunc=1.0、KL≈0.64–1.15、clipfrac≈0、value_loss 0.01–0.03、EV 多为负；这是退化/崩溃，不是“弱 baseline”。
- gate PPO `eos_last20=0.5375`、D1=0.18 只说明 40 步链路可训练，不能保证 500 步稳定；gate 与 full 不一致是真实的长跑稳定性失败。
- 本地无 full raw log，证据依赖 server 回传；full 结果出来前不能独立复算（P1）。

## 2. P0：继续 full 违反预注册停止规则

PREREG §7 明确：
```text
reward 恒 0 或 EOS=0 连续 ≥10 步；
KL>0.2 或 NaN/Inf；
```
PPO 最近约 150 步 eos=0/trunc=1、reward≈0、KL .64–1.15，**已远超停止条件**；继续到 500 步是预注册外的延长。

- **P0-1**：本次 full 不能被视为“完全按预注册执行”；必须在 `FULL_LAUNCH`/VERSIONS/最终报告中记录：PPO seed42 触发了停止条件，Lead 决定继续 full（primary DAPO/GRPO 不受影响），属 **documented protocol deviation**。
- **P0-2**：PPO seed43 不应再跑 500 步；若无法中止，必须在该 run 首次满足 10 步停止条件时终止/跳过，并记录缺失；否则 deviation 扩大。
- **P0-3**：PPO 的 full E/D1/EOS/trunc/KL 结果只能作为 **degenerate diagnostic**，不得进入 primary/secondary 方法结论、不得计算 PPO 方法 CI/排名、不得写“PPO 方法失败”或“有效”；E 若仍评 PPO，必须标注 invalid，不参与比较。

## 3. 处理意见（按优先级）

1. **首选**：只停止/跳过 PPO seed42（已近结束，可让其完成但标 invalid）与 PPO seed43；保留 full 的 DPO/GRPO/DAPO 流程与 GPU 预算。除非编排只能整进程停，才考虑让 PPO 跑完。
2. 若 full 继续：立即在 VERSIONS/`FULL_LAUNCH` 记录 PPO stop-rule 偏离、PPO seed42 degenerated、seed43 处理策略；不得事后修改 PREREG 原停止规则，只追加 deviation note。
3. **primary 不受影响**：DAPO vs GRPO 主对照可继续；但 full 完成前不写 DAPO 显著（gate .22 vs .20 只是初步）。
4. **PPO 根因**：full 结束后单独诊断 KL/ref/value/gradient/长跑稳定性，写“implementation unstable”，不写“PPO 方法失败”；不要中途改 PPO 代码/超参。
5. **E 评测**：PPO E 结果若产生，只作 diagnostic；建议报告“PPO baseline invalid，E 未纳入 secondary”；不要为 PPO 单独重跑/挑结果。
6. **报告**：最终 full 报告必须置顶告警+deviation；PPO 所有数字带 “degenerate/unstable” 标记；不得混入 DAPO/GRPO 主结论。

## 4. P1

- full raw log 在 server；需回传 PPO seed42/43 的完整 log/record 才能独立核验告警数字。
- gate 40 步无法预测 500 步稳定性；后续 gate 应把“长跑趋势/stop-rule 预检”写成诊断（不在本次 full 中改判）。
- PPO seed42 停点是否还有价值：full 结束后检查 step 1–150 的 EOS/KL 趋势，判断是渐进退化还是中后期突变。
- 种子 42/43 都要报告；若 seed43 同样退化，PPO 整体标 unstable，不进入任何方法比较。

## 5. 结论

- **同意 primary 继续**（不重启 full），但 **PPO 必须降级为 implementation unstable/degenerate**；继续跑 PPO 500 步/seed43 500 步属预注册停止规则偏离，需记录，且 PPO 结果不进入方法结论。
- 最佳做法是只中止/跳过 PPO，保留 DPO/GRPO/DAPO 的 full；若编排不可分，则保留 full 但记录 deviation。
- task-75 保持 in_progress；未跑 GPU；后续 full 结果/PPO 日志继续独立核对。
